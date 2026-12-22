using System.Collections.Generic;
using System.IO;
using System.Runtime.CompilerServices;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;

namespace Horcrux.Editor.UI
{
    /// <summary>
    /// Accent color presets built into <c>HorcruxTokens.uss</c>.
    /// Windows can also attach a custom USS sheet redefining <c>--hx-accent*</c>.
    /// </summary>
    public enum HorcruxAccent
    {
        Amber,
        Coral,
        Emerald,
        Sky,
        Violet
    }

    /// <summary>
    /// Applies the shared Horcrux UI Toolkit design system (Dark/Light tokens + component styles)
    /// to an EditorWindow root, with cached stylesheet and icon lookups.
    /// </summary>
    public static class HorcruxTheme
    {
        private const string RootClass  = "hx-root";
        private const string DarkClass  = "hx-dark";
        private const string LightClass = "hx-light";

        private static readonly string[] AccentClasses =
        {
            "hx-accent-amber",
            "hx-accent-coral",
            "hx-accent-emerald",
            "hx-accent-sky",
            "hx-accent-violet"
        };

        private static StyleSheet _tokensSheet;
        private static StyleSheet _componentsSheet;
        private static Texture2D _checkerboard;
        private static readonly Dictionary<string, Texture2D> IconCache = new();

        public static void Apply(VisualElement root, HorcruxAccent accent = HorcruxAccent.Amber)
        {
            EnsureCoreSheets();

            AddSheetOnce(root, _tokensSheet);
            AddSheetOnce(root, _componentsSheet);

            root.AddToClassList(RootClass);
            ApplySkin(root, EditorGUIUtility.isProSkin);
            SetAccent(root, accent);
        }

        public static void ApplySkin(VisualElement root, bool isDark)
        {
            root.EnableInClassList(DarkClass, isDark);
            root.EnableInClassList(LightClass, !isDark);
        }

        public static void SetAccent(VisualElement root, HorcruxAccent accent)
        {
            int target = (int)accent;
            for (int i = 0; i < AccentClasses.Length; i++)
                root.EnableInClassList(AccentClasses[i], i == target);
        }

        /// <summary>
        /// Loads a <see cref="StyleSheet"/> relative to the calling C# file so Horcrux stays
        /// relocatable across projects without hardcoded <c>Assets/Horcrux/...</c> paths.
        /// </summary>
        public static StyleSheet LoadRelativeStyleSheet(string relativePath, [CallerFilePath] string callerPath = "")
        {
            string dir = Path.GetDirectoryName(callerPath);
            if (string.IsNullOrEmpty(dir)) return null;

            string fullPath = Path.GetFullPath(Path.Combine(dir, relativePath)).Replace('\\', '/');
            string assetPath = ToAssetRelativePath(fullPath);
            return string.IsNullOrEmpty(assetPath) ? null : AssetDatabase.LoadAssetAtPath<StyleSheet>(assetPath);
        }

        public static Texture2D LoadIcon(string iconName)
        {
            if (string.IsNullOrEmpty(iconName)) return null;
            if (IconCache.TryGetValue(iconName, out Texture2D cached)) return cached;

            Texture2D tex = EditorGUIUtility.FindTexture(iconName);
            IconCache[iconName] = tex;
            return tex;
        }

        /// <summary>
        /// Cached 512x512 neutral checkerboard texture (8px cells) for displaying alpha transparency behind sprites and cutouts
        /// without triggering Unity UI Toolkit's per-repaint <c>background-repeat: repeat</c> mesh allocation.
        /// </summary>
        public static Texture2D CheckerboardTexture
        {
            get
            {
                if (_checkerboard != null) return _checkerboard;
                const int size = 512;
                const int cell = 8;
                var tex = new Texture2D(size, size, TextureFormat.RGB24, false)
                {
                    hideFlags = HideFlags.HideAndDontSave,
                    filterMode = FilterMode.Point,
                    wrapMode = TextureWrapMode.Clamp
                };
                var a = new Color32(102, 102, 102, 255);
                var b = new Color32(132, 132, 132, 255);
                var pixels = new Color32[size * size];
                for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                    pixels[y * size + x] = (((x / cell) + (y / cell)) & 1) == 0 ? a : b;
                tex.SetPixels32(pixels);
                tex.Apply(false, true);
                _checkerboard = tex;
                return _checkerboard;
            }
        }

        private static void EnsureCoreSheets()
        {
            if (_tokensSheet == null)
                _tokensSheet = LoadRelativeStyleSheet("Styles/HorcruxTokens.uss");
            if (_componentsSheet == null)
                _componentsSheet = LoadRelativeStyleSheet("Styles/HorcruxComponents.uss");
        }

        private static void AddSheetOnce(VisualElement root, StyleSheet sheet)
        {
            if (sheet != null && !root.styleSheets.Contains(sheet))
                root.styleSheets.Add(sheet);
        }

        private static string ToAssetRelativePath(string normalizedFullPath)
        {
            int assetsIdx = normalizedFullPath.IndexOf("/Assets/", System.StringComparison.OrdinalIgnoreCase);
            if (assetsIdx >= 0) return normalizedFullPath.Substring(assetsIdx + 1);

            int packagesIdx = normalizedFullPath.IndexOf("/Packages/", System.StringComparison.OrdinalIgnoreCase);
            if (packagesIdx >= 0) return normalizedFullPath.Substring(packagesIdx + 1);

            return null;
        }
    }
}
