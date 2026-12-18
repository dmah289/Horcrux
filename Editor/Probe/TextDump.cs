using System;
using System.Collections.Generic;
using LightSide;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.Probe
{
    /// <summary>Một chữ đang bật trong scene: đường dẫn từ object gốc và chữ đang vẽ.</summary>
    public readonly struct ShownText
    {
        public readonly string Path;
        public readonly string Text;
        public readonly UniTextBase Label;

        public ShownText(string path, string text, UniTextBase label)
        {
            Path = path;
            Text = text;
            Label = label;
        }
    }

    /// <summary>
    /// Liệt kê mọi UniText đang bật trong các scene đã nạp. Trả lời "màn này đang hiện những chữ gì" để so trước–sau hay tìm chữ
    /// không đi qua bảng dịch. Không biết chữ có bị che, canvas có tắt hay alpha có bằng 0 không.
    /// </summary>
    public static class TextDump
    {
        /// <param name="skipPaths">Bỏ chữ có đường dẫn chứa một trong các chuỗi này (bảng debug, nội dung ngẫu nhiên).</param>
        /// <returns>Xếp theo đường dẫn rồi theo chữ: hai lượt so được bằng diff dù thứ tự object khác nhau.</returns>
        public static List<ShownText> Active(params string[] skipPaths)
        {
            var found = new List<ShownText>();
            foreach (var label in Object.FindObjectsByType<UniTextBase>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                if (!label.enabled)
                    continue;

                var path = PathOf(label.transform);
                if (Array.Exists(skipPaths, path.Contains))
                    continue;

                // Chữ chưa dựng lần nào thì RenderedText rỗng.
                var rendered = label.RenderedText.ToString();
                found.Add(new ShownText(path, rendered.Length > 0 ? rendered : label.Text ?? "", label));
            }

            found.Sort((a, b) =>
            {
                var byPath = string.CompareOrdinal(a.Path, b.Path);
                return byPath != 0 ? byPath : string.CompareOrdinal(a.Text, b.Text);
            });
            return found;
        }

        private static string PathOf(Transform transform)
        {
            var path = transform.name;
            for (var parent = transform.parent; parent != null; parent = parent.parent)
                path = parent.name + "/" + path;
            return path;
        }
    }
}
