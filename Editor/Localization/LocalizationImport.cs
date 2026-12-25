using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;

namespace Horcrux.Editor.Localization
{
    /// <summary>What one check found and what an import would change. Nothing changes when anything blocks.</summary>
    public sealed class LocalizationImportPlan
    {
        /// <summary>Null when the file could not be read as a sheet.</summary>
        public LocalizationSheet Sheet { get; }

        public LocalizationIssues Issues { get; }

        /// <summary>
        /// Cells that change against the texts the game has now, and against the original sheet when another one is checked.
        /// </summary>
        public IReadOnlyList<LocalizationTextChange> Changes { get; }

        /// <summary>New content by path; files that would not change are left out.</summary>
        public IReadOnlyDictionary<string, string> Files { get; }

        /// <summary>New data by font asset path; same rules as <see cref="Files"/>.</summary>
        public IReadOnlyDictionary<string, byte[]> Fonts { get; }

        public IEnumerable<string> ChangedPaths => Files.Keys.Concat(Fonts.Keys);

        public LocalizationImportPlan(LocalizationSheet sheet, LocalizationIssues issues, IReadOnlyDictionary<string, string> files = null,
            IReadOnlyDictionary<string, byte[]> fonts = null, IReadOnlyList<LocalizationTextChange> changes = null)
        {
            Sheet = sheet;
            Issues = issues;
            Files = files ?? new Dictionary<string, string>();
            Fonts = fonts ?? new Dictionary<string, byte[]>();
            Changes = changes ?? Array.Empty<LocalizationTextChange>();
        }
    }

    /// <summary>
    /// Turns the translation sheet into language files, key constants and fonts. Everything is checked before the first write: one
    /// blocking finding means no file changes. Importing another CSV also makes it the project's original.
    /// </summary>
    public static class LocalizationImport
    {
        private const string StaleFileName = "stale.tsv";
        private const int PreviewedKeys = 5;

        private static readonly UTF8Encoding StrictUtf8 = new(false, true);
        private static readonly UTF8Encoding Utf8WithoutMark = new(false);

        public static LocalizationImportPlan CheckFile(string csvPath, ALocalizationImportProject project)
        {
            string csv;
            try
            {
                // Shared access: the sheet may still be open in a spreadsheet app.
                using var stream = new FileStream(csvPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
                using var reader = new StreamReader(stream, StrictUtf8, false);
                csv = reader.ReadToEnd();
            }
            catch (Exception exception) when (exception is IOException or UnauthorizedAccessException or DecoderFallbackException)
            {
                var issues = new LocalizationIssues();
                issues.Block(exception is DecoderFallbackException
                    ? "file không phải UTF-8: lưu lại bằng UTF-8, hay tải lại từ Google Sheet bằng File › Download › CSV"
                    : "không mở được file: " + exception.Message);
                return new LocalizationImportPlan(null, issues);
            }

            return Check(csv, project);
        }

        public static LocalizationImportPlan Check(string csv, ALocalizationImportProject project)
        {
            var issues = new LocalizationIssues();
            LocalizationSheet sheet = LocalizationSheet.Read(csv, project, issues);
            if (sheet == null)
                return new LocalizationImportPlan(null, issues);

            if (sheet.Rows.Count == 0)
                issues.Block("không có dòng nào dùng được dưới dòng tiêu đề");

            LocalizationSheetChecks.CheckTexts(sheet, project.FallbackCode, issues);
            LocalizationConstants.Check(sheet, project, issues);

            using var fonts = new LocalizationFonts(sheet, project, issues);
            fonts.CheckGlyphs(issues);
            project.Check(sheet, fonts.Stack, issues);

            Dictionary<string, Dictionary<string, string>> current = ReadCurrent(sheet, project);
            CheckExpected(sheet, project, issues);
            CheckLanguages(sheet, project, current, issues);
            Dictionary<(string, string), string> stale = FindStale(sheet, project, current, issues);

            if (issues.HasBlocking)
                return new LocalizationImportPlan(sheet, issues);

            var changes = new LocalizationTextChanges(sheet);
            foreach (string language in sheet.Languages)
                changes.Compare(language, current[language]);

            Dictionary<string, string> files = FormatFiles(sheet, project, stale);
            if (IsAnotherSheet(csv, project, out string content, out LocalizationSheet original))
            {
                files.Add(project.SheetPath, content);
                // An edit of the original that was never imported is in no language file: only this comparison shows it going away.
                if (original != null)
                    changes.Compare(original);
            }

            return new LocalizationImportPlan(sheet, issues, files, fonts.Cut(), changes.All);
        }

        /// <summary>Writes the plan's files. Throws on a plan with blocking findings.</summary>
        public static void Write(LocalizationImportPlan plan)
        {
            if (plan.Issues.HasBlocking)
                throw new InvalidOperationException("A plan with blocking findings must not be written.");

            // Folders first: a missing one must not stop the import halfway through its files.
            foreach (string path in plan.Files.Keys)
                Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);

            // Fonts before texts: if one fails, the game still has every character its texts use.
            foreach (var (path, data) in plan.Fonts)
                LocalizationFonts.Save(path, data);

            foreach (var (path, content) in plan.Files)
                WriteText(path, content);

            foreach (string path in plan.Files.Keys)
                Refresh(path);
        }

