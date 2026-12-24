using System;
using System.Text;
using UnityEditor;
using UnityEngine;
#if HORCRUX_SPRITE_EDITOR
using UnityEditor.U2D.Sprites;
#endif

namespace Horcrux.Editor.UIReskin
{
    /// <summary>
    /// Đọc và đặt 9-slice của sprite. Border tính bằng pixel của texture đã import, thứ tự Unity (trái, dưới, phải, trên).
    /// Texture nguồn lớn hơn Max Size bị thu khi import: rect và border co theo, số đo pixel từ art gốc không còn khớp.
    /// </summary>
    public static class SpriteSlicing
    {
        /// <summary>
        /// Mỗi texture Sprite trong folder một dòng: cỡ nguồn, Max Size (<c>SHRUNK</c> khi nguồn vượt), mode, PPU, rồi từng mảnh
        /// với rect và border.
        /// </summary>
        public static string Report(string folder)
        {
            var sb = new StringBuilder();
            foreach (var guid in AssetDatabase.FindAssets("t:Texture2D", new[] { folder }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                if (!(AssetImporter.GetAtPath(path) is TextureImporter importer) || importer.textureType != TextureImporterType.Sprite)
                    continue;
                importer.GetSourceTextureWidthAndHeight(out var width, out var height);
                sb.Append(path).Append(" src ").Append(width).Append('x').Append(height).Append(" max ").Append(importer.maxTextureSize);
                if (Mathf.Max(width, height) > importer.maxTextureSize)
                    sb.Append(" SHRUNK");
                sb.Append(' ').Append(importer.spriteImportMode).Append(" ppu ").Append(importer.spritePixelsPerUnit).Append('\n');
                foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(path))
                    if (asset is Sprite sprite)
                        sb.Append("  ").Append(sprite.name).Append(" rect ").Append(Rect(sprite.rect)).Append(" border ")
                            .Append(Border(sprite.border)).Append('\n');
            }
            return sb.ToString();
        }

        /// <summary>Mảnh có diện tích lớn nhất. LoadAssetAtPath&lt;Sprite&gt; trả mảnh đầu tiên, không phải mảnh chính.</summary>
        public static Sprite LargestSlice(string texturePath)
        {
            Sprite best = null;
            foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(texturePath))
                if (asset is Sprite sprite && (best == null || sprite.rect.width * sprite.rect.height > best.rect.width * best.rect.height))
                    best = sprite;
            return best != null ? best : throw new ArgumentException("không có sprite trong " + texturePath);
        }

        /// <summary>
        /// Art một mảnh mà importer Multiple tự cắt: chuyển Single và xoá bảng mảnh cũ trong .meta (danh sách mảnh và bảng
        /// internalID → tên), reimport, trả <c>đường dẫn: n mảnh cũ -> Single tên</c>. Reference tới mảnh cũ gãy: soát trước khi gọi.
        /// </summary>
        public static string MakeSingle(string texturePath)
        {
            var importer = (TextureImporter)AssetImporter.GetAtPath(texturePath);
            var oldSlices = 0;
            foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(texturePath))
                if (asset is Sprite)
                    oldSlices++;

            importer.spriteImportMode = SpriteImportMode.Single;
            // Đổi mode không xoá ba bảng của mảnh cũ; bảng sót lại giữ tên và fileID mảnh cũ qua mỗi lần reimport.
            var serialized = new SerializedObject(importer);
            serialized.Update();
            serialized.FindProperty("m_SpriteSheet.m_Sprites").ClearArray();
            serialized.FindProperty("m_SpriteSheet.m_NameFileIdTable").ClearArray();
            serialized.FindProperty("m_InternalIDToNameTable").ClearArray();
            serialized.ApplyModifiedPropertiesWithoutUndo();
            importer.SaveAndReimport();

            return texturePath + ": " + oldSlices + " mảnh cũ -> Single " + AssetDatabase.LoadAssetAtPath<Sprite>(texturePath).name;
        }

