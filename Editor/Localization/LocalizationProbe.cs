using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Threading;
using Cysharp.Threading.Tasks;
using Horcrux.Editor.Probe;
using Horcrux.Editor.UIReskin;
using LightSide;

namespace Horcrux.Editor.Localization
{
    /// <summary>
    /// Ghi mọi chữ đang hiện trong Play: chữ nào từ bảng dịch, chữ nào không, và chữ co tới đâu trong khung thật của nó, kể cả chữ
    /// code ghép. Script của dự án mở từng màn rồi gọi <see cref="Record"/>.
    /// </summary>
    public sealed class LocalizationProbe
    {
        /// <summary>Gắn vào đầu mỗi câu của bảng. Không vẽ ra gì, nên ảnh chụp vẫn là chữ người chơi thấy.</summary>
        public const string Mark = "\u2060";

        private const string FromTable = "bảng";
        private const string Elsewhere = "ngoài";

        // Từ hai chữ cái liền nhau mới là chữ cần dịch: số lượng (x2), đồng hồ (12h) thì không.
        private static readonly Regex Word = new(@"\p{L}{2}");

        private readonly object _service;
        private readonly List<string> _rows = new();
        private readonly SortedSet<string> _outside = new(StringComparer.Ordinal);

        /// <param name="service">Service ngôn ngữ của Horcrux đang chạy, đã nạp bảng chữ.</param>
        public LocalizationProbe(object service) => _service = service;

        public int RowCount => _rows.Count;

        /// <summary>Chữ đã ghi mà không lấy từ bảng, dạng <c>chữ | đường dẫn</c>.</summary>
        public IReadOnlyCollection<string> OutsideTable => _outside;

        /// <summary>
        /// Đổi ngôn ngữ rồi đánh dấu mọi câu. Gọi ngay khi service thức dậy: chữ code gán một lần lúc vào màn cũng phải mang dấu.
        /// </summary>
        public async UniTask SwitchAsync(string language, CancellationToken ct)
        {
            await (UniTask)PlayProbe.Call(_service, "SetLanguageAsync", language, ct);
            foreach (string field in new[] { "_fallback", "_current" })
            {
                // Ngôn ngữ dự phòng đang hiện thì hai field là một bảng.
                var texts = PlayProbe.Field<Dictionary<string, string>>(PlayProbe.Field<object>(_service, field), "_texts");
                foreach (string key in texts.Keys.ToList())
                    if (!texts[key].StartsWith(Mark, StringComparison.Ordinal))
                        texts[key] = Mark + texts[key];
            }

            PlayProbe.Field<Action>(_service, "LanguageChanged")?.Invoke();
        }

        /// <summary>Ghi mọi chữ đang bật, gọi sau khi layout đã chạy.</summary>
        /// <param name="screen">Tên màn, phải giống nhau giữa các lượt ngôn ngữ để <see cref="CompareSizes"/> ghép được.</param>
        /// <param name="skipPaths">Bỏ chữ có đường dẫn chứa một trong các chuỗi này.</param>
        public void Record(string screen, params string[] skipPaths)
        {
            foreach (ShownText shown in TextDump.Active(skipPaths))
            {
                // Chữ chưa dàn lần nào thì không có gì để đo.
                if (shown.Label.Buffers == null)
                {
                    Add(screen, shown.Path, shown.Text);
                    continue;
                }

                TextFitSample fit = PrefabAudit.FitShown(shown.Label);
                shown.Label.SetDirty(UniTextDirty.Text);
                Add(screen, shown.Path, shown.Text, Place(shown.Label), fit.Scale.ToString("0.000", CultureInfo.InvariantCulture),
                    fit.Overflows ? "overflow" : "", fit.Missing);
            }
        }

        /// <summary>Ghi một chữ không nằm trên nhãn nào đang hiện, như tiêu đề đọc từ config.</summary>
        public void Add(string screen, string path, string text) => Add(screen, path, text, "", "", "", "");

        /// <summary>
        /// Mỗi dòng: màn, <c>bảng</c> hay <c>ngoài</c>, đường dẫn, chữ, rồi phần <see cref="CompareSizes"/> đọc: vị trí trong cây, tỉ
        /// lệ co, tràn, ký tự thiếu.
        /// </summary>
        public void Save(string tsvPath) => File.WriteAllLines(tsvPath, _rows);

        /// <summary>
        /// So hai file <see cref="Save"/> của câu gốc và của một ngôn ngữ, từng nhãn trên từng màn: nhỏ hơn minRatio, tràn hay thiếu ký
        /// tự mà câu gốc không bị thì ra một dòng. Nhãn chỉ có ở một file thì không so; compared là số nhãn đã so.
        /// </summary>
        public static List<string> CompareSizes(string sourceTsv, string translatedTsv, float minRatio, out int compared)
        {
            var sources = new Dictionary<string, TextFitSample>();
            foreach (var (_, label, _, fit) in ReadFits(sourceTsv))
                sources.TryAdd(label, fit);

            compared = 0;
            var problems = new List<string>();
            var reported = new HashSet<string>();
            foreach (var (screen, label, path, fit) in ReadFits(translatedTsv))
            {
                if (!sources.TryGetValue(label, out TextFitSample source))
                    continue;

                compared++;
                string problem = PrefabAudit.FitProblem(source, fit, minRatio);
                if (problem != null && reported.Add(path + problem))
                    problems.Add($"{screen} · {path} · {problem}");
            }
            return problems;
        }

        private void Add(string screen, string path, string text, string place, string scale, string overflow, string missing)
        {
            bool isFromTable = text.Contains(Mark);
            string shown = text.Replace(Mark, "").Replace("\n", "\\n").Replace('\t', ' ');
            string node = path.Replace("(Clone)", "");
            _rows.Add(string.Join("\t", screen, isFromTable ? FromTable : Elsewhere, node, shown, place, scale, overflow, missing));
            if (!isFromTable && Word.IsMatch(LocalizationSheetChecks.WithoutTags(shown)))
                _outside.Add(shown + " | " + node);
        }

        // Nhiều nhãn chung một đường dẫn (các hàng của danh sách) chỉ khác nhau ở thứ tự con.
        private static string Place(UniTextBase label)
        {
            var indices = new List<int>();
            for (var node = label.transform; node != null; node = node.parent)
                indices.Add(node.GetSiblingIndex());
            return string.Join("/", Enumerable.Reverse(indices));
        }

        private static IEnumerable<(string Screen, string Label, string Path, TextFitSample Fit)> ReadFits(string tsvPath)
        {
            foreach (string line in File.ReadLines(tsvPath))
            {
                string[] cells = line.Split('\t');
                if (cells.Length < 8 || cells[1] != FromTable || cells[5].Length == 0)
                    continue;

                var fit = new TextFitSample(cells[3], float.Parse(cells[5], CultureInfo.InvariantCulture),
                    cells[3].Split(new[] { "\\n" }, StringSplitOptions.None), cells[6].Length > 0, cells[7]);
                yield return (cells[0], cells[0] + cells[2] + cells[4], cells[2], fit);
            }
        }
    }
}
