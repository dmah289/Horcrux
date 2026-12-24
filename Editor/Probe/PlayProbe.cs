using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using System.Threading;
using Cysharp.Threading.Tasks;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.Probe
{
    /// <summary>
    /// Phần chung của script đo chạy trong Play qua playrun.sh: ghi file kết quả và cờ .done ở mọi đường ra, chờ object theo tên,
    /// đọc field và gọi method không public kể cả khai trên base, ghi bước đang làm để lượt bị huỷ nói được nó dừng ở đâu.
    /// </summary>
    public static class PlayProbe
    {
        private const BindingFlags DeclaredInstance =
            BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly;

        // Ngoài dải ngón thật và chuột để không đụng dữ liệu con trỏ của chúng.
        private const int SwipeFingerId = 90;

        private static string _step;
        private static float _stepSince;

        public static string DoneFlagPath(string outPath) => outPath + ".done";

        /// <summary>
        /// Chạy body trong đời phiên Play rồi ghi "kết quả + LOG" ra outPath và cờ .done, kể cả khi body ném hay thoát Play.
        /// LOG gom lỗi console và exception của body, mỗi lỗi kèm bước Step đang làm lúc đó.
        /// </summary>
        public static void Run(string outPath, Func<StringBuilder, CancellationToken, UniTask> body)
        {
            File.Delete(DoneFlagPath(outPath));
            _step = null;
            RunAsync(outPath, body, Application.exitCancellationToken).Forget();
        }

        /// <summary>
        /// Ghi bước script đang làm. Body ném hay bị huỷ (thoát Play, runner hết giờ) thì LOG ghi bước cuối kèm số giây đã ở đó:
        /// một lượt chờ không bao giờ tới vẫn cho biết nó chờ gì. Vòng chờ tự viết trong script gọi trước vòng.
        /// </summary>
        public static void Step(string what)
        {
            _step = what;
            _stepSince = Time.realtimeSinceStartup;
        }

        /// <summary>Chờ tới khi có GameObject đang active mang đúng tên; kiểm mỗi frame ở Update.</summary>
        public static async UniTask<GameObject> WaitForActiveAsync(string objectName, CancellationToken ct)
        {
            Step("chờ object " + objectName);
            while (true)
            {
                foreach (var t in Object.FindObjectsByType<Transform>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
                    if (t.name == objectName)
                        return t.gameObject;
                await UniTask.Yield(ct);
            }
        }

        /// <summary>
        /// Chờ tới khi scene mang đúng tên đã nạp xong; kiểm mỗi frame ở Update. Gọi service của game trước khi scene chứa nó nạp
        /// là chạy trước boot: game kẹt ở màn chờ.
        /// </summary>
        public static async UniTask<Scene> WaitForSceneAsync(string sceneName, CancellationToken ct)
        {
            Step("chờ scene " + sceneName);
            while (true)
            {
                var scene = SceneManager.GetSceneByName(sceneName);
                if (scene.isLoaded)
                    return scene;
                await UniTask.Yield(ct);
            }
        }

        /// <summary>
        /// Bấm như ngón tay: pointerDown, pointerUp, pointerClick vào handler gần nhất từ target lên cha. Nút nghe ở down hay up
        /// đều nhận; không đi qua raycast nên object bị che vẫn nhận. Cần EventSystem trong scene.
        /// </summary>
        public static void Click(GameObject target)
        {
            var data = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            ExecuteEvents.ExecuteHierarchy(target, data, ExecuteEvents.pointerDownHandler);
            ExecuteEvents.ExecuteHierarchy(target, data, ExecuteEvents.pointerUpHandler);
            ExecuteEvents.ExecuteHierarchy(target, data, ExecuteEvents.pointerClickHandler);
        }

        /// <summary>
        /// Chạm thật vào tâm khung của target thì ai nhận: raycast mọi raycaster của EventSystem tại tâm ScreenBox, lấy hit trên
        /// cùng và handler click gần nhất từ hit lên cha, so với handler Click(target) tới. Click và Button.onClick.Invoke bỏ qua
        /// raycast nên vẫn xanh khi lớp phủ (bàn phím PIN, màn hướng dẫn, nền trong suốt) che nút. Trả "ok: …" hay "CHẶN: …".
        /// Gọi trong Play, sau khi layout chạy; không có EventSystem thì ném InvalidOperationException.
        /// </summary>
        public static string ClickReceiver(GameObject target)
        {
            var events = RequireEventSystem(nameof(ClickReceiver));
            var point = PointerPosition(target);
            var expected = ExecuteEvents.GetEventHandler<IPointerClickHandler>(target);
            var at = $"({point.x:F0},{point.y:F0})";
            if (!TryRaycastTop(events, point, out var top))
                return $"CHẶN: {target.name} tại {at} không trúng gì, Click(target) tới {Name(expected)}";
            var hit = top.gameObject;
            var handler = ExecuteEvents.GetEventHandler<IPointerClickHandler>(hit);
            return handler != null && handler == expected
                ? $"ok: {target.name} tại {at} trúng {hit.name} → {handler.name}"
                : $"CHẶN: {target.name} tại {at} trúng {hit.name} → {Name(handler)}, Click(target) tới {Name(expected)}";
        }

        /// <summary>
        /// Điểm (u, v) của khung target trên màn, mặc định là tâm, theo toạ độ EventSystem (gốc dưới trái) — điểm đưa vào HitAt,
        /// Press, FrameSheet.PixelAsync. u đi từ trái, v từ dưới, 0 tới 1. ScreenBox gốc trên trái: tự đổi hay quên lật trục y.
        /// Gọi trong Play, sau khi layout chạy.
        /// </summary>
        public static Vector2 PointerPosition(GameObject target, float u = 0.5f, float v = 0.5f)
        {
            var box = ScreenBox.Of(target);
            return new Vector2(Mathf.Lerp(box.Left, box.Right, u), Screen.height - Mathf.Lerp(box.Bottom, box.Top, v));
        }

        /// <summary>Object trên cùng mà chạm thật tại point (gốc dưới trái) gặp, qua mọi raycaster của EventSystem; không trúng gì thì null.</summary>
        public static GameObject HitAt(Vector2 point) =>
            TryRaycastTop(RequireEventSystem(nameof(HitAt)), point, out var top) ? top.gameObject : null;

        /// <summary>
        /// Đặt ngón xuống như thật: raycast tại point, pointerDown vào handler gần nhất từ hit trên cùng lên cha, không có thì
        /// handler click như EventSystem. pointerPress của kết quả là object nhận, null khi không ai nhận. Nhấc bằng Release.
        /// </summary>
        public static PointerEventData Press(Vector2 point, int pointerId = 0)
        {
            var events = RequireEventSystem(nameof(Press));
            var press = new PointerEventData(events)
            {
                pointerId = pointerId, position = point, pressPosition = point, button = PointerEventData.InputButton.Left
            };
            if (!TryRaycastTop(events, point, out var top))
                return press;

            press.pointerCurrentRaycast = press.pointerPressRaycast = top;
            press.rawPointerPress = top.gameObject;
            var receiver = ExecuteEvents.ExecuteHierarchy(top.gameObject, press, ExecuteEvents.pointerDownHandler);
            if (receiver == null)
                receiver = ExecuteEvents.GetEventHandler<IPointerClickHandler>(top.gameObject);
            press.pointerPress = receiver;
            return press;
        }

        /// <summary>
        /// Nhấc ngón đã Press: pointerUp tới object Press chọn, như EventSystem. Không gửi pointerClick: giữ rồi nhả trên một nút
        /// không bấm nút đó; cần bấm thì Click.
        /// </summary>
        public static void Release(PointerEventData press)
        {
            if (press.pointerPress != null)
                ExecuteEvents.Execute(press.pointerPress, press, ExecuteEvents.pointerUpHandler);
            press.pointerPress = null;
        }

        /// <summary>
        /// Chạm rồi trượt đều từ from tới to trong seconds giây thật rồi nhấc, mỗi frame một mẫu, qua đúng đường xử lý chạm của
        /// StandaloneInputModule: ngưỡng kéo, kéo thì huỷ click, ScrollRect giành ngón khỏi nút là hành vi thật như trên máy. Khác
        /// Release, nhấc tại chỗ là bấm thật. Trả về ngay khi EventSystem gửi xong up, click, endDrag.
        /// </summary>
        public static async UniTask SwipeAsync(Vector2 from, Vector2 to, float seconds, CancellationToken ct)
        {
            if (RequireEventSystem(nameof(SwipeAsync)).currentInputModule is not StandaloneInputModule module)
                throw new InvalidOperationException(nameof(SwipeAsync) + ": input module is not StandaloneInputModule");

            var start = Time.realtimeSinceStartup;
            SendTouch(module, from, TouchPhase.Began);
            var progress = 0f;
            while (progress < 1f)
            {
                await UniTask.Yield(ct);
                progress = seconds > 0f ? Mathf.Clamp01((Time.realtimeSinceStartup - start) / seconds) : 1f;
                SendTouch(module, Vector2.Lerp(from, to, progress), TouchPhase.Moved);
            }

            await UniTask.Yield(ct);
            SendTouch(module, to, TouchPhase.Ended);
        }

        /// <summary>Chạm nhanh rồi nhấc tại point như ngón tay: raycast thật, nút bị che thì không nhận.</summary>
        public static UniTask TapAsync(Vector2 point, CancellationToken ct) => SwipeAsync(point, point, 0.05f, ct);

        // Thân vòng lặp của StandaloneInputModule.ProcessTouchEvents với một Touch dựng tay: Input không nhận chạm giả trong Editor.
        private static void SendTouch(StandaloneInputModule module, Vector2 point, TouchPhase phase)
        {
            var args = new object[] { new Touch { fingerId = SwipeFingerId, position = point, phase = phase }, false, false };
            var pointer = (PointerEventData)Call(module, "GetTouchPointerEventData", args);
            var released = (bool)args[2];
            Call(module, "ProcessTouchPress", pointer, args[1], released);
            if (released)
            {
                Call(module, "RemovePointerData", pointer);
                return;
            }
            Call(module, "ProcessMove", pointer);
            Call(module, "ProcessDrag", pointer);
        }

        private static EventSystem RequireEventSystem(string caller)
        {
            var events = EventSystem.current;
            if (events == null)
                throw new InvalidOperationException(caller + ": no EventSystem in the scene");
            return events;
        }

        private static bool TryRaycastTop(EventSystem events, Vector2 point, out RaycastResult top)
        {
            var hits = new List<RaycastResult>();
            events.RaycastAll(new PointerEventData(events) { position = point }, hits);
            top = hits.Count > 0 ? hits[0] : default;
            return hits.Count > 0;
        }

        private static string Name(GameObject go) => go != null ? go.name : "không handler";

        /// <summary>Đọc field theo tên, kể cả private khai trên base: GetField(NonPublic) không thấy private của base.</summary>
        public static T Field<T>(object target, string fieldName) => (T)FindField(target.GetType(), fieldName).GetValue(target);

        /// <summary>Gọi method theo tên, kể cả private khai trên base. Trùng tên nhiều overload thì ném AmbiguousMatchException.</summary>
        public static object Call(object target, string methodName, params object[] args) =>
            FindMethod(target.GetType(), methodName).Invoke(target, args);

        private static async UniTaskVoid RunAsync(string outPath, Func<StringBuilder, CancellationToken, UniTask> body, CancellationToken ct)
        {
            var result = new StringBuilder();
            var log = new StringBuilder();
            Application.LogCallback onLog = (message, stackTrace, type) =>
            {
                if (type is LogType.Error or LogType.Exception or LogType.Assert)
                    log.Append('[').Append(type).Append("] ").Append(StepLabel()).Append(message).Append('\n').Append(stackTrace).Append('\n');
            };
            Application.logMessageReceived += onLog;
            try
            {
                await body(result, ct);
            }
            catch (Exception e)
            {
                if (_step != null)
                    log.Append("probe: dừng ở bước \"").Append(_step).Append("\" sau ")
                       .Append((Time.realtimeSinceStartup - _stepSince).ToString("F1")).Append(" s\n");
                log.Append("probe: ").Append(e).Append('\n');
            }
            finally
            {
                Application.logMessageReceived -= onLog;
                File.WriteAllText(outPath, result.Append("\nLOG\n").Append(log).ToString());
                File.WriteAllText(DoneFlagPath(outPath), "1");
            }
        }

        private static string StepLabel() => _step != null ? "(" + _step + ") " : "";

        private static FieldInfo FindField(Type type, string fieldName)
        {
            for (var t = type; t != null; t = t.BaseType)
            {
                var field = t.GetField(fieldName, DeclaredInstance);
                if (field != null)
                    return field;
            }
            throw new MissingFieldException(type.FullName, fieldName);
        }

        private static MethodInfo FindMethod(Type type, string methodName)
        {
            for (var t = type; t != null; t = t.BaseType)
            {
                var method = t.GetMethod(methodName, DeclaredInstance);
                if (method != null)
                    return method;
            }
            throw new MissingMethodException(type.FullName, methodName);
        }
    }
}