#if HORCRUX_SPRITE_EDITOR
        /// <summary>
        /// Đặt border cho một mảnh (Single hay Multiple), reimport, trả <c>tên: cũ -> mới</c>. spriteName null chỉ được khi
        /// texture có đúng một mảnh. Đọc dòng trả về trước khi ghi tiếp: border cũ là của art, ghi đè thì mất.
        /// </summary>
        public static string SetBorder(string texturePath, Vector4 border, string spriteName = null)
        {
            var importer = (TextureImporter)AssetImporter.GetAtPath(texturePath);
            var factories = new SpriteDataProviderFactories();
            factories.Init();
            var provider = factories.GetSpriteEditorDataProviderFromObject(importer);
            provider.InitSpriteEditorDataProvider();
            var rects = provider.GetSpriteRects();

            SpriteRect target = null;
            var names = "";
            foreach (var rect in rects)
            {
                names += " " + rect.name;
                if (spriteName == null ? rects.Length == 1 : rect.name == spriteName)
                    target = rect;
            }
            if (target == null)
                throw new ArgumentException(texturePath + ": chọn mảnh theo tên trong" + names);

            var old = target.border;
            if (old == border)
                return target.name + ": " + Border(old) + " (giữ)";
            target.border = border;
            provider.SetSpriteRects(rects);
            provider.Apply();
            importer.SaveAndReimport();
            return target.name + ": " + Border(old) + " -> " + Border(border);
        }

        /// <summary>
        /// Kéo rect của một mảnh (thường sau khi thay đè PNG của sprite Multiple bằng ảnh cỡ khác, giữ nguyên fileID trên prefab)
        /// về trọn texture đã import, kèm đặt border nếu truyền. <paramref name="spriteName"/> null chỉ khi texture có đúng một mảnh.
        /// </summary>
        public static string FitRectToTexture(string texturePath, Vector4? border = null, string spriteName = null)
        {
            var importer = (TextureImporter)AssetImporter.GetAtPath(texturePath);
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(texturePath);
            if (tex == null)
                throw new ArgumentException("không đọc được texture " + texturePath);

            var factories = new SpriteDataProviderFactories();
            factories.Init();
            var provider = factories.GetSpriteEditorDataProviderFromObject(importer);
            provider.InitSpriteEditorDataProvider();
            var rects = provider.GetSpriteRects();

            SpriteRect target = null;
            var names = "";
            foreach (var r in rects)
            {
                names += " " + r.name;
                if (spriteName == null ? rects.Length == 1 : r.name == spriteName)
                    target = r;
            }
            if (target == null)
                throw new ArgumentException(texturePath + ": chọn mảnh theo tên trong" + names);

            var oldRect = target.rect;
            var oldBorder = target.border;
            var newRect = new Rect(0, 0, tex.width, tex.height);
            var newBorder = border ?? oldBorder;
            if (oldRect == newRect && oldBorder == newBorder)
                return $"{target.name}: rect {Rect(oldRect)} border {Border(oldBorder)} (giữ)";

            target.rect = newRect;
            target.border = newBorder;
            provider.SetSpriteRects(rects);
            provider.Apply();
            if (newBorder != Vector4.zero)
            {
                var settings = new TextureImporterSettings();
                importer.ReadTextureSettings(settings);
                settings.spriteMeshType = SpriteMeshType.FullRect;
                importer.SetTextureSettings(settings);
            }
            importer.SaveAndReimport();
            return $"{target.name}: rect {Rect(oldRect)} -> {Rect(newRect)}, border {Border(oldBorder)} -> {Border(newBorder)}";
        }
#endif

        private static string Rect(Rect r) => $"{r.x:0},{r.y:0} {r.width:0}x{r.height:0}";

        private static string Border(Vector4 b) => $"({b.x:0},{b.y:0},{b.z:0},{b.w:0})";
    }
}
