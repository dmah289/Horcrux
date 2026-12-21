using System;
using System.IO;
using System.Reflection;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.Probe
{
    /// <summary>
    /// Chụp một cửa sổ Editor ra PNG từ bộ đệm của chính nó: đúng cả khi Unity bị che hay không focus, không cần vào Play.
    /// Đi qua GUIView nội bộ bằng reflection, kiểm trên Unity 6; đổi version thì kiểm lại.
    /// </summary>
    public static class WindowShot
    {
        /// <summary>Ảnh gồm cả thanh tab của ô dock. Cửa sổ nằm sau tab khác thì ném InvalidOperationException: pixel ở đó là của tab kia.</summary>
        /// <returns>Cỡ ảnh, dạng "rộng×cao" theo pixel.</returns>
        public static string Save(EditorWindow window, string pngPath)
        {
            var view = PlayProbe.Field<object>(window, "m_Parent");
            if (view == null || ViewProperty<EditorWindow>(view, "actualView") != window)
                throw new InvalidOperationException($"{window.GetType().Name} is not the visible tab, call Show() or Focus() first");

            PlayProbe.Call(view, "RepaintImmediately");
            var size = ViewProperty<Rect>(view, "position").size * EditorGUIUtility.pixelsPerPoint;
            int width = Mathf.RoundToInt(size.x), height = Mathf.RoundToInt(size.y);
            // RenderTextureReadWrite.Linear disables hardware sRGB conversion so GrabPixels preserves
            // exact screen sRGB bytes in Linear ColorSpace projects instead of double-gamma encoding.
            var target = RenderTexture.GetTemporary(width, height, 0, RenderTextureFormat.ARGB32, RenderTextureReadWrite.Linear);
            var shot = new Texture2D(width, height, TextureFormat.RGB24, false);
            var previous = RenderTexture.active;
            try
            {
                PlayProbe.Call(view, "GrabPixels", target, new Rect(0, 0, width, height));
                RenderTexture.active = target;
                shot.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                FlipRows(shot);
                File.WriteAllBytes(pngPath, shot.EncodeToPNG());
            }
            finally
            {
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(target);
                Object.DestroyImmediate(shot);
            }

            return $"{width}×{height}";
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
