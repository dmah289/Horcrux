using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using Horcrux.Runtime.Utilities.Common;

namespace Horcrux.Editor.Localization
{
    /// <summary>One key of the sheet with its texts, both as the file will hold them and as the game will read them.</summary>
    public sealed class LocalizationRow
    {
        private readonly Dictionary<string, string> _written = new();
        private readonly Dictionary<string, string> _texts = new();

        public int Line { get; }
        public string Key { get; }
        public string Context { get; }

        public LocalizationRow(int line, string key, string context)
        {
            Line = line;
            Key = key;
            Context = context;
        }

        /// <summary>Text as the language file holds it; empty when the cell is empty.</summary>
        public string Written(string language) => _written.TryGetValue(language, out string written) ? written : "";

        /// <summary>Text as the game reads it; false when the cell is empty or the game rejects it.</summary>
        public bool TryGetText(string language, out string text) => _texts.TryGetValue(language, out text);

        internal void SetWritten(string language, string written) => _written[language] = written;

        internal void SetText(string language, string text) => _texts[language] = text;
    }

    /// <summary>The translation sheet, a CSV: key, fallback text, context, then one column per language.</summary>
    public sealed class LocalizationSheet
    {
        public const string KeyColumn = "key";
        public const string ContextColumn = "context";

        // The first letter is fixed because the generated constant starts with it.
        private static readonly Regex KeyPattern = new(@"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$", RegexOptions.CultureInvariant);
        private static readonly Regex LanguagePattern = new(@"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$", RegexOptions.CultureInvariant);

        private static readonly char[] QuotedCharacters = { ',', '"', '\n', '\r' };

        /// <summary>Column names in sheet order, for rows added to the sheet.</summary>
        public IReadOnlyList<string> Header { get; private set; }

        /// <summary>Language columns in sheet order, fallback included.</summary>
        public IReadOnlyList<string> Languages { get; private set; }

        public IReadOnlyList<LocalizationRow> Rows { get; private set; }

        private LocalizationSheet()
        {
        }

        /// <summary>Null when the file has no usable header or broken quotes; rows without a usable key are left out.</summary>
        public static LocalizationSheet Read(string csv, ALocalizationImportProject project, LocalizationIssues issues)
        {
            var problems = new List<string>();
            List<DelimitedLine> lines = DelimitedText.ReadCsv(csv, problems);
            foreach (string problem in problems)
                issues.Block("CSV hỏng dấu ngoặc kép (" + problem + ")");
            if (problems.Count > 0)
                return null;

            if (lines.Count == 0)
            {
                issues.Block("file không có dòng nào");
                return null;
            }

            string[] header = lines[0].Cells.Select(name => name.Trim()).ToArray();
            string[] languageOfColumn = ReadHeader(header, lines, project, issues);
            if (languageOfColumn == null)
                return null;

            return new LocalizationSheet
            {
                Header = header,
                Languages = languageOfColumn.Where(language => language != null).ToArray(),
                Rows = ReadRows(lines, header, languageOfColumn, project, issues),
            };
        }

        /// <summary>One CSV line that <see cref="Read"/> takes apart into the same cells.</summary>
        public static string FormatRow(IEnumerable<string> cells) => string.Join(",", cells.Select(cell =>
            cell.IndexOfAny(QuotedCharacters) < 0 ? cell : "\"" + cell.Replace("\"", "\"\"") + "\""));

