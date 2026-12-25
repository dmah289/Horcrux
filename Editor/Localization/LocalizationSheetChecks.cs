using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;

namespace Horcrux.Editor.Localization
{
    /// <summary>Checks on the texts of a sheet that hold for any game. Pure: findings only go into the caller's list.</summary>
    public static class LocalizationSheetChecks
    {
        private const int MaxArguments = 16;

        // Forbids a line break where it stands. Text without spaces, such as Japanese, has no other way to keep a word whole.
        private const char WordJoiner = '\u2060';

        private static readonly Regex ArgumentPattern = new(@"\{\d+[^{}]*\}", RegexOptions.CultureInvariant);
        private static readonly Regex TagPattern = new(@"</?[a-zA-Z][^<>]*>", RegexOptions.CultureInvariant);
        private static readonly object[] SampleArguments = Enumerable.Repeat((object)"x", MaxArguments).ToArray();

        /// <summary>Text with its markup tags removed: what the player reads.</summary>
        public static string WithoutTags(string text) => TagPattern.Replace(text, "");

        /// <summary>Arguments and tags match the fallback text, braces are balanced, nothing invisible slipped in.</summary>
        public static void CheckTexts(LocalizationSheet sheet, string fallbackCode, LocalizationIssues issues)
        {
            foreach (LocalizationRow row in sheet.Rows)
            {
                bool hasFallback = row.TryGetText(fallbackCode, out string fallback);
                foreach (string language in sheet.Languages)
                {
                    if (!row.TryGetText(language, out string text))
                        continue;

                    CheckBraces(row, language, text, issues);
                    CheckInvisible(row, language, text, issues);
                    if (!hasFallback || language == fallbackCode)
                        continue;

                    CheckArguments(row, language, fallback, text, issues);
                    List<string> expectedTags = Matches(TagPattern, fallback), tags = Matches(TagPattern, text);
                    if (!expectedTags.SequenceEqual(tags))
                        issues.Block($"thẻ {Show(tags)} khác câu gốc {Show(expectedTags)}", row.Line, row.Key, language);
                }
            }
        }

        /// <summary>
        /// Among the keys picked by owns, blocks two equal texts in one language and warns about two that differ only in
        /// accents, spaces or punctuation. Letter case, a word joiner, or a long word split by a hyphen and a line break never tells
        /// texts apart.
        /// </summary>
        public static void CheckDistinct(LocalizationSheet sheet, Func<string, bool> owns, LocalizationIssues issues)
        {
            foreach (string language in sheet.Languages)
            {
                var exact = new Dictionary<string, LocalizationRow>();
                var similar = new Dictionary<string, LocalizationRow>();
                foreach (LocalizationRow row in sheet.Rows)
                {
                    if (!owns(row.Key) || !row.TryGetText(language, out string text))
                        continue;

                    if (!exact.TryAdd(ExactForm(text), row))
                    {
                        LocalizationRow other = exact[ExactForm(text)];
                        issues.Block($"\"{text}\" trùng với {other.Key} ở dòng {other.Line}", row.Line, row.Key, language);
                    }
                    else if (!similar.TryAdd(BareForm(text), row))
                    {
                        LocalizationRow other = similar[BareForm(text)];
                        other.TryGetText(language, out string otherText);
                        issues.Warn($"\"{text}\" chỉ khác \"{otherText}\" ({other.Key}, dòng {other.Line}) ở dấu, khoảng trắng hay dấu câu", row.Line, row.Key, language);
                    }
                }
            }
        }

        // string.Format is what fills the arguments in the game, so it decides what a valid brace is.
        private static void CheckBraces(LocalizationRow row, string language, string text, LocalizationIssues issues)
        {
            if (text.IndexOf('{') < 0 && text.IndexOf('}') < 0)
                return;

            try
            {
                string.Format(CultureInfo.InvariantCulture, text, SampleArguments);
            }
            catch (FormatException)
            {
                issues.Block("dấu { } viết hỏng: phải là {0}, {1}…", row.Line, row.Key, language);
            }
        }

        // The context can offer another argument, such as {1} for a noun a language must capitalize. The amount still has to match.
        private static void CheckArguments(LocalizationRow row, string language, string fallback, string text, LocalizationIssues issues)
        {
            List<string> expected = Matches(ArgumentPattern, fallback), arguments = Matches(ArgumentPattern, text);
            List<string> offered = Matches(ArgumentPattern, row.Context).Except(expected).ToList();

            bool fits = offered.Count == 0
                ? expected.SequenceEqual(arguments)
                : expected.Count == arguments.Count && arguments.All(argument => expected.Contains(argument) || offered.Contains(argument));
            if (!fits)
                issues.Block($"tham số {Show(arguments)} khác câu gốc {Show(expected)}" + (offered.Count > 0 ? $", context cho thêm {Show(offered)}" : ""),
                    row.Line, row.Key, language);
        }

        private static void CheckInvisible(LocalizationRow row, string language, string text, LocalizationIssues issues)
        {
            if (text.Trim().Length != text.Length)
                issues.Warn("thừa khoảng trắng ở đầu hoặc cuối câu", row.Line, row.Key, language);

            // Not char.GetUnicodeCategory: it calls the soft hyphen a dash, so one pasted into the sheet would pass unseen.
            var invisible = text
                .Where(symbol => symbol != WordJoiner && CharUnicodeInfo.GetUnicodeCategory(symbol) is
                    UnicodeCategory.Format or UnicodeCategory.LineSeparator or UnicodeCategory.ParagraphSeparator)
                .Distinct()
                .Select(symbol => "U+" + ((int)symbol).ToString("X4"))
                .ToList();
            if (invisible.Count > 0)
                issues.Warn("có ký tự không nhìn thấy " + string.Join(", ", invisible), row.Line, row.Key, language);
        }

        private static string ExactForm(string text)
        {
            string visible = text.Replace("-\n", "").Replace(WordJoiner.ToString(), "").Normalize(NormalizationForm.FormC);
            return string.Join(" ", visible.Split((char[])null, StringSplitOptions.RemoveEmptyEntries)).ToUpperInvariant();
        }

        private static string BareForm(string text)
        {
            var letters = new StringBuilder();
            foreach (char symbol in text.Normalize(NormalizationForm.FormD))
            {
                if (char.IsLetterOrDigit(symbol))
                    letters.Append(char.ToUpperInvariant(symbol));
            }

            // Unlike other accented letters, d with stroke has no decomposed form.
            return letters.Replace('Đ', 'D').ToString();
        }

        private static List<string> Matches(Regex pattern, string text)
        {
            List<string> found = pattern.Matches(text).Select(match => match.Value).ToList();
            found.Sort(StringComparer.Ordinal);
            return found;
        }

        private static string Show(List<string> found) => found.Count == 0 ? "(không có)" : string.Join(" ", found);
    }
}
