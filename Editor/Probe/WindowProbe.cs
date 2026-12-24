using System;
using System.Linq;
using UnityEditor;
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
