using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;

namespace Horcrux.Editor.Localization
{
    /// <summary>
    /// The files the importer writes: language files ("key, tab, text" per line) and the list of outdated translations
    /// ("language, tab, key, tab, fallback text it was translated from"). Texts stay in their written form here.
    /// </summary>
    public static class LocalizationTextFile
    {
        private const char SoftHyphen = (char)0x00AD;

        /// <summary>Puts a sheet cell on one line: line breaks become \n, invisible soft hyphens become \-.</summary>
        public static string Escape(string cell) => cell
            .Replace("\r\n", "\n")
            .Replace('\r', '\n')
            .Replace("\n", @"\n")
            .Replace(SoftHyphen.ToString(), @"\-");

        /// <summary>Written text per key; empty when the file does not exist.</summary>
        public static Dictionary<string, string> ReadTexts(string path)
        {
            var texts = new Dictionary<string, string>();
            foreach (string[] cells in ReadCells(path, 2))
                texts.TryAdd(cells[0], cells[1]);
            return texts;
        }

        /// <summary>Sorted by key, so moving rows in the sheet changes nothing here.</summary>
        public static string FormatTexts(IEnumerable<KeyValuePair<string, string>> writtenByKey) =>
            Join(writtenByKey.Select(pair => pair.Key + "\t" + pair.Value));

        /// <summary>Fallback text each outdated translation was made from, by language and key.</summary>
        public static Dictionary<(string Language, string Key), string> ReadStale(string path)
        {
            var sources = new Dictionary<(string, string), string>();
            foreach (string[] cells in ReadCells(path, 3))
                sources.TryAdd((cells[0], cells[1]), cells[2]);
            return sources;
        }

        public static string FormatStale(IReadOnlyDictionary<(string Language, string Key), string> sources) =>
            Join(sources.Select(pair => pair.Key.Language + "\t" + pair.Key.Key + "\t" + pair.Value));

        /// <summary>Content with \n line ends, so a checkout with CRLF does not look changed. Null when there is no file.</summary>
        public static string ReadContent(string path) => File.Exists(path) ? File.ReadAllText(path).Replace("\r\n", "\n") : null;

        private static string Join(IEnumerable<string> lines)
        {
            var content = new StringBuilder();
            foreach (string line in lines.OrderBy(line => line, StringComparer.Ordinal))
                content.Append(line).Append('\n');
            return content.ToString();
        }

        private static IEnumerable<string[]> ReadCells(string path, int amount)
        {
            string content = ReadContent(path);
            if (content == null)
                yield break;

            foreach (string line in content.Split('\n'))
            {
                string[] cells = line.Split(new[] { '\t' }, amount);
                if (cells.Length == amount && cells[amount - 1].Length > 0)
                    yield return cells;
            }
        }
    }
}
