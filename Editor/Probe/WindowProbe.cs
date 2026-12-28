using System;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;

namespace Horcrux.Editor.Probe
{
    /// <summary>Đọc chữ, bấm nút của một cửa sổ Editor UI Toolkit từ eval hay test, không cần focus, không cần toạ độ.</summary>
    public static class WindowProbe
    {
        /// <summary>Mọi chữ đang hiện (nhãn, nút, ô tích, ô nhập) theo thứ tự cây, mỗi chữ một dòng; chữ rỗng thì bỏ.</summary>
        public static string Texts(EditorWindow window)
        {
            if (window == null) throw new ArgumentNullException(nameof(window));
            return string.Join("\n", window.rootVisualElement.Query<TextElement>().ToList()
                .Where(element => !string.IsNullOrWhiteSpace(element.text) && IsShown(element)).Select(element => element.text));
        }

        /// <summary>
        /// Bấm nút đang hiện duy nhất có chữ bắt đầu bằng <paramref name="text"/>; chữ gồm cả <see cref="Label"/> con.
        /// Không có, có nhiều hơn một, hay nút đang tắt thì ném <see cref="InvalidOperationException"/> kèm chữ mọi nút đang hiện.
        /// </summary>
        public static void Click(EditorWindow window, string text)
        {
            if (window == null) throw new ArgumentNullException(nameof(window));
            var shown = window.rootVisualElement.Query<Button>().ToList().FindAll(IsShown);
            var hits = shown.FindAll(button => TextOf(button).StartsWith(text, StringComparison.Ordinal));
            if (hits.Count != 1)
                throw new InvalidOperationException(
                    $"\"{text}\" matches {hits.Count} buttons, shown: {string.Join(" | ", shown.ConvertAll(TextOf))}");
            Click(hits[0]);
        }

        /// <summary>Bấm thẳng một nút đã có. Nút đang tắt thì ném <see cref="InvalidOperationException"/>.</summary>
        public static void Click(Button button)
        {
            if (button == null) throw new ArgumentNullException(nameof(button));
            if (!button.enabledInHierarchy) throw new InvalidOperationException($"\"{TextOf(button)}\" is disabled");
            using var evt = NavigationSubmitEvent.GetPooled();
            evt.target = button; // thiếu target thì clicked không được gọi
            button.SendEvent(evt);
        }

        /// <summary>
        /// Chữ đang bật mà bị khung <c>overflow: hidden</c> tổ tiên cắt quá <paramref name="tolerance"/> px, mỗi chữ một dòng;
        /// rỗng là không chữ nào. Phần cuộn ra ngoài của <see cref="ScrollView"/> không tính là cắt.
        /// </summary>
        public static string CutTexts(EditorWindow window, float tolerance = 3f)
        {
            Settle(window);
            var report = new StringBuilder();
            window.rootVisualElement.Query<TextElement>().ForEach(element =>
            {
                if (string.IsNullOrWhiteSpace(element.text) || !IsShown(element)) return;
                Rect rect = element.worldBound, seen = VisiblePart(element);
                var lost = new Vector2(rect.width - seen.width, rect.height - seen.height);
                if (rect.width >= 1f && rect.height >= 1f && lost.x <= tolerance && lost.y <= tolerance) return;
                report.Append('"').Append(element.text).Append("\" ").Append(ClassesOf(element))
                    .Append($" {rect.width:0.#}×{rect.height:0.#}, cut {lost.x:0.#}×{lost.y:0.#}\n");
            });
            return report.ToString();
        }

        /// <summary>
        /// Cây con của <paramref name="count"/> phần tử đang hiện đầu tiên mang <paramref name="className"/>: mỗi phần tử một dòng
        /// thụt theo tầng, class, khung <c>layout</c> (x, y trong cha), chữ.
        /// </summary>
        public static string Layout(EditorWindow window, string className, int count = 1)
        {
            Settle(window);
            var report = new StringBuilder();
            void Write(VisualElement element, int depth)
            {
                Rect box = element.layout;
                report.Append(' ', depth * 2).Append(element.GetType().Name).Append(' ').Append(ClassesOf(element))
                    .Append($" {box.x:0.#},{box.y:0.#} {box.width:0.#}×{box.height:0.#}");
                if (element.resolvedStyle.display == DisplayStyle.None) report.Append(" hidden");
                if (element is TextElement { text: { Length: > 0 } text }) report.Append(" \"").Append(text).Append('"');
                report.Append('\n');
                for (int i = 0; i < element.hierarchy.childCount; i++) Write(element.hierarchy[i], depth + 1);
            }
            foreach (var element in window.rootVisualElement.Query(className: className).ToList().Where(IsShown).Take(count))
                Write(element, 0);
            return report.ToString();
        }

        // Vừa đổi cỡ hay dựng lại cây thì layout còn của lượt trước.
        private static void Settle(EditorWindow window)
        {
            if (window == null) throw new ArgumentNullException(nameof(window));
            PlayProbe.Call(WindowShot.VisibleView(window), "RepaintImmediately");
        }

        private static Rect VisiblePart(VisualElement element)
        {
            Rect seen = element.worldBound;
            for (var clip = element.hierarchy.parent; clip != null; clip = clip.hierarchy.parent)
            {
                if (clip.ClassListContains(ScrollView.viewportUssClassName)) break;
                if (!(bool)PlayProbe.Call(clip, "ShouldClip")) continue; // IResolvedStyle không có overflow
                Rect bound = clip.worldBound;
                seen = Rect.MinMaxRect(Mathf.Max(seen.xMin, bound.xMin), Mathf.Max(seen.yMin, bound.yMin),
                    Mathf.Min(seen.xMax, bound.xMax), Mathf.Min(seen.yMax, bound.yMax));
            }
            return new Rect(seen.x, seen.y, Mathf.Max(0f, seen.width), Mathf.Max(0f, seen.height));
        }

        private static string ClassesOf(VisualElement element) => "." + string.Join(".", element.GetClasses());

        private static string TextOf(Button button) =>
            button.text + string.Concat(button.Query<Label>().ToList().Select(label => label.text));

        private static bool IsShown(VisualElement element)
        {
            for (; element != null; element = element.hierarchy.parent)
                if (element.resolvedStyle.display == DisplayStyle.None) return false;
            return true;
        }
    }
}
