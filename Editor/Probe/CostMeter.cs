using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Reflection;
using System.Text;
using Unity.Collections.LowLevel.Unsafe;
using Unity.Profiling;
using UnityEngine;

namespace Horcrux.Editor.Probe
{
    /// <summary>
    /// Chi phí của một đoạn code gọi nhiều lần: thời gian mean/p95/max, phần của từng <c>ProfilerMarker</c> trong đó, số lần cấp phát,
    /// bộ nhớ một object giữ. Tổng các marker nhỏ hơn mean là phần không marker nào bọc.
    /// </summary>
    public sealed class CostMeter
    {
        private readonly string[] _markers;
        private readonly double[] _markerMs;
        private readonly List<double> _times = new();

        /// <summary>Marker theo đúng tên trong code; chỉ tính mẫu ở main thread, không tính worker.</summary>
        public CostMeter(params string[] markers)
        {
            _markers = markers;
            _markerMs = new double[markers.Length];
        }

        /// <summary>Chạy action một lần và cộng vào thống kê. Lần khởi động không muốn tính thì gọi thẳng action.</summary>
        public void Measure(Action action)
        {
            var recorders = new ProfilerRecorder[_markers.Length];
            for (var i = 0; i < recorders.Length; i++)
                recorders[i] = ProfilerRecorder.StartNew(ProfilerCategory.Scripts, _markers[i], 1,
                    ProfilerRecorderOptions.SumAllSamplesInFrame | ProfilerRecorderOptions.StartImmediately |
                    ProfilerRecorderOptions.CollectOnlyOnCurrentThread);
            try
            {
                _times.Add(Ms(action));
                for (var i = 0; i < recorders.Length; i++) _markerMs[i] += recorders[i].CurrentValue / 1e6;
            }
            finally
            {
                foreach (var recorder in recorders) recorder.Dispose();
            }
        }

        /// <summary><c>ms mean/p95/max=…/…/… [marker mean, …] n=…</c>; marker không có mẫu nào ghi <c>không có mẫu</c>.</summary>
        public override string ToString()
        {
            if (_times.Count == 0) return "ms chưa đo lần nào";
            var sorted = _times.OrderBy(t => t).ToArray();
            var sb = new StringBuilder();
            sb.Append(FormattableString.Invariant(
                $"ms mean/p95/max={sorted.Average():0.000}/{sorted[(int)(sorted.Length * 0.95)]:0.00}/{sorted[^1]:0.00}"));
            if (_markers.Length > 0)
                sb.Append(" [").Append(string.Join(", ", _markers.Select((name, i) => name + " " +
                    (_markerMs[i] > 0 ? (_markerMs[i] / sorted.Length).ToString("0.000", CultureInfo.InvariantCulture) : "không có mẫu")))).Append(']');
            return sb.Append(" n=").Append(sorted.Length).ToString();
        }

        /// <summary>Thời gian một lần chạy, ms.</summary>
        public static double Ms(Action action)
        {
            var start = Stopwatch.GetTimestamp();
            action();
            return (Stopwatch.GetTimestamp() - start) * 1000.0 / Stopwatch.Frequency;
        }

        /// <summary>
        /// Số lần cấp phát managed của action trên thread đang gọi, không lẫn rác nền của Editor. Mỗi lần gọi đếm thử một mảng
        /// 64 byte trước; bộ đếm không thấy nó thì ném <see cref="InvalidOperationException"/> thay vì trả 0 giả.
        /// </summary>
        public static int Allocations(Action action)
        {
            if (CountAllocations(() => GC.KeepAlive(new byte[64])) == 0)
                throw new InvalidOperationException("GC.Alloc recorder misses a 64 B array, its count means nothing");
            return CountAllocations(action);
        }

        private static int CountAllocations(Action action)
        {
            using var recorder = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "GC.Alloc", 1024,
                ProfilerRecorderOptions.StartImmediately | ProfilerRecorderOptions.CollectOnlyOnCurrentThread);
            action();
            recorder.Stop();
            return recorder.Count;
        }

        /// <summary>
        /// Bộ nhớ các field của owner giữ, KB: native container có <c>Length</c> hay <c>Capacity</c>, mảng managed kiểu unmanaged,
        /// GraphicsBuffer, ComputeBuffer và mảng của chúng. Không đi vào object lồng bên trong. Field dưới 1 KB gộp vào tổng.
        /// </summary>
        public static string HeldMemory(object owner)
        {
            var parts = new List<(string name, long bytes)>();
            for (var type = owner.GetType(); type != null && type != typeof(object); type = type.BaseType)
                foreach (var field in type.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly))
                    parts.Add((field.Name, Bytes(field.GetValue(owner))));
            var big = parts.Where(p => p.bytes >= 1024).OrderByDescending(p => p.bytes);
            return $"{Kb(parts.Sum(p => p.bytes))} KB: {string.Join(" ", big.Select(p => $"{p.name}={Kb(p.bytes)}"))}";
        }

        private static string Kb(long bytes) => (bytes / 1024.0).ToString("0", CultureInfo.InvariantCulture);

        private static long Bytes(object value)
        {
            switch (value)
            {
                case null: return 0;
                case GraphicsBuffer graphics: return graphics.IsValid() ? (long)graphics.count * graphics.stride : 0;
                case ComputeBuffer compute: return compute.IsValid() ? (long)compute.count * compute.stride : 0;
                case Array array:
                    var element = array.GetType().GetElementType();
                    if (UnsafeUtility.IsUnmanaged(element)) return array.LongLength * UnsafeUtility.SizeOf(element);
                    return array.Cast<object>().Where(o => o is GraphicsBuffer || o is ComputeBuffer).Sum(Bytes);
            }

            var type = value.GetType();
            if (!type.IsGenericType || type.Namespace == null || !type.Namespace.StartsWith("Unity.Collections")) return 0;
            var item = type.GetGenericArguments();
            var length = type.GetProperty("Capacity") ?? type.GetProperty("Length");
            if (item.Length != 1 || length == null || type.GetProperty("IsCreated")?.GetValue(value) is not true) return 0;
            return Convert.ToInt64(length.GetValue(value)) * UnsafeUtility.SizeOf(item[0]);
        }
    }
}
