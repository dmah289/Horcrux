#if UNITY_EDITOR
using System.Collections.Generic;
using System.Text;

namespace Horcrux.Runtime.Utilities.Common
{
    /// <summary>One non-blank line of delimited text: its 1-based number in the source, the line trimmed, and its trimmed cells.</summary>
    public readonly struct DelimitedLine
    {
        public int Number { get; }
        public string Text { get; }
        public IReadOnlyList<string> Cells { get; }

        public DelimitedLine(int number, string text, IReadOnlyList<string> cells)
        {
            Number = number;
            Text = text;
            Cells = cells;
        }
    }

    /// <summary>
    /// Splits text pasted from a sheet or saved as CSV into lines and cells, and formats cells back into a CSV row.
    /// Header, comments and cell rules stay with the caller.
    /// </summary>
    /// <remarks>Editor authoring only, like the importers that call it.</remarks>
    public static class DelimitedText
    {
        private const char Tab = '\t';
        private const char Comma = ',';
        private const char Quote = '"';
        private const char ByteOrderMark = (char)0xFEFF;

        private static readonly char[] QuotedCharacters = { Comma, Quote, '\n', '\r' };

        /// <summary>
        /// Non-blank lines in source order, trailing empty cells kept. A line holding a tab splits on tabs, since a copy
        /// from Google Sheets or Excel is tab-separated; any other line splits on commas.
        /// </summary>
        public static List<DelimitedLine> ReadLines(string text)
        {
            var lines = new List<DelimitedLine>();
            if (string.IsNullOrEmpty(text)) return lines;

            string[] rawLines = text.Split('\n');
            for (int i = 0; i < rawLines.Length; i++)
            {
                string raw = rawLines[i].TrimEnd('\r');
                if (string.IsNullOrWhiteSpace(raw)) continue;

                string[] cells = raw.Split(raw.IndexOf(Tab) >= 0 ? Tab : Comma);
                for (int c = 0; c < cells.Length; c++) cells[c] = cells[c].Trim();
                lines.Add(new DelimitedLine(i + 1, raw.Trim(), cells));
            }

            return lines;
        }

        /// <summary>
        /// Rows of a comma-separated file with quoted cells, which may hold commas, line breaks, and "" for one quote. Cells
        /// keep their spaces; a row's Number is the line it starts on. Broken quoting adds a message to problems.
        /// </summary>
        public static List<DelimitedLine> ReadCsv(string text, List<string> problems)
        {
            var rows = new List<DelimitedLine>();
            if (string.IsNullOrEmpty(text)) return rows;

            text = text.TrimStart(ByteOrderMark).Replace("\r\n", "\n").Replace('\r', '\n');
            var cells = new List<string>();
            var cell = new StringBuilder();
            int line = 1, rowLine = 1, rowStart = 0;
            bool isQuoted = false, isQuoteClosed = false;
            string problem = null;

            // One step past the end closes the last row, which has no line break of its own.
            for (int i = 0; i <= text.Length; i++)
            {
                bool isEnd = i == text.Length;
                char current = isEnd ? '\n' : text[i];
                if (current == '\n') line++;

                if (isQuoted && !isEnd)
                {
                    if (current != Quote) cell.Append(current);
                    else if (i + 1 < text.Length && text[i + 1] == Quote) cell.Append(text[i++]);
                    else (isQuoted, isQuoteClosed) = (false, true);
                    continue;
                }

                if (isQuoted) problem = "a quoted cell never closes";

                if (current == Comma || current == '\n')
                {
                    cells.Add(cell.ToString());
                    cell.Clear();
                    isQuoteClosed = false;
                    if (current == Comma) continue;

                    string raw = text.Substring(rowStart, i - rowStart).Trim();
                    if (raw.Length > 0) rows.Add(new DelimitedLine(rowLine, raw, cells.ToArray()));
                    if (problem != null) problems.Add($"line {rowLine}: {problem}");
                    cells.Clear();
                    problem = null;
                    (rowLine, rowStart) = (line, i + 1);
                }
                else if (current == Quote && cell.Length == 0 && !isQuoteClosed)
                {
                    isQuoted = true;
                }
                else
                {
                    if (isQuoteClosed) problem = "text follows a closing quote";
                    cell.Append(current);
                }
            }

            return rows;
        }

        /// <summary>One comma-separated row that <see cref="ReadCsv"/> splits back into the same cells; null becomes an empty cell.</summary>
        public static string FormatCsvRow(IEnumerable<string> cells)
        {
            if (cells == null) return string.Empty;

            var row = new StringBuilder();
            bool hasFirstCell = false;
            foreach (string raw in cells)
            {
                if (hasFirstCell) row.Append(Comma);
                hasFirstCell = true;

                string cell = raw ?? string.Empty;
                if (cell.IndexOfAny(QuotedCharacters) < 0)
                {
                    row.Append(cell);
                    continue;
                }

                row.Append(Quote);
                for (int i = 0; i < cell.Length; i++)
                {
                    if (cell[i] == Quote) row.Append(Quote);
                    row.Append(cell[i]);
                }

                row.Append(Quote);
            }

            return row.ToString();
        }
    }
}
#endif