        /// <summary>The language of each column, null for a column without texts. Null when the sheet cannot be read by column.</summary>
        private static string[] ReadHeader(string[] header, List<DelimitedLine> lines, ALocalizationImportProject project, LocalizationIssues issues)
        {
            int line = lines[0].Number;
            bool isReadable = true;

            foreach (string required in new[] { KeyColumn, project.FallbackCode })
            {
                if (header.Any(name => IsSame(name, required)))
                    continue;

                isReadable = false;
                string hint = header.Length == 1 ? $" (cả dòng tiêu đề là một ô \"{header[0]}\": file phải phân cách bằng dấu phẩy)" : "";
                issues.Block($"thiếu cột \"{required}\"{hint}", line);
            }

            foreach (var same in header.Where(name => name.Length > 0).GroupBy(name => name, StringComparer.OrdinalIgnoreCase).Where(group => group.Count() > 1))
            {
                isReadable = false;
                issues.Block($"cột \"{same.Key}\" có {same.Count()} lần", line);
            }

            if (!isReadable)
                return null;

            var languages = new string[header.Length];
            for (int i = 0; i < header.Length; i++)
            {
                string name = header[i];
                if (IsSame(name, KeyColumn) || IsSame(name, ContextColumn))
                    continue;

                languages[i] = project.LanguageCodes.FirstOrDefault(code => IsSame(code, name)) ?? (LanguagePattern.IsMatch(name) ? name : null);
                if (languages[i] == null && lines.Skip(1).Any(row => !string.IsNullOrWhiteSpace(CellAt(row, i))))
                    issues.Warn($"cột thứ {i + 1} \"{name}\" không phải key, context hay mã ngôn ngữ: bỏ qua", line);
            }

            return languages;
        }

        private static List<LocalizationRow> ReadRows(List<DelimitedLine> lines, string[] header, string[] languageOfColumn,
            ALocalizationImportProject project, LocalizationIssues issues)
        {
            int keyColumn = Array.FindIndex(header, name => IsSame(name, KeyColumn));
            int contextColumn = Array.FindIndex(header, name => IsSame(name, ContextColumn));
            var rows = new List<LocalizationRow>();
            var lineOfKey = new Dictionary<string, int>();

            foreach (DelimitedLine source in lines.Skip(1))
            {
                if (source.Cells.All(string.IsNullOrWhiteSpace))
                    continue;

                int line = source.Number;
                string key = CellAt(source, keyColumn);
                if (string.IsNullOrWhiteSpace(key))
                {
                    issues.Block("có chữ mà ô key trống", line);
                    continue;
                }

                if (!KeyPattern.IsMatch(key))
                {
                    issues.Block("key phải có dạng màn.phần.tên, chỉ gồm chữ thường không dấu, số, \"_\" và không có khoảng trắng", line, key);
                    continue;
                }

                if (!lineOfKey.TryAdd(key, line))
                {
                    issues.Block($"key đã có ở dòng {lineOfKey[key]}", line, key);
                    continue;
                }

                if (source.Cells.Skip(header.Length).Any(cell => !string.IsNullOrWhiteSpace(cell)))
                    issues.Block("có chữ nằm ngoài các cột của dòng tiêu đề", line, key);

                var row = new LocalizationRow(line, key, contextColumn < 0 ? "" : CellAt(source, contextColumn).Trim());
                for (int i = 0; i < languageOfColumn.Length; i++)
                {
                    if (languageOfColumn[i] != null)
                        ReadText(row, languageOfColumn[i], CellAt(source, i), project, issues);
                }

                if (row.Written(project.FallbackCode).Length == 0)
                    issues.Block("câu gốc trống", line, key, project.FallbackCode);
                rows.Add(row);
            }

            return rows;
        }

        private static void ReadText(LocalizationRow row, string language, string cell, ALocalizationImportProject project, LocalizationIssues issues)
        {
            if (string.IsNullOrWhiteSpace(cell))
                return;

            string written = LocalizationTextFile.Escape(cell);
            row.SetWritten(language, written);

            if (written.Any(char.IsControl))
                issues.Block("có ký tự tab hoặc ký tự điều khiển: file chữ không giữ được", row.Line, row.Key, language);
            else if (project.TryRead(written, out string text, out string problem))
                row.SetText(language, text);
            else
                issues.Block("game không đọc được câu này: " + problem, row.Line, row.Key, language);
        }

        private static string CellAt(DelimitedLine line, int column) => column < line.Cells.Count ? line.Cells[column] : "";

        private static bool IsSame(string a, string b) => string.Equals(a, b, StringComparison.OrdinalIgnoreCase);
    }
}
