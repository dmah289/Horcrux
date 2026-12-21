using System;
using System.Diagnostics;
using System.Reflection;
using Unity.Profiling;
using UnityEditor;

namespace Horcrux.Editor.Probe
{
    /// <summary>
    /// Kết quả đo một lượt <see cref="WindowBench.Measure"/> trên <see cref="EditorWindow"/>.
    /// Kèm mẫu đối chứng 64 byte để chắc chắn bộ đếm GC đang bắt được cấp phát nhỏ.
    /// </summary>
    public readonly struct WindowBenchResult
    {
        public readonly int Repaints;
        public readonly double BytesPerRepaint;
        public readonly double AllocsPerRepaint;
        public readonly double MsPerRepaint;
        public readonly long ControlBytes;
        public readonly long ControlAllocs;

        public WindowBenchResult(int repaints, double bytesPerRepaint, double allocsPerRepaint,
            double msPerRepaint, long controlBytes, long controlAllocs)
        {
            Repaints = repaints;
            BytesPerRepaint = bytesPerRepaint;
            AllocsPerRepaint = allocsPerRepaint;
            MsPerRepaint = msPerRepaint;
            ControlBytes = controlBytes;
            ControlAllocs = controlAllocs;
        }

        public override string ToString() =>
            $"ctrl64B={ControlBytes}B({ControlAllocs} alloc) | N={Repaints}: {BytesPerRepaint:F0}B/rep ({AllocsPerRepaint:F1} allocs/rep) {MsPerRepaint:F3}ms/rep";
    }

    /// <summary>
    /// Đo GC (byte, số lần cấp phát) và thời gian mỗi lần repaint của một <see cref="EditorWindow"/>, không cần vào Play.
    /// Dùng <see cref="ProfilerRecorder"/> và delegate trực tiếp tới <c>GUIView.RepaintImmediately</c> (kiểm trên Unity 6)
    /// để vòng đo không tự sinh rác reflection và luôn kèm đối chứng 64 B.
    /// </summary>
    public static class WindowBench
    {
        private const BindingFlags AnyInstance = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;

        /// <summary>
        /// Chạy <paramref name="warmup"/> lượt khởi động rồi đo <paramref name="repaints"/> lượt repaint liên tiếp.
        /// Ném <see cref="InvalidOperationException"/> nếu cửa sổ đang bị tab khác che hoặc đồng hồ đối chứng trả 0.
        /// </summary>
        public static WindowBenchResult Measure(EditorWindow window, int repaints = 50, int warmup = 5)
        {
            if (window == null) throw new ArgumentNullException(nameof(window));
            if (repaints <= 0) throw new ArgumentOutOfRangeException(nameof(repaints), "repaints must be > 0");
            if (warmup < 0) throw new ArgumentOutOfRangeException(nameof(warmup), "warmup must be >= 0");

            object view = PlayProbe.Field<object>(window, "m_Parent");
            if (view == null || ViewProperty<EditorWindow>(view, "actualView") != window)
                throw new InvalidOperationException($"{window.GetType().Name} is not the visible tab, call Show() or Focus() first");

            MethodInfo repaintMethod = view.GetType().GetMethod("RepaintImmediately", AnyInstance);
            if (repaintMethod == null)
                throw new MissingMethodException(view.GetType().FullName, "RepaintImmediately");

            var repaint = (Action)Delegate.CreateDelegate(typeof(Action), view, repaintMethod);
            for (int w = 0; w < warmup; w++)
                repaint();

            using var allocBytes = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "GC Allocated In Frame");
            using var allocCount = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "GC Allocation In Frame Count");

            long c0 = allocBytes.CurrentValue;
            long cc0 = allocCount.CurrentValue;
            var controlProbe = new byte[64];
            GC.KeepAlive(controlProbe);
            long controlBytes = allocBytes.CurrentValue - c0;
            long controlAllocs = allocCount.CurrentValue - cc0;
            if (controlBytes <= 0 || controlAllocs <= 0)
                throw new InvalidOperationException(
                    $"ProfilerRecorder control check failed: 64B probe reported {controlBytes}B / {controlAllocs} allocs");

            long b0 = allocBytes.CurrentValue;
            long n0 = allocCount.CurrentValue;
            var sw = Stopwatch.StartNew();
            for (int i = 0; i < repaints; i++)
                repaint();
            sw.Stop();
            long b1 = allocBytes.CurrentValue;
            long n1 = allocCount.CurrentValue;

            double denom = repaints;
            return new WindowBenchResult(
                repaints,
                (b1 - b0) / denom,
                (n1 - n0) / denom,
                sw.Elapsed.TotalMilliseconds / denom,
                controlBytes,
                controlAllocs);
        }

        private static T ViewProperty<T>(object view, string name) =>
            (T)view.GetType().GetProperty(name, AnyInstance).GetValue(view);
    }
}