        /// <summary>
        /// Records that a translation is still right for the fallback text in the sheet, which ends the warning about it.
        /// </summary>
        public static void ConfirmTranslation(LocalizationSheet sheet, ALocalizationImportProject project, string language, string key)
        {
            string fallback = sheet.Rows.First(row => row.Key == key).Written(project.FallbackCode);
            Dictionary<(string, string), string> sources = LocalizationTextFile.ReadStale(StalePath(project));

            // Before the import the new fallback text has to be remembered as the source; after it, having no line says the same.
            LocalizationTextFile.ReadTexts(TextPath(project, project.FallbackCode)).TryGetValue(key, out string imported);
            if (imported == fallback)
                sources.Remove((language, key));
            else
                sources[(language, key)] = fallback;

            WriteText(StalePath(project), LocalizationTextFile.FormatStale(sources));
            Refresh(StalePath(project));
        }

        /// <summary>
        /// Confirms every translation of these keys that the plan found outdated, in all languages. Returns how many there were.
        /// </summary>
        public static int ConfirmTranslations(LocalizationImportPlan plan, ALocalizationImportProject project, params string[] keys)
        {
            List<LocalizationIssue> outdated = plan.Issues.All.Where(issue => issue.isOutdatedTranslation && keys.Contains(issue.key)).ToList();
            foreach (LocalizationIssue issue in outdated)
                ConfirmTranslation(plan.Sheet, project, issue.language, issue.key);
            return outdated.Count;
        }

