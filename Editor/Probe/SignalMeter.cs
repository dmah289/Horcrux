using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading;
using Cysharp.Threading.Tasks;
using UnityEngine;

namespace Horcrux.Editor.Probe
{
    /// <summary>
    /// Đo vài đại lượng số qua một lượt diễn rồi tóm mỗi kênh một dòng: nghỉ, đỉnh, số nhịp, dài bao lâu, lệch pha với kênh đầu.
    /// Kênh đầu dẫn: lượt diễn bắt đầu khi nó rời giá trị nghỉ, kết thúc khi nó nghỉ đủ lâu.
    /// </summary>
    public sealed class SignalMeter
    {
        private const float MovedBy = 1e-4f;

        private sealed class Channel
        {
            public string Name;
            public Func<float> Read;
            public float Rest;
            public readonly List<float> Samples = new();

            public bool IsMoved(float value) => Mathf.Abs(value - Rest) > MovedBy;
        }

        private readonly Channel[] _channels;
        private readonly List<float> _times = new();

        /// <summary>Giá trị nghỉ của mỗi kênh đọc ngay lúc tạo: tạo trước khi kích hoạt lượt diễn.</summary>
        public SignalMeter(params (string name, Func<float> read)[] channels)
        {
            if (channels.Length == 0) throw new ArgumentException("needs at least one channel", nameof(channels));
            _channels = channels.Select(c => new Channel { Name = c.name, Read = c.read, Rest = c.read() }).ToArray();
        }

        /// <summary>
        /// Chờ kênh đầu rời nghỉ, lấy mẫu mỗi frame sau LateUpdate tới khi nó nghỉ liền quietSeconds (theo Time.time). quietSeconds
        /// phải dài hơn khoảng nghỉ giữa hai nhịp, không thì chỉ đo được nhịp đầu.
        /// </summary>
        public async UniTask RecordAsync(float quietSeconds, CancellationToken ct)
        {
            while (!_channels[0].IsMoved(_channels[0].Read()))
                await UniTask.Yield(PlayerLoopTiming.PostLateUpdate, ct);
            var lastMoved = Time.time;
            while (Time.time - lastMoved < quietSeconds)
            {
                if (Sample(Time.time)) lastMoved = Time.time;
                await UniTask.Yield(PlayerLoopTiming.PostLateUpdate, ct);
            }
        }

        /// <summary>Lấy một mẫu mọi kênh; trả kênh đầu có đang rời nghỉ không. RecordAsync tự gọi.</summary>
        public bool Sample(float time)
        {
            _times.Add(time);
            foreach (var channel in _channels) channel.Samples.Add(channel.Read());
            return _channels[0].IsMoved(_channels[0].Samples[^1]);
        }

        /// <summary>Mỗi kênh có đổi một dòng; kênh không đổi gom vào dòng "đứng yên" kèm giá trị.</summary>
        public override string ToString()
        {
            var sb = new StringBuilder();
            var lead = Progress(_channels[0]);
            foreach (var channel in _channels.Where(HasMoved))
            {
                var progress = Progress(channel);
                var moved = Enumerable.Range(0, _times.Count).Where(i => channel.IsMoved(channel.Samples[i])).ToArray();
                sb.Append(FormattableString.Invariant(
                    $"{channel.Name}: nghỉ={channel.Rest:F3} đỉnh={Peak(channel):F3} nhịp={Beats(progress)} dài={_times[moved[^1]] - _times[moved[0]]:F2}s"));
                if (channel != _channels[0] && HasMoved(_channels[0]))
                    sb.Append(FormattableString.Invariant($" lệch pha={progress.Zip(lead, (a, b) => Mathf.Abs(a - b)).Max():F3}"));
                sb.Append('\n');
            }
            var still = _channels.Where(c => !HasMoved(c)).ToArray();
            if (still.Length > 0)
                sb.Append("đứng yên: ").Append(string.Join(", ", still.Select(c => FormattableString.Invariant($"{c.Name}={c.Rest:F3}")))).Append('\n');
            return sb.ToString();
        }

        private static bool HasMoved(Channel channel) => channel.Samples.Any(channel.IsMoved);

        // Xa nghỉ nhất về một phía bất kỳ: kênh tối đi hay co lại cũng có đỉnh.
        private static float Peak(Channel channel) =>
            channel.Samples.Aggregate(channel.Rest, (peak, v) => Mathf.Abs(v - channel.Rest) > Mathf.Abs(peak - channel.Rest) ? v : peak);

        // 0 là nghỉ, 1 là đỉnh của chính kênh: hai kênh khác đơn vị so được với nhau.
        private static float[] Progress(Channel channel)
        {
            if (!HasMoved(channel)) return new float[channel.Samples.Count];
            var range = Peak(channel) - channel.Rest;
            return channel.Samples.Select(v => (v - channel.Rest) / range).ToArray();
        }

        // Một nhịp là một lần vượt nửa biên độ từ dưới lên: rung nhỏ quanh đỉnh không đếm thành nhịp.
        private static int Beats(float[] progress)
        {
            var beats = 0;
            var wasUp = false;
            foreach (var p in progress)
            {
                var isUp = p >= 0.5f;
                if (isUp && !wasUp) beats++;
                wasUp = isUp;
            }
            return beats;
        }
    }
}
