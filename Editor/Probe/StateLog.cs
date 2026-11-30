using System;
using System.Text;
using System.Threading;
using Cysharp.Threading.Tasks;
using UnityEngine;

namespace Horcrux.Editor.Probe
{
    /// <summary>
    /// Dòng thời gian của một trạng thái tóm thành chuỗi: mỗi frame, sau LateUpdate (Spine, Animator, tween đã tính xong frame đó),
    /// đọc <c>state()</c> và ghi một dòng <c>t=… &lt;chuỗi&gt;</c> khi chuỗi đổi. Trả lời "chặng nào bắt đầu lúc nào, cờ nào bật
    /// lúc nào" mà không ghi mỗi frame. Thời gian là <c>Time.time</c> tính từ lúc tạo hay lần <see cref="Restart"/> gần nhất.
    /// </summary>
    public sealed class StateLog : IDisposable
    {
        private readonly StringBuilder _sb;
        private readonly Func<string> _state;
        private readonly CancellationTokenSource _cts;
        private float _t0;
        private string _last;
        private bool _stopped;

        private StateLog(StringBuilder sb, Func<string> state, CancellationToken ct)
        {
            _sb = sb;
            _state = state;
            _cts = CancellationTokenSource.CreateLinkedTokenSource(ct);
            _t0 = Time.time;
        }

        /// <summary>Bắt đầu theo dõi tới khi Dispose hay ct huỷ. <c>state</c> ném thì ghi một dòng lỗi rồi dừng.</summary>
        public static StateLog Start(StringBuilder sb, Func<string> state, CancellationToken ct)
        {
            var log = new StateLog(sb, state, ct);
            log.LoopAsync(log._cts.Token).Forget();
            return log;
        }

        /// <summary>Giây kể từ gốc thời gian hiện tại.</summary>
        public float Elapsed => Time.time - _t0;

        /// <summary>
        /// Đặt gốc thời gian về bây giờ và ghi lại trạng thái hiện tại ở lần đọc kế. Gọi ngay trước thao tác cần đo (trong
        /// <c>begin</c> của <c>FrameRecorder.RecordAsync</c> thì t=0 trùng frame 0 của ảnh).
        /// </summary>
        public void Restart()
        {
            _t0 = Time.time;
            _last = null;
        }

        /// <summary>Ghi một mốc của script lên cùng dòng thời gian (thao tác vừa gõ, vật vừa chạm).</summary>
        public void Note(string text) => _sb.Append("  t=").Append(Elapsed.ToString("F3")).Append(" * ").Append(text).Append('\n');

        /// <summary>Dừng theo dõi; gọi nhiều lần không sao. Nguồn huỷ được trả ở vòng đọc khi nó thoát.</summary>
        public void Dispose()
        {
            if (!_stopped)
                _cts.Cancel();
        }

        private async UniTaskVoid LoopAsync(CancellationToken ct)
        {
            try
            {
                await ReadUntilCancelledAsync(ct);
            }
            finally
            {
                _stopped = true;
                _cts.Dispose();
            }
        }

        private async UniTask ReadUntilCancelledAsync(CancellationToken ct)
        {
            // Chờ trước khi đọc: lần đọc đầu cũng ở PostLateUpdate, và không chạy trong Start khi người gọi chưa cầm được log.
            while (!await UniTask.Yield(PlayerLoopTiming.PostLateUpdate, ct).SuppressCancellationThrow())
            {
                string now;
                try
                {
                    now = _state();
                }
                catch (Exception e)
                {
                    _sb.Append("  t=").Append(Elapsed.ToString("F3")).Append(" StateLog dừng: state ném ").Append(e.Message).Append('\n');
                    return;
                }
                if (now != _last)
                {
                    _last = now;
                    _sb.Append("  t=").Append(Elapsed.ToString("F3")).Append(' ').Append(now).Append('\n');
                }
            }
        }
    }
}
