using System;
using System.Collections.Generic;
using System.Linq;
using Horcrux.Editor.BuildSize;
using Horcrux.Editor.Utilities;
using LightSide;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.Localization
{
    /// <summary>
    /// Phép soát dự án nào có bảng chữ cũng cần, chạy trên file chữ và font đã nhập: mỗi hàm trả các dòng hỏng, rỗng là đạt. Dự án
    /// gọi từ test của mình.
    /// </summary>
    public static class LocalizationAudit
    {
        /// <summary>Bộ chữ khai ở <see cref="LocalizationFont.Characters"/> có đủ trong font: câu mới thường không làm đổi file font.</summary>
        public static List<string> FindUndrawableCharacterSets(ALocalizationImportProject project)
        {
            var problems = new List<string>();
            foreach (LocalizationFont font in project.Fonts)
            {
                var asset = AssetDatabase.LoadAssetAtPath<UniTextFont>(font.AssetPath);
                if (asset == null)
                    problems.Add("không có file font: " + font.AssetPath);
                else
                    AddMissing(problems, font.AssetPath, LocalizationFonts.MissingFrom(new[] { asset }, font.Characters));
            }
            return problems;
        }

        /// <summary>Giá trong store của nhiều nước vẽ được bằng bộ font của game.</summary>
        public static List<string> FindUndrawablePrices(ALocalizationImportProject project)
        {
            var problems = new List<string>();
            string shown = StorePrices.CurrencySigns + string.Concat(StorePrices.Samples);
            AddMissing(problems, project.FontStackPath, LocalizationFonts.MissingFrom(FontsOf(LoadStack(project)), shown));
            return problems;
        }

        /// <summary>Mọi câu của mọi ngôn ngữ vẽ được bằng bộ font của game, cả khi code viết hoa câu đó.</summary>
        public static List<string> FindUndrawableTexts(ALocalizationImportProject project)
        {
            var problems = new List<string>();
            UniTextFont[] fonts = FontsOf(LoadStack(project));
            foreach (var (language, texts) in TextsByLanguage(project))
                foreach (var (key, text) in texts)
                {
                    string shown = LocalizationSheetChecks.WithoutTags(text);
                    AddMissing(problems, $"{language} · {key}", LocalizationFonts.MissingFrom(fonts, shown + shown.ToUpperInvariant()));
                }
            return problems;
        }

        /// <summary>Font nằm trong bundle mà Player cũng trỏ tới thì bản build mang hai bản của nó.</summary>
        public static List<string> FindFontsInPlayer(ALocalizationImportProject project) =>
            AssetBuildSize.PulledIntoPlayer(project.Fonts.Where(font => font.Keys == null).Select(font => font.AssetPath))
                .Select(font => $"{font.Key} ← {string.Join(", ", font.Value)}").ToList();

        /// <summary>
        /// Nhãn có key trong scene của Build Settings vẽ được câu của nó ở mọi ngôn ngữ. Scene này thường dùng bộ font riêng chỉ có chữ
        /// của <see cref="LocalizationFont.Keys"/>: thêm nhãn mà quên khai key thì hiện ô trống.
        /// </summary>
        public static List<string> FindUndrawablePlayerLabels(ALocalizationImportProject project, Type keyAttribute)
        {
            var problems = new List<string>();
            var fields = new LocKeyFields(keyAttribute);
            Dictionary<string, Dictionary<string, string>> textsByLanguage = TextsByLanguage(project);
            int found = 0;
            foreach (EditorBuildSettingsScene player in EditorBuildSettings.scenes.Where(scene => scene.enabled))
                SceneEdit.Read(player.path, scene =>
                {
                    foreach (MonoBehaviour component in scene.GetRootGameObjects().SelectMany(root => root.GetComponentsInChildren<MonoBehaviour>(true)))
                    {
                        if (component == null || !fields.TryGetLabel(component, out string key, out UniTextBase label))
                            continue;

                        found++;
                        UniTextFont[] fonts = FontsOf(label.FontStack);
                        foreach (var (language, texts) in textsByLanguage)
                            if (texts.TryGetValue(key, out string text))
                                AddMissing(problems, $"{player.path} › {label.name} · {key} · {language}",
                                    LocalizationFonts.MissingFrom(fonts, LocalizationSheetChecks.WithoutTags(text)));
                    }
                    return true;
                });

            if (found == 0)
                problems.Add("không thấy nhãn nào có key trong scene của Build Settings: chưa soát được gì");
            return problems;
        }

        /// <summary>Câu như người chơi thấy, theo ngôn ngữ rồi theo key, đọc từ file chữ đã nhập.</summary>
        internal static Dictionary<string, Dictionary<string, string>> TextsByLanguage(ALocalizationImportProject project)
        {
            var byLanguage = new Dictionary<string, Dictionary<string, string>>();
            foreach (string language in project.LanguageCodes)
            {
                var texts = new Dictionary<string, string>();
                foreach (var (key, written) in LocalizationTextFile.ReadTexts(LocalizationImport.TextPath(project, language)))
                    texts[key] = project.TryRead(written, out string text, out string problem)
                        ? text
                        : throw new FormatException($"{language} · {key}: {problem}");
                byLanguage.Add(language, texts);
            }
            return byLanguage;
        }

        private static void AddMissing(List<string> problems, string place, string missing)
        {
            if (missing.Length > 0)
                problems.Add(place + ": " + missing);
        }

        private static UniTextFontStack LoadStack(ALocalizationImportProject project)
        {
            var stack = AssetDatabase.LoadAssetAtPath<UniTextFontStack>(project.FontStackPath);
            return stack != null ? stack : throw new ArgumentException("không thấy bộ font của game: " + project.FontStackPath);
        }

        private static UniTextFont[] FontsOf(UniTextFontStack stack)
        {
            var fonts = new List<UniTextFont>();
            for (; stack != null; stack = stack.FallbackStack)
                fonts.AddRange(stack.Families.Select(family => family.primary));
            return fonts.ToArray();
        }
    }
}