        /// <summary>
        /// Adds under the last row of the original sheet the keys the project expects, then the keys only the language files
        /// have. Creates the sheet when there is none. False when the sheet cannot be read by column.
        /// </summary>
        public static bool TryAddMissingRows(ALocalizationImportProject project, out int amount)
        {
            amount = 0;
            string csv = File.Exists(project.SheetPath) ? File.ReadAllText(project.SheetPath) : "";
            LocalizationSheet sheet = csv.Length == 0 ? null : LocalizationSheet.Read(csv, project, new LocalizationIssues());
            if (sheet == null && csv.Length > 0)
                return false;

            string rows = FormatMissingRows(sheet, project, out amount);
            if (amount == 0)
                return true;

            // Appended, so a checkout with other line ends keeps every byte it has.
            Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(project.SheetPath))!);
            File.AppendAllText(project.SheetPath, (csv.Length == 0 || csv.EndsWith('\n') ? "" : "\n") + rows, Utf8WithoutMark);
            return true;
        }

        private static string FormatMissingRows(LocalizationSheet sheet, ALocalizationImportProject project, out int amount)
        {
            IReadOnlyList<string> header = sheet?.Header ?? new[] { LocalizationSheet.KeyColumn, project.FallbackCode, LocalizationSheet.ContextColumn }
                .Concat(project.LanguageCodes.Where(code => code != project.FallbackCode)).ToArray();
            var present = new HashSet<string>(sheet?.Rows.Select(row => row.Key) ?? Enumerable.Empty<string>());
            var current = header.Distinct().ToDictionary(column => column, column => LocalizationTextFile.ReadTexts(TextPath(project, column)));
            Dictionary<string, string> currentFallback = LocalizationTextFile.ReadTexts(TextPath(project, project.FallbackCode));

            var missing = project.ExpectedTexts.Where(expected => present.Add(expected.Key)).ToList();
            missing.AddRange(currentFallback.Where(pair => present.Add(pair.Key)).Select(pair => new LocalizationExpectedText(pair.Key, pair.Value, "")));
            amount = missing.Count;

            var table = new StringBuilder();
            if (sheet == null)
                table.Append(LocalizationSheet.FormatRow(header)).Append('\n');
            foreach (LocalizationExpectedText text in missing)
            {
                table.Append(LocalizationSheet.FormatRow(header.Select(column =>
                    Is(column, LocalizationSheet.KeyColumn) ? text.Key :
                    Is(column, project.FallbackCode) ? LocalizationTextFile.Escape(text.Fallback) :
                    Is(column, LocalizationSheet.ContextColumn) ? text.Context :
                    current[column].TryGetValue(text.Key, out string written) ? written : ""))).Append('\n');
            }

            return table.ToString();
        }

        internal static string TextPath(ALocalizationImportProject project, string language) => project.TextFolder + "/" + language + ".txt";

        private static string StalePath(ALocalizationImportProject project) => project.TextFolder + "/" + StaleFileName;

        private static void WriteText(string path, string content)
        {
            // No outdated translation left: an empty list would only sit in the repository.
            if (content.Length > 0 || Path.GetFileName(path) != StaleFileName)
                File.WriteAllText(path, content, Utf8WithoutMark);
            else if (!IsAsset(path) || !AssetDatabase.DeleteAsset(path))
                File.Delete(path);
        }

        private static void Refresh(string path)
        {
            if (IsAsset(path) && File.Exists(path))
                AssetDatabase.ImportAsset(path);
        }

        private static bool IsAsset(string path) => path.StartsWith("Assets/", StringComparison.Ordinal);

        /// <summary>False when the checked CSV is the original itself. The original is null when there is none to read.</summary>
        private static bool IsAnotherSheet(string csv, ALocalizationImportProject project, out string content, out LocalizationSheet original)
        {
            content = csv.TrimStart('\uFEFF').Replace("\r\n", "\n");
            string before = LocalizationTextFile.ReadContent(project.SheetPath);
            bool isAnother = content != before;
            original = isAnother && before != null ? LocalizationSheet.Read(before, project, new LocalizationIssues()) : null;
            return isAnother;
        }

        private static bool Is(string column, string name) => string.Equals(column, name, StringComparison.OrdinalIgnoreCase);

        private static Dictionary<string, Dictionary<string, string>> ReadCurrent(LocalizationSheet sheet, ALocalizationImportProject project) =>
            sheet.Languages.Union(project.LanguageCodes)
                .ToDictionary(language => language, language => LocalizationTextFile.ReadTexts(TextPath(project, language)));

        private static void CheckExpected(LocalizationSheet sheet, ALocalizationImportProject project, LocalizationIssues issues)
        {
            Dictionary<string, LocalizationRow> rows = sheet.Rows.ToDictionary(row => row.Key);
            var missing = new List<string>();
            foreach (LocalizationExpectedText expected in project.ExpectedTexts)
            {
                if (!rows.TryGetValue(expected.Key, out LocalizationRow row))
                    missing.Add(expected.Key);
                else if (row.TryGetText(project.FallbackCode, out string text) && text != expected.Fallback)
                    issues.Warn($"bảng ghi \"{text}\", game đang dùng \"{expected.Fallback}\"", row.Line, row.Key, project.FallbackCode);
            }

            if (missing.Count > 0)
                issues.Warn($"bảng thiếu {missing.Count} dòng game cần, bấm \"Thêm dòng còn thiếu\": {Preview(missing)}");
        }

        private static void CheckLanguages(LocalizationSheet sheet, ALocalizationImportProject project,
            Dictionary<string, Dictionary<string, string>> current, LocalizationIssues issues)
        {
            var keys = new HashSet<string>(sheet.Rows.Select(row => row.Key));
            List<string> dropped = current[project.FallbackCode].Keys.Where(key => !keys.Contains(key)).ToList();
            if (dropped.Count > 0)
                issues.Warn($"{dropped.Count} key đang có trong game mà bảng không có, nhập là mất: {Preview(dropped)}");

            foreach (string language in project.LanguageCodes.Except(sheet.Languages))
                issues.Warn("bảng không có cột này: file chữ giữ nguyên", language: language);

            foreach (string language in sheet.Languages.Where(language => language != project.FallbackCode))
            {
                List<string> missing = sheet.Rows.Where(row => row.Written(language).Length == 0).Select(row => row.Key).ToList();
                bool isKnown = project.LanguageCodes.Contains(language);
                if (missing.Count > 0)
                    issues.Warn(missing.Count < sheet.Rows.Count
                        ? $"chưa dịch {missing.Count}/{sheet.Rows.Count} câu: {Preview(missing)}"
                        : "chưa dịch câu nào" + (isKnown ? "" : ", không ghi file"), language: language);

                if (!isKnown && missing.Count < sheet.Rows.Count)
                    issues.Warn("ngôn ngữ chưa khai trong game: file vẫn được ghi nhưng game chưa đọc", language: language);

                List<string> lost = missing.Where(current[language].ContainsKey).ToList();
                if (lost.Count > 0)
                    issues.Warn($"{lost.Count} câu đã dịch trong game mà ô trong bảng trống, nhập là mất: {Preview(lost)}", language: language);
            }
        }

        /// <summary>
        /// Translations unchanged since the fallback text they were made from changed. The source text is kept until the
        /// translation changes, otherwise the next import would take the new fallback text as the source and fall silent.
        /// A fallback text that only breaks its lines elsewhere still says the same.
        /// </summary>
        private static Dictionary<(string, string), string> FindStale(LocalizationSheet sheet, ALocalizationImportProject project,
            Dictionary<string, Dictionary<string, string>> current, LocalizationIssues issues)
        {
            Dictionary<(string, string), string> known = LocalizationTextFile.ReadStale(StalePath(project));
            var stale = new Dictionary<(string, string), string>();

            foreach (string language in current.Keys.Where(language => language != project.FallbackCode))
            {
                bool isInSheet = sheet.Languages.Contains(language);
                foreach (LocalizationRow row in sheet.Rows)
                {
                    if (!current[language].TryGetValue(row.Key, out string before) || (isInSheet && row.Written(language) != before))
                        continue;

                    string fallback = row.Written(project.FallbackCode);
                    if (!known.TryGetValue((language, row.Key), out string source) && !current[project.FallbackCode].TryGetValue(row.Key, out source))
                        continue;
                    if (WithoutBreaks(source) == WithoutBreaks(fallback))
                        continue;

                    stale[(language, row.Key)] = source;
                    issues.WarnOutdated($"câu gốc đã đổi từ \"{source}\" sang \"{fallback}\" mà bản dịch \"{before}\" chưa đổi", row.Line, row.Key, language);
                }
            }

            return stale;
        }

        // Written form: a line break is the two characters \n. A hyphen right before it only splits the word.
        private static string WithoutBreaks(string written) => string.Join(" ",
            written.Replace(@"-\n", "").Replace(@"\n", " ").Split((char[])null, StringSplitOptions.RemoveEmptyEntries));

        private static Dictionary<string, string> FormatFiles(LocalizationSheet sheet, ALocalizationImportProject project,
            Dictionary<(string, string), string> stale)
        {
            var files = new Dictionary<string, string>();
            foreach (string language in sheet.Languages)
            {
                List<KeyValuePair<string, string>> texts = sheet.Rows
                    .Select(row => new KeyValuePair<string, string>(row.Key, row.Written(language)))
                    .Where(pair => pair.Value.Length > 0)
                    .ToList();
                if (texts.Count > 0 || project.LanguageCodes.Contains(language))
                    AddIfChanged(files, TextPath(project, language), LocalizationTextFile.FormatTexts(texts));
            }

            AddIfChanged(files, project.ConstantsPath, LocalizationConstants.Format(sheet, project));
            if (stale.Count > 0 || File.Exists(StalePath(project)))
                AddIfChanged(files, StalePath(project), LocalizationTextFile.FormatStale(stale));
            return files;
        }

        private static void AddIfChanged(Dictionary<string, string> files, string path, string content)
        {
            if (LocalizationTextFile.ReadContent(path) != content)
                files.Add(path, content);
        }

        private static string Preview(List<string> keys) =>
            string.Join(", ", keys.Take(PreviewedKeys)) + (keys.Count > PreviewedKeys ? "…" : "");
    }
}
