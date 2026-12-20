using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using LightSide;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.Localization
{
    /// <summary>A font asset of the build that holds only what some languages need from a complete font file kept outside the build.</summary>
    public sealed class LocalizationFont
    {
        public string AssetPath { get; }
        public string SourcePath { get; }

        /// <summary>Empty for a font of signs no text holds, such as currency signs: it holds its <see cref="Characters"/> and nothing more.</summary>
        public IReadOnlyList<string> Languages { get; }

        /// <summary>
        /// Held whatever the texts use: the everyday set of each language (<see cref="LocalizationCharacterSets"/>), and what only
        /// code shows, such as the currency sign of a store price.
        /// </summary>
        public string Characters { get; }

        /// <summary>
        /// The only texts this font draws, null for every text. For a scene in the player that shows a few texts: pointing it at the
        /// font the bundles carry puts that whole font into the build twice.
        /// </summary>
        public IReadOnlyCollection<string> Keys { get; }

        public LocalizationFont(string assetPath, string sourcePath, IReadOnlyList<string> languages, string characters = "",
            IReadOnlyCollection<string> keys = null)
        {
            AssetPath = assetPath;
            SourcePath = sourcePath;
            Languages = languages;
            Characters = characters;
            Keys = keys;
        }

        public bool Draws(string key) => Keys == null || Keys.Contains(key);
    }

    /// <summary>
    /// The fonts of one project against one sheet: which characters nothing can draw, and what each font asset has to hold.
    /// Reads complete font files, so nothing has to be imported before it can be checked or measured.
    /// </summary>
    public sealed class LocalizationFonts : IDisposable
    {
        private readonly LocalizationSheet _sheet;
        private readonly List<UniTextFont> _mainFonts = new();
        private readonly List<(LocalizationFont Font, UniTextFont Source, byte[] Data)> _sources = new();

        /// <summary>
        /// The game's stack with complete fonts behind it, to measure a text before its font is cut. Null when the project
        /// declares no stack. Lives until Dispose.
        /// </summary>
        public UniTextFontStack Stack { get; }

        public LocalizationFonts(LocalizationSheet sheet, ALocalizationImportProject project, LocalizationIssues issues)
        {
            _sheet = sheet;
            if (project.FontStackPath == null)
                return;

            var gameStack = AssetDatabase.LoadAssetAtPath<UniTextFontStack>(project.FontStackPath);
            if (gameStack == null)
            {
                issues.Block("không thấy bộ font của game: " + project.FontStackPath);
                return;
            }

            foreach (FontFamily family in gameStack.Families)
                _mainFonts.Add(family.primary);

            var inGame = new HashSet<string>();
            for (UniTextFontStack stack = gameStack; stack != null; stack = stack.FallbackStack)
                inGame.UnionWith(stack.Families.Select(family => AssetDatabase.GetAssetPath(family.primary)));

            // Reading a complete font is slow, so one whose languages have no text yet is skipped.
            foreach (LocalizationFont font in project.Fonts.Where(font => font.Languages.Count == 0 || TextsOf(font).Any()))
            {
                AddSource(font, issues);
                if (font.Keys == null && !inGame.Contains(font.AssetPath))
                    issues.Warn("font chưa nằm trong Fallback Stack của game, nhập xong phải kéo vào: " + font.AssetPath);
            }

            var fallback = ScriptableObject.CreateInstance<UniTextFontStack>();
            foreach (var (font, source, _) in _sources.Where(source => source.Font.Keys == null))
                fallback.Families.Add(new FontFamily(Path.GetFileNameWithoutExtension(font.AssetPath), source));

            Stack = Object.Instantiate(gameStack);
            Stack.FallbackStack = fallback;
        }

        /// <summary>Blocks each text holding a character that neither the main fonts nor a font of its language has.</summary>
        public void CheckGlyphs(LocalizationIssues issues)
        {
            if (Stack == null)
                return;

            foreach (string language in _sheet.Languages)
            {
                foreach (LocalizationRow row in _sheet.Rows)
                {
                    if (!row.TryGetText(language, out string text))
                        continue;

                    string missing = string.Concat(CodepointsOf(LocalizationSheetChecks.WithoutTags(text)).Distinct()
                        .Where(codepoint => !IsInvisible(codepoint) && !Has(_mainFonts, codepoint)
                            && !Has(_sources.Where(source => source.Font.Languages.Contains(language) && source.Font.Draws(row.Key)).Select(source => source.Source), codepoint))
                        .Select(char.ConvertFromUtf32));
                    if (missing.Length > 0)
                        issues.Block("font của game không có: " + missing, row.Line, row.Key, language);
                }
            }
        }

        /// <summary>New data by font asset path, missing assets included; assets that already hold exactly that are left out.</summary>
        public Dictionary<string, byte[]> Cut()
        {
            var cuts = new Dictionary<string, byte[]>();
            foreach (var (font, source, data) in _sources)
            {
                // Sorted, so moving rows never changes the cut font.
                int[] codepoints = CodepointsOf(font.Characters)
                    .Concat(CharactersOfTexts(font).Where(codepoint => !Has(_mainFonts, codepoint)))
                    .Where(codepoint => source.GetGlyphIndexForUnicode((uint)codepoint) != 0)
                    .Distinct().OrderBy(codepoint => codepoint).ToArray();
                if (codepoints.Length == 0)
                    continue;

                byte[] cut = UniTextFontEditorUtility.Subset(data, codepoints);
                var asset = AssetDatabase.LoadAssetAtPath<UniTextFont>(font.AssetPath);
                if (asset == null || !asset.CopyFontData().AsSpan().SequenceEqual(cut))
                    cuts.Add(font.AssetPath, cut);
            }

            return cuts;
        }

        /// <summary>Puts the data into the font asset, creating it when missing. An existing asset keeps its GUID.</summary>
        public static void Save(string assetPath, byte[] data)
        {
            var font = AssetDatabase.LoadAssetAtPath<UniTextFont>(assetPath);
            if (font == null)
            {
                Create(assetPath, data);
                return;
            }

            UniTextFontEditorUtility.ReplaceFontData(font, data);

            // Undo would take the old font back while the text files stay new.
            foreach (Object part in AssetDatabase.LoadAllAssetsAtPath(assetPath))
                Undo.ClearUndo(part);
        }

        /// <summary>Compressed bytes of a font cut to these characters: the price of a character set before a project declares it.</summary>
        public static long CompressedBytes(string sourcePath, string characters)
        {
            int[] codepoints = CodepointsOf(characters).Distinct().OrderBy(codepoint => codepoint).ToArray();
            byte[] cut = UniTextFontEditorUtility.Subset(File.ReadAllBytes(sourcePath), codepoints);
            using var compressed = new MemoryStream();
            using (var deflate = new DeflateStream(compressed, System.IO.Compression.CompressionLevel.Optimal, true))
                deflate.Write(cut, 0, cut.Length);
            return compressed.Length;
        }

        public void Dispose()
        {
            if (Stack != null)
            {
                Object.DestroyImmediate(Stack.FallbackStack);
                Object.DestroyImmediate(Stack);
            }

            foreach (var (_, source, _) in _sources)
            {
                Object.DestroyImmediate(DataOf(source));
                Object.DestroyImmediate(source);
            }
        }

        private static void Create(string assetPath, byte[] data)
        {
            UniTextFont font = UniTextFont.CreateFontAsset(data);
            AssetDatabase.CreateAsset(font, assetPath);

            Object fontData = DataOf(font);
            fontData.name = font.name;
            fontData.hideFlags = HideFlags.HideInHierarchy;
            AssetDatabase.AddObjectToAsset(fontData, font);
            AssetDatabase.SaveAssetIfDirty(font);
        }

        // The font data lives in an object of its own, which neither saving nor destroying the font takes along.
        private static Object DataOf(UniTextFont font) => new SerializedObject(font).FindProperty("payload").objectReferenceValue;

        private void AddSource(LocalizationFont font, LocalizationIssues issues)
        {
            try
            {
                byte[] data = File.ReadAllBytes(font.SourcePath);
                UniTextFont source = UniTextFont.CreateFontAsset(data);
                _sources.Add((font, source, data));

                // Cut leaves these out, and no text of the sheet would show the gap.
                string lacking = MissingFrom(new[] { source }, font.Characters);
                if (lacking.Length > 0)
                    issues.Warn("file font đầy đủ không có ký tự đã khai: " + lacking + " (" + font.SourcePath + ")");
            }
            catch (Exception exception) when (exception is IOException or UnauthorizedAccessException)
            {
                issues.Block("không mở được file font đầy đủ: " + exception.Message);
            }
        }

        // With capitals: code may show a text in upper case.
        private IEnumerable<int> CharactersOfTexts(LocalizationFont font) =>
            TextsOf(font).SelectMany(text => CodepointsOf(text + text.ToUpperInvariant()));

        private IEnumerable<string> TextsOf(LocalizationFont font)
        {
            foreach (LocalizationRow row in _sheet.Rows.Where(row => font.Draws(row.Key)))
            {
                foreach (string language in font.Languages)
                {
                    if (row.TryGetText(language, out string text))
                        yield return text;
                }
            }
        }

        /// <summary>Characters of the text none of the fonts has, each once.</summary>
        internal static string MissingFrom(IReadOnlyCollection<UniTextFont> fonts, string text) => string.Concat(CodepointsOf(text).Distinct()
            .Where(codepoint => !IsInvisible(codepoint) && !Has(fonts, codepoint)).Select(char.ConvertFromUtf32));

        private static bool Has(IEnumerable<UniTextFont> fonts, int codepoint) =>
            fonts.Any(font => font.GetGlyphIndexForUnicode((uint)codepoint) != 0);

        // Nothing to draw, or a space UniText makes from the ordinary one.
        private static bool IsInvisible(int codepoint)
        {
            string symbol = char.ConvertFromUtf32(codepoint);
            return char.IsWhiteSpace(symbol, 0) || CharUnicodeInfo.GetUnicodeCategory(symbol, 0) is UnicodeCategory.Control or UnicodeCategory.Format;
        }

        private static IEnumerable<int> CodepointsOf(string text)
        {
            for (int i = 0; i < text.Length; i += char.IsSurrogatePair(text, i) ? 2 : 1)
                yield return char.ConvertToUtf32(text, i);
        }
    }
}
