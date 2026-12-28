using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using Horcrux.Editor.UI;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.Probe
{
    /// <summary>
    /// Chụp một cửa sổ Editor ra PNG từ bộ đệm của chính nó: đúng cả khi Unity bị che hay không focus, không cần vào Play.
    /// Đi qua GUIView nội bộ bằng reflection, kiểm trên Unity 6; đổi version thì kiểm lại.
    /// </summary>
    public static class WindowShot
    {
        private static readonly List<TimeValue> ZeroTransition = new() { new TimeValue(0f) };

        /// <summary>
        /// Ảnh gồm cả thanh tab của ô dock. Cửa sổ nằm sau tab khác thì ném InvalidOperationException: pixel ở đó là của tab kia.
        /// Mặc định <paramref name="settleTransitions"/> tắt tạm CSS <c>transition-duration</c> trên toàn cây <c>hierarchy</c>
        /// của UI Toolkit quanh lúc repaint để tránh bắt màu cũ ở t=0 sau khi vừa đổi theme/class, rồi trả lại inline style gốc.
        /// </summary>
        /// <returns>Cỡ ảnh, dạng "rộng×cao" theo pixel.</returns>
        public static string Save(EditorWindow window, string pngPath, bool settleTransitions = true)
        {
            object view = VisibleView(window);

            List<(VisualElement Element, StyleList<TimeValue> Saved)> savedTransitions = null;
            if (settleTransitions && window.rootVisualElement != null)
            {
                savedTransitions = new List<(VisualElement, StyleList<TimeValue>)>(16);
                SuppressTransitions(window.rootVisualElement, savedTransitions);
            }

            RenderTexture target = null;
            Texture2D shot = null;
            var previous = RenderTexture.active;
            int width, height;
            try
            {
                PlayProbe.Call(view, "RepaintImmediately");
                var size = ViewProperty<Rect>(view, "position").size * EditorGUIUtility.pixelsPerPoint;
                width = Mathf.RoundToInt(size.x);
                height = Mathf.RoundToInt(size.y);
                // RenderTextureReadWrite.Linear disables hardware sRGB conversion so GrabPixels preserves
                // exact screen sRGB bytes in Linear ColorSpace projects instead of double-gamma encoding.
                target = RenderTexture.GetTemporary(width, height, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
                shot = new Texture2D(width, height, TextureFormat.RGB24, false);

                PlayProbe.Call(view, "GrabPixels", target, new Rect(0, 0, width, height));
                RenderTexture.active = target;
                shot.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                FlipRows(shot);
                File.WriteAllBytes(pngPath, shot.EncodeToPNG());
            }
            finally
            {
                RenderTexture.active = previous;
                if (target != null) RenderTexture.ReleaseTemporary(target);
                if (shot != null) Object.DestroyImmediate(shot);

                if (savedTransitions != null)
                {
                    for (int i = 0; i < savedTransitions.Count; i++)
                        savedTransitions[i].Element.style.transitionDuration = savedTransitions[i].Saved;
                }
            }

            return $"{width}×{height}";
        }

        /// <summary>
        /// Chụp một cửa sổ UI Toolkit dùng <see cref="HorcruxTheme"/> ở cả hai skin Dark và Light,
        /// tự khôi phục đúng class <c>.hx-dark</c>/<c>.hx-light</c> ban đầu trong <c>finally</c>.
        /// </summary>
        public static string SaveDarkLight(EditorWindow window, string darkPngPath, string lightPngPath, bool settleTransitions = true)
        {
            if (window == null) throw new ArgumentNullException(nameof(window));
            VisualElement root = window.rootVisualElement;
            bool wasDark = root != null ? root.ClassListContains("hx-dark") : EditorGUIUtility.isProSkin;
            try
            {
                if (root != null) HorcruxTheme.ApplySkin(root, true);
                string size = Save(window, darkPngPath, settleTransitions);
                if (root != null) HorcruxTheme.ApplySkin(root, false);
                Save(window, lightPngPath, settleTransitions);
                return size;
            }
            finally
            {
                if (root != null) HorcruxTheme.ApplySkin(root, wasDark);
            }
        }

        /// <summary>GUIView chứa cửa sổ; cửa sổ nằm sau tab khác thì ném InvalidOperationException.</summary>
        internal static object VisibleView(EditorWindow window)
        {
            var view = PlayProbe.Field<object>(window, "m_Parent");
            if (view == null || ViewProperty<EditorWindow>(view, "actualView") != window)
                throw new InvalidOperationException($"{window.GetType().Name} is not the visible tab, call Show() or Focus() first");
            return view;
        }

        private static void SuppressTransitions(
            VisualElement ve,
            List<(VisualElement Element, StyleList<TimeValue> Saved)> saved)
        {
            if (HasNonZeroTransition(ve))
            {
                StyleList<TimeValue> inline = ve.style.transitionDuration;
                StyleList<TimeValue> snapshot = inline.keyword == StyleKeyword.Undefined && inline.value != null
                    ? new StyleList<TimeValue>(new List<TimeValue>(inline.value))
                    : inline;
                saved.Add((ve, snapshot));
                ve.style.transitionDuration = new StyleList<TimeValue>(ZeroTransition);
            }

            int childCount = ve.hierarchy.childCount;
            for (int i = 0; i < childCount; i++)
                SuppressTransitions(ve.hierarchy[i], saved);
        }

        private static bool HasNonZeroTransition(VisualElement ve)
        {
            var resolved = ve.resolvedStyle.transitionDuration;
            if (resolved != null)
            {
                foreach (var t in resolved)
                {
                    if (t.value > 0f) return true;
                }
            }

            var inline = ve.style.transitionDuration;
            if (inline.keyword == StyleKeyword.Undefined && inline.value != null)
            {
                for (int i = 0; i < inline.value.Count; i++)
                {
                    if (inline.value[i].value > 0f) return true;
                }
            }

            return false;
        }

        // GrabPixels trả hàng trên cùng trước, texture tính từ hàng dưới lên.
        private static void FlipRows(Texture2D texture)
        {
            int width = texture.width, height = texture.height;
            var source = texture.GetPixels32();
            var flipped = new Color32[source.Length];
            for (var y = 0; y < height; y++)
                Array.Copy(source, y * width, flipped, (height - 1 - y) * width, width);
            texture.SetPixels32(flipped);
        }

        private static T ViewProperty<T>(object view, string name)
        {
            const BindingFlags flags = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
            return (T)view.GetType().GetProperty(name, flags).GetValue(view);
        }
    }
}
