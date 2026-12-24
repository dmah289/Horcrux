using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using LightSide;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.UIReskin
{
    /// <summary>
    /// So khung chữ UniText của prefab giữa một mốc git và bản đang có: khung nào đổi, chuỗi nào vì thế nhỏ đi, dấu ngắt nào nay
    /// bỏ được. Bản cũ dựng thành prefab tạm trong Assets rồi xoá; prefab thật không bị ghi.
    /// </summary>
    public static class TextFrameDiff
    {
        private const string TempFolder = "Assets/HorcruxTextFrameDiffTemp";
        private const float Tolerance = 0.005f;

        /// <summary>
        /// Mọi nhãn có khung, cỡ chữ hay autosize đổi so với gitRef, trong prefab đổi hoặc chứa prefab đổi. Dòng mở đầu <c>!</c> là khung
        /// hẹp đi so với cỡ chữ, hoặc chữ nhỏ đi. Cùng nhãn, cùng thay đổi ở nhiều prefab thì ghi chỗ gặp đầu.
        /// </summary>
        /// <param name="screen">Cỡ canvas của màn hẹp nhất, cho khung kéo theo mép màn. Để trống thì khung kéo giãn có thể ra 0.</param>
        public static string Report(string gitRef, string folder, Vector2 screen = default)
        {
            var changed = ChangedPrefabs(gitRef);
            var affected = AssetDatabase.FindAssets("t:Prefab", new[] { folder }).Select(AssetDatabase.GUIDToAssetPath)
                .Where(path => AssetDatabase.GetDependencies(path, true).Any(changed.Contains)).ToList();

            var lines = new List<(string Path, string Line, string Change)>();
            var repeats = new Dictionary<string, int>();
            using (var old = new OldPrefabs(gitRef, affected, changed))
            {
                foreach (var path in affected)
                {
                    if (!old.TryGet(path, out var oldPath))
                        continue;
                    var before = Frames(oldPath, screen);
                    foreach (var (node, frame) in Frames(path, screen))
                    {
                        if (!before.Remove(node, out var source))
                            lines.Add((path, "+ " + node + " | " + frame, null));
                        else if (!frame.Matches(source))
                        {
                            var change = Describe(source, frame);
                            var key = node.Substring(node.LastIndexOf('/') + 1) + change;
                            if (repeats.TryGetValue(key, out var count))
                                repeats[key] = count + 1;
                            else
                            {
                                repeats[key] = 0;
                                lines.Add((path, (frame.IsTighterThan(source) ? "! " : "  ") + node + " | " + change, key));
                            }
                        }
                    }
                    lines.AddRange(before.Keys.Select(node => (path, "- " + node, (string)null)));
                }
            }

            var sb = new StringBuilder();
            foreach (var group in lines.GroupBy(line => line.Path))
            {
                sb.Append(group.Key).Append('\n');
                foreach (var (_, line, change) in group)
                {
                    sb.Append(line);
                    if (change != null && repeats[change] > 0)
                        sb.Append(" | +").Append(repeats[change]).Append(" chỗ giống hệt");
                    sb.Append('\n');
                }
            }
            return sb.Append(affected.Count).Append(" prefab đã so với ").Append(gitRef).Append('\n').ToString();
        }

        /// <summary>
        /// Đo cùng các chuỗi trong khung cũ và khung mới. Dòng <c>!</c>: chữ thật sự nhỏ đi, hay nay tràn. Dòng <c>%</c>: chỉ tỉ lệ so với cỡ
        /// tối đa giảm, chữ thật không nhỏ hơn — ngưỡng tính theo phần trăm sẽ bắt nhầm. Chuỗi không kém đi thì chỉ đếm.
        /// </summary>
        /// <param name="readable">Mức phần trăm mà dòng tóm tắt đếm số chuỗi nằm dưới.</param>
        /// <param name="oldNodePath">Đường dẫn của nhãn ở mốc cũ, khi nó đã đổi tên hay đổi chỗ.</param>
        public static string Compare(string gitRef, string prefabPath, string nodePath, IEnumerable<string> texts, float readable = 0.8f,
            string oldNodePath = null)
        {
            using var old = new OldPrefabs(gitRef, new[] { prefabPath }, ChangedPrefabs(gitRef));
            if (!old.TryGet(prefabPath, out var oldPath))
                throw new ArgumentException(prefabPath + " không có ở " + gitRef);
            return CompareFrames(oldPath, oldNodePath ?? nodePath, prefabPath, nodePath, texts, readable);
        }

        /// <summary>Như <see cref="Compare"/>, giữa hai khung đang có: bản chép thử với bản gốc, hay hai nhãn cùng hiện một bộ chuỗi.</summary>
        public static string CompareFrames(string oldPath, string oldNodePath, string prefabPath, string nodePath, IEnumerable<string> texts,
            float readable = 0.8f)
        {
            var values = texts.Distinct().ToArray();
            var source = FrameAt(oldPath, oldNodePath);
            var frame = FrameAt(prefabPath, nodePath);
            var before = PrefabAudit.FitTexts(oldPath, oldNodePath, values);
            var after = PrefabAudit.FitTexts(prefabPath, nodePath, values);

            var worse = new List<(float Scale, string Line)>();
            for (var i = 0; i < values.Length; i++)
            {
                var isSmaller = after[i].Scale * frame.Size < before[i].Scale * source.Size * (1 - Tolerance);
                var isBroken = after[i].Overflows && !before[i].Overflows;
                if (!isSmaller && !isBroken && after[i].Scale >= before[i].Scale - Tolerance)
                    continue;
                worse.Add((after[i].Scale, (isSmaller || isBroken ? "! " : "% ") + string.Join("⏎", after[i].Lines) + " | " +
                    Percent(before[i].Scale) + " → " + Percent(after[i].Scale) + " | size " + Number(before[i].Scale * source.Size) + " → " +
                    Number(after[i].Scale * frame.Size) + " | " + before[i].Lines.Length + " → " + after[i].Lines.Length + " dòng" +
                    (after[i].Overflows ? " | overflow" : "")));
            }

            var sb = new StringBuilder(Describe(source, frame)).Append('\n');
            if (values.Length > 0)
                sb.Append(values.Length).Append(" chuỗi | nhỏ nhất ").Append(Percent(before.Min(fit => fit.Scale))).Append(" → ")
                    .Append(Percent(after.Min(fit => fit.Scale))).Append(" | dưới ").Append(Percent(readable)).Append(": ")
                    .Append(before.Count(fit => fit.Scale < readable)).Append(" → ").Append(after.Count(fit => fit.Scale < readable)).Append('\n');
            foreach (var (_, line) in worse.OrderBy(entry => entry.Scale))
                sb.Append(line).Append('\n');
            return sb.ToString();
        }

        /// <summary>
        /// Chuỗi có xuống dòng gõ tay mà bỏ đi vẫn đạt mức của mọi khung nó hiện: <c>chữ đang có → chữ bỏ ngắt | % ở từng khung</c>, kèm
        /// các dòng mới ở khung nào chữ vẫn xuống dòng: chỗ ngắt tự động có thể xấu hơn chỗ gõ tay. Dấu gạch
        /// trước chỗ ngắt có thể là gạch thật của từ nên mỗi cách viết đạt ra một dòng: người dịch chọn. Bỏ ngắt mà UniText vẫn tự xuống
        /// dòng y như cũ ở mọi khung thì không ghi.
        /// </summary>
        /// <param name="frames">Mọi khung mà chuỗi hiện ra, mỗi khung một mức tối thiểu.</param>
        public static string RemovableBreaks(string prefabPath, IEnumerable<string> texts, params (string NodePath, float MinScale)[] frames)
        {
            if (frames.Length == 0)
                throw new ArgumentException("cần ít nhất một khung");

            var candidates = texts.Distinct().Where(text => text.Contains('\n'))
                .SelectMany(text => WithoutBreaks(text).Select(joined => (Text: text, Joined: joined))).ToArray();
            var fits = frames.Select(frame => PrefabAudit.FitTexts(prefabPath, frame.NodePath, candidates.Select(pair => pair.Joined))).ToArray();
            var current = frames.Select(frame => PrefabAudit.FitTexts(prefabPath, frame.NodePath, candidates.Select(pair => pair.Text))).ToArray();

            var sb = new StringBuilder();
            for (var i = 0; i < candidates.Length; i++)
            {
                if (frames.Where((frame, f) => fits[f][i].Scale < frame.MinScale || fits[f][i].Overflows || fits[f][i].Missing.Length > 0).Any())
                    continue;
                if (frames.Select((_, f) => fits[f][i].Lines.SequenceEqual(current[f][i].Lines)).All(isSame => isSame))
                    continue;
                sb.Append(candidates[i].Text.Replace("\n", "⏎")).Append(" → ").Append(candidates[i].Joined).Append(" | ")
                    .Append(string.Join(" · ", fits.Select(fit => Percent(fit[i].Scale) +
                        (fit[i].Lines.Length > 1 ? " " + string.Join("⏎", fit[i].Lines) : "")))).Append('\n');
            }
            return sb.ToString();
        }

        private static IEnumerable<string> WithoutBreaks(string text)
        {
            if (text.Contains("-\n"))
            {
                yield return Spaced(text.Replace("-\n", ""));
                yield return Spaced(text.Replace("-\n", "-"));
            }
            else
                yield return Spaced(text);
        }

        // Chữ Hán và kana viết liền: thay chỗ ngắt bằng dấu cách là viết sai.
        private static string Spaced(string text)
        {
            var sb = new StringBuilder();
            for (var i = 0; i < text.Length; i++)
            {
                if (text[i] != '\n')
                    sb.Append(text[i]);
                else if (i == 0 || i == text.Length - 1 || !(IsUnspaced(text[i - 1]) && IsUnspaced(text[i + 1])))
                    sb.Append(' ');
            }
            return sb.ToString();
        }

        private static bool IsUnspaced(char symbol) => symbol is >= '\u3040' and <= '\u30FF' or >= '\u3400' and <= '\u9FFF';

        private static Dictionary<string, Frame> Frames(string prefabPath, Vector2 screen)
        {
            var frames = new Dictionary<string, Frame>();
            PrefabAudit.ReadOnly(prefabPath, root =>
            {
                if (screen != default)
                    PrefabAudit.FillScreen(root, screen);
                foreach (var text in root.GetComponentsInChildren<UniTextBase>(true))
                {
                    // Anh em trùng tên là hợp lệ trong prefab; đánh số theo thứ tự trong cây.
                    var path = PrefabAudit.PathOf(root, text.transform);
                    var key = path;
                    for (var i = 2; frames.ContainsKey(key); i++)
                        key = path + "#" + i;
                    frames[key] = new Frame(text);
                }
            });
            return frames;
        }

        private static Frame FrameAt(string prefabPath, string nodePath) => Frames(prefabPath, default).TryGetValue(nodePath, out var frame)
            ? frame
            : throw new ArgumentException(nodePath + " không có UniText");

        private static string Describe(Frame before, Frame after) =>
            before + " → " + after + " | rộng " + Number(before.WideEm) + " → " + Number(after.WideEm) + "em, cao " +
            Number(before.HighEm) + " → " + Number(after.HighEm) + "em";

        private static string Percent(float value) => Mathf.RoundToInt(value * 100) + "%";

        private static string Number(float value) =>
            value.ToString(Mathf.Abs(value) < 10 ? "0.###" : "0.#", System.Globalization.CultureInfo.InvariantCulture);

        private static HashSet<string> ChangedPrefabs(string gitRef) => Git($"diff --name-only --relative --no-renames {gitRef} -- \"*.prefab\"")
            .Split('\n', StringSplitOptions.RemoveEmptyEntries).Select(line => line.Trim()).ToHashSet();

        private static string Git(string arguments)
        {
            using var process = Process.Start(new ProcessStartInfo("git", "-c core.quotepath=off " + arguments)
            {
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                StandardOutputEncoding = Encoding.UTF8,
                WorkingDirectory = Path.GetDirectoryName(Application.dataPath),
            });
            // Đọc hai luồng cùng lúc: đọc lần lượt thì git kẹt khi luồng kia đầy.
            var error = process.StandardError.ReadToEndAsync();
            var output = process.StandardOutput.ReadToEnd();
            process.WaitForExit();
            if (process.ExitCode != 0)
                throw new InvalidOperationException("git " + arguments + ": " + error.Result.Trim());
            return output;
        }

        /// <summary>Vùng chữ được nằm (đã trừ padding) và cỡ chữ lớn nhất, đo trong không gian gốc prefab.</summary>
        private readonly struct Frame
        {
            private readonly Vector2 _area;
            private readonly bool _isAuto;
            private readonly float _smallest;

            /// <summary>Cỡ chữ khi không bị co.</summary>
            public readonly float Size;

            // Chữ co theo tỉ số khung trên cỡ chữ: em mới nói được phần trăm sẽ tăng hay giảm.
            public float WideEm => _area.x / Size;
            public float HighEm => _area.y / Size;

            public Frame(UniTextBase text)
            {
                var scale = ShownScale(text.transform);
                var rect = text.rectTransform.rect;
                _isAuto = text.AutoSize;
                Size = (_isAuto ? text.MaxFontSize : text.FontSize) * Mathf.Abs(scale.y);
                _smallest = _isAuto ? text.MinFontSize * Mathf.Abs(scale.y) : Size;
                _area = new Vector2((rect.width - text.Padding.x - text.Padding.z) * Mathf.Abs(scale.x),
                    (rect.height - text.Padding.y - text.Padding.w) * Mathf.Abs(scale.y));
            }

            // Scale lưu bằng 0 là khởi điểm của tween hiện ra: lúc người chơi đọc thì chữ đã về cỡ đầy đủ.
            private static Vector2 ShownScale(Transform node)
            {
                var scale = Vector2.one;
                for (; node != null; node = node.parent)
                    scale *= new Vector2(node.localScale.x == 0 ? 1 : node.localScale.x, node.localScale.y == 0 ? 1 : node.localScale.y);
                return scale;
            }

            public bool Matches(Frame other) => _isAuto == other._isAuto && IsNear(Size, other.Size) && IsNear(_smallest, other._smallest) &&
                                                IsNear(_area.x, other._area.x) && IsNear(_area.y, other._area.y);

            public bool IsTighterThan(Frame other) => Size < other.Size * (1 - Tolerance) || WideEm < other.WideEm * (1 - Tolerance) ||
                                                      HighEm < other.HighEm * (1 - Tolerance);

            private static bool IsNear(float a, float b) => Mathf.Abs(a - b) <= Tolerance * Mathf.Max(Mathf.Abs(a), Mathf.Abs(b));

            public override string ToString() => Number(_area.x) + "x" + Number(_area.y) + " size " + Number(Size) +
                                                 (_isAuto ? " auto từ " + Number(_smallest) : " cố định");
        }

        /// <summary>
        /// Prefab ở mốc cũ, mỗi file một GUID mới. Prefab lồng và prefab gốc cũng đã đổi thì được dựng theo và nối lại, nếu không bản cũ
        /// sẽ mang khung của bản mới.
        /// </summary>
        private sealed class OldPrefabs : IDisposable
        {
            private readonly Dictionary<string, string> _paths = new();

            public OldPrefabs(string gitRef, IEnumerable<string> prefabPaths, HashSet<string> changed)
            {
                var needed = prefabPaths.SelectMany(path => AssetDatabase.GetDependencies(path, true))
                    .Where(path => path.EndsWith(".prefab", StringComparison.OrdinalIgnoreCase)).Distinct()
                    .Where(path => AssetDatabase.GetDependencies(path, true).Any(changed.Contains)).ToList();
                var known = Git($"ls-tree -r --name-only {gitRef} -- .").Split('\n').Select(line => line.Trim()).ToHashSet();
                var guids = needed.Where(path => !changed.Contains(path) || known.Contains(path))
                    .ToDictionary(path => path, _ => GUID.Generate().ToString());

                // Không đổi thì không phải dựng: chính prefab đang có là bản cũ.
                foreach (var path in prefabPaths.Where(path => !needed.Contains(path)))
                    _paths[path] = path;
                if (guids.Count == 0)
                    return;

                if (AssetDatabase.IsValidFolder(TempFolder))
                    throw new InvalidOperationException(TempFolder + " còn từ lượt trước: xem rồi xoá");
                try
                {
                    AssetDatabase.StartAssetEditing();
                    try
                    {
                        foreach (var (path, guid) in guids)
                            Write(gitRef, path, guid, guids, changed);
                        foreach (var path in guids.Keys)
                            AssetDatabase.ImportAsset(_paths[path]);
                    }
                    finally
                    {
                        AssetDatabase.StopAssetEditing();
                    }
                }
                catch
                {
                    Dispose();
                    throw;
                }
            }

            /// <summary>False khi prefab chưa có ở mốc cũ.</summary>
            public bool TryGet(string path, out string oldPath) => _paths.TryGetValue(path, out oldPath);

            private void Write(string gitRef, string path, string guid, Dictionary<string, string> guids, HashSet<string> changed)
            {
                var yaml = changed.Contains(path) ? Git($"show \"{gitRef}:./{path}\"") : File.ReadAllText(path);
                if (!yaml.StartsWith("%YAML"))
                    throw new InvalidOperationException(path + " không lưu dạng chữ (Asset Serialization › Force Text)");
                foreach (var (other, newGuid) in guids)
                    yaml = yaml.Replace(AssetDatabase.AssetPathToGUID(other), newGuid);

                // Giữ tên file: root của prefab mang tên file, và đường dẫn nhãn ở root là tên đó.
                var target = TempFolder + "/" + _paths.Count + "/" + Path.GetFileName(path);
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                File.WriteAllText(target, yaml);
                File.WriteAllText(target + ".meta", "fileFormatVersion: 2\nguid: " + guid + "\nPrefabImporter:\n  externalObjects: {}\n");
                _paths[path] = target;
            }

            public void Dispose()
            {
                // Hỏng trước lượt import thì AssetDatabase chưa biết thư mục này, DeleteAsset không xoá được.
                if (Directory.Exists(TempFolder) && !AssetDatabase.DeleteAsset(TempFolder))
                {
                    FileUtil.DeleteFileOrDirectory(TempFolder);
                    FileUtil.DeleteFileOrDirectory(TempFolder + ".meta");
                }
            }
        }
    }
}
