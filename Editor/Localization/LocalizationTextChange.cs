using System;
using System.Collections.Generic;
using System.Linq;

namespace Horcrux.Editor.Localization
{
    /// <summary>One cell an import changes. Serializable so an open window keeps its list over a domain reload.</summary>
    [Serializable]
    public sealed class LocalizationTextChange
    {
        public string key = "";

        /// <summary>Language code, or <see cref="LocalizationSheet.ContextColumn"/>.</summary>
        public string column = "";

        /// <summary>Empty when the text is new.</summary>
        public string before = "";

        /// <summary>Empty when the text goes away.</summary>
        public string after = "";

        public override string ToString() => $"{key} · {column}: {Shown(before)} → {Shown(after)}";

        private static string Shown(string text) => text.Length > 0 ? "\"" + text + "\"" : "(trống)";
    }

    /// <summary>Cells where one sheet differs from what was there before, each difference once.</summary>
    internal sealed class LocalizationTextChanges
    {
        private readonly LocalizationSheet _sheet;
        private readonly List<LocalizationTextChange> _all = new();
        private readonly HashSet<(string Column, string Key, string Before)> _seen = new();

        public IReadOnlyList<LocalizationTextChange> All => _all;

        public LocalizationTextChanges(LocalizationSheet sheet) => _sheet = sheet;

        /// <param name="before">Text by key in this column before the import.</param>
        public void Compare(string column, IReadOnlyDictionary<string, string> before)
        {
            Dictionary<string, string> after = CellsOf(_sheet, column);
            foreach (string key in after.Keys.Union(before.Keys))
            {
                string old = before.GetValueOrDefault(key, ""), next = after.GetValueOrDefault(key, "");
                if (old != next && _seen.Add((column, key, old)))
                    _all.Add(new LocalizationTextChange { key = key, column = column, before = old, after = next });
            }
        }

        public void Compare(LocalizationSheet before)
        {
            foreach (string column in before.Languages.Union(_sheet.Languages).Append(LocalizationSheet.ContextColumn))
                Compare(column, CellsOf(before, column));
        }

        private static Dictionary<string, string> CellsOf(LocalizationSheet sheet, string column) => sheet.Rows
            .Select(row => (row.Key, Cell: column == LocalizationSheet.ContextColumn ? row.Context : row.Written(column)))
            .Where(cell => cell.Cell.Length > 0)
            .ToDictionary(cell => cell.Key, cell => cell.Cell);
    }
}
