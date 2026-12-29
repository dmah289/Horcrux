using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using Horcrux.Editor.Common;
using Horcrux.Editor.Probe;
using LightSide;
using UnityEditor;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.UIReskin
{
    /// <summary>
    /// Soát prefab sau khi dựng: script mất, reference gãy, listener lưu sẵn trong UnityEvent, override của từng prefab instance.
    /// Override "nhiễu" là giá trị engine ghi lại mỗi lần tính (vị trí do LayoutGroup xếp, cỡ do ContentSizeFitter, mã style
    /// của TMP): giữ trong file thì che thay đổi của prefab gốc. Gỡ override luôn chạy thử trước (apply false), in đúng dòng sẽ gỡ.
    /// </summary>
    public static class PrefabAudit
    {
        /// <summary>Mỗi prefab trong folder (kể cả thư mục con) một khối: base của variant, số override, rồi từng lỗi.</summary>
        public static string Report(string folder)
        {
            var sb = new StringBuilder();
            foreach (var guid in AssetDatabase.FindAssets("t:Prefab", new[] { folder }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                var root = PrefabUtility.LoadPrefabContents(path);
                try
                {
                    AppendPrefab(sb, path, root);
                }
                finally
                {
                    PrefabUtility.UnloadPrefabContents(root);
                }
            }
            return sb.ToString();
        }

        /// <summary>
        /// Một dòng mỗi override của các prefab instance ngoài cùng (kể cả root của variant): <c>instance | object:Type.property = giá trị</c>,
        /// dòng nhiễu mở đầu bằng <c>~</c>. Thêm dòng <c>+</c> component, object thêm vào và <c>-</c> component đã gỡ.
        /// Override bắt buộc (vị trí, tên của root instance) không in. filter giữ dòng chứa chuỗi đó.
        /// </summary>
        public static string ListOverrides(string prefabPath, string filter = null)
        {
            var sb = new StringBuilder();
            var root = PrefabUtility.LoadPrefabContents(prefabPath);
            try
            {
                foreach (var instance in OutermostInstances(root))
                {
                    foreach (var entry in Collect(root, instance))
                        AppendIf(sb, entry.Line, filter);
                    foreach (var added in PrefabUtility.GetAddedGameObjects(instance))
                        AppendIf(sb, "+ " + PathOf(root, added.instanceGameObject.transform), filter);
                    foreach (var added in PrefabUtility.GetAddedComponents(instance))
                        AppendIf(sb, "+ " + PathOf(root, added.instanceComponent.transform) + ":" + added.instanceComponent.GetType().Name, filter);
                    foreach (var removed in PrefabUtility.GetRemovedComponents(instance))
                        AppendIf(sb, "- " + PathOf(root, removed.containingInstanceGameObject.transform) + ":" + removed.assetComponent.GetType().Name, filter);
                }
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }
            return sb.ToString();
        }

        /// <summary>
        /// Gỡ override có dòng (đúng định dạng <see cref="ListOverrides"/>) được select chọn. apply false chỉ in dòng sẽ gỡ.
        /// Override bắt buộc không bao giờ bị gỡ.
        /// </summary>
        public static string RevertOverrides(string prefabPath, Func<string, bool> select, bool apply = false)
        {
            var sb = new StringBuilder();
            Action<GameObject> revert = root =>
            {
                foreach (var instance in OutermostInstances(root))
                {
                    var keep = new List<PropertyModification>();
                    var removed = 0;
                    foreach (var entry in Collect(root, instance, includeDefault: true))
                    {
                        if (!entry.Default && select(entry.Line))
                        {
                            sb.Append(entry.Line).Append('\n');
                            removed++;
                        }
                        else
                            keep.Add(entry.Modification);
                    }
                    if (apply && removed > 0)
                        PrefabUtility.SetPropertyModifications(instance, keep.ToArray());
                }
            };
            if (apply)
                PrefabEdit.Edit(prefabPath, revert);
            else
                ReadOnly(prefabPath, revert);
            return (apply ? "reverted\n" : "dry run\n") + sb;
        }

        /// <summary>Gỡ mọi override nhiễu (dòng <c>~</c>).</summary>
        public static string PruneNoise(string prefabPath, bool apply = false) =>
            RevertOverrides(prefabPath, line => line.StartsWith("~"), apply);

        /// <summary>
        /// Soát chữ đổi theo dữ liệu có co trong vùng art không: mỗi prefab có UniText một khối, mỗi chữ một dòng
        /// <c>node | size s | auto min-max | set by Type.field</c>. Dòng nghi mở đầu <c>!</c>: <c>fixed</c> khi script giữ chữ mà
        /// tắt autosize, <c>image rect</c> khi chữ autosize phủ đúng rect Image cha.
        /// </summary>
        public static string TextFit(string folder)
        {
            var sb = new StringBuilder();
            foreach (var guid in AssetDatabase.FindAssets("t:Prefab", new[] { folder }))
            {
                var path = AssetDatabase.GUIDToAssetPath(guid);
                ReadOnly(path, root => AppendTextFit(sb, path, root));
            }
            return sb.ToString();
        }

        /// <summary>
        /// Đặt lần lượt từng chuỗi vào chữ UniText ở nodePath (đường dẫn như dòng của <see cref="TextFit"/>), để chính UniText co và
        /// ngắt dòng trong khung chữ đó, rồi đọc kết quả. fonts khác null thì đo bằng bộ font đó. Prefab không bị lưu.
        /// </summary>
        public static List<TextFitSample> FitTexts(string prefabPath, string nodePath, IEnumerable<string> texts, UniTextFontStack fonts = null)
        {
            var samples = new List<TextFitSample>();
            ReadOnly(prefabPath, root =>
            {
                var node = nodePath == root.name ? root.transform : PrefabEdit.Child(root, nodePath);
                if (!node.TryGetComponent<UniTextBase>(out var text))
                    throw new ArgumentException(nodePath + " không có UniText");
                if (fonts != null)
                    text.FontStack = fonts;
                foreach (var value in texts)
                    samples.Add(FitText(text, value));
            });
            return samples;
        }

        /// <summary>
        /// So từng chuỗi với source trong cùng khung: nhỏ hơn minRatio lần source, tràn mà source không tràn, hay thiếu ký tự
        /// thì ra một dòng <c>chữ | size 61% | overflow | missing č</c>. Rỗng là đạt.
        /// </summary>
        public static string FitProblems(string prefabPath, string nodePath, string source, IEnumerable<string> texts, float minRatio)
        {
            var fits = FitTexts(prefabPath, nodePath, new[] { source }.Concat(texts));
            var sb = new StringBuilder();
            foreach (var fit in fits.Skip(1))
            {
                var problem = FitProblem(fits[0], fit, minRatio);
                if (problem != null)
                    sb.Append(problem).Append('\n');
            }
            return sb.ToString();
        }

        /// <summary>Dòng của <see cref="FitProblems"/> cho một chuỗi; đạt thì null.</summary>
        internal static string FitProblem(TextFitSample source, TextFitSample fit, float minRatio)
        {
            var ratio = fit.Scale / source.Scale;
            var overflows = fit.Overflows && !source.Overflows;
            if (ratio >= minRatio && !overflows && fit.Missing.Length == 0)
                return null;
            return string.Join("⏎", fit.Lines) + " | size " + Mathf.RoundToInt(ratio * 100) + "%" +
                   (overflows ? " | overflow" : "") + (fit.Missing.Length > 0 ? " | missing " + fit.Missing : "");
        }

        /// <summary>
        /// Đẩy override có dòng được select chọn lên prefab targetPath trong chuỗi gốc (variant lên base, hay base tầng giữa):
        /// override rời prefab này, mọi variant khác của target nhận giá trị. apply false chỉ in dòng sẽ đẩy. Target không
        /// nằm trong chuỗi gốc của một dòng được chọn thì ném trước khi đẩy dòng nào.
        /// </summary>
        public static string ApplyOverrides(string prefabPath, Func<string, bool> select, string targetPath, bool apply = false)
        {
            var sb = new StringBuilder();
            Action<GameObject> push = root =>
            {
                var selected = new List<Entry>();
                foreach (var instance in OutermostInstances(root))
                    foreach (var entry in Collect(root, instance))
                        if (select(entry.Line))
                        {
                            if (entry.Instance == null || PrefabUtility.GetCorrespondingObjectFromSourceAtPath(entry.Instance, targetPath) == null)
                                throw new ArgumentException(targetPath + " không nằm trong chuỗi gốc của: " + entry.Line);
                            selected.Add(entry);
                        }
                foreach (var entry in selected)
                {
                    sb.Append(entry.Line).Append('\n');
                    if (apply)
                    {
                        var property = new SerializedObject(entry.Instance).FindProperty(entry.Modification.propertyPath);
                        PrefabUtility.ApplyPropertyOverride(property, targetPath, InteractionMode.AutomatedAction);
                    }
                }
            };
            if (apply)
                PrefabEdit.Edit(prefabPath, push);
            else
                ReadOnly(prefabPath, push);
            return (apply ? "applied to " : "dry run to ") + targetPath + "\n" + sb;
        }

        private struct Entry
        {
            public PropertyModification Modification;
            public Object Instance;
            public string Line;
            public bool Default;
        }

        private static void AppendPrefab(StringBuilder sb, string path, GameObject root)
        {
            sb.Append(path);
            var source = PrefabUtility.GetCorrespondingObjectFromSource(root);
            if (source != null)
                sb.Append("  variant of ").Append(AssetDatabase.GetAssetPath(source));
            sb.Append('\n');

            foreach (var instance in OutermostInstances(root))
            {
                int total = 0, noise = 0;
                foreach (var entry in Collect(root, instance))
                {
                    total++;
                    if (entry.Line[0] == '~')
                        noise++;
                }
                if (total > 0)
                    sb.Append("  overrides ").Append(PathOf(root, instance.transform)).Append(": ").Append(total)
                        .Append(noise > 0 ? " (noise " + noise + ")" : "").Append('\n');
            }

            foreach (var t in root.GetComponentsInChildren<Transform>(true))
            {
                var missing = GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(t.gameObject);
                if (missing > 0)
                    sb.Append("  missing script: ").Append(PathOf(root, t)).Append(" x").Append(missing).Append('\n');
                foreach (var component in t.GetComponents<Component>())
                {
                    if (component == null)
                        continue;
                    var visitor = new ReferenceVisitor { Lines = sb, Prefix = PathOf(root, t) + ":" + component.GetType().Name };
                    SerializedPropertyWalker.Walk(new SerializedObject(component), ref visitor);
                }
            }
        }

        // reference gãy (asset đã xoá, object đã gỡ) và listener lưu sẵn trong UnityEvent (m_PersistentCalls.m_Calls[i].m_Target)
        private struct ReferenceVisitor : IReferencePropertyVisitor
        {
            public StringBuilder Lines;
            public string Prefix;

            public void Visit(SerializedObject so, SerializedProperty property, RefPropertyKind kind)
            {
                if (kind != RefPropertyKind.ObjectReference)
                    return;
                var path = property.propertyPath;
                if (path.Contains("m_PersistentCalls.m_Calls") && path.EndsWith("m_Target"))
                {
                    var method = so.FindProperty(path.Substring(0, path.Length - "m_Target".Length) + "m_MethodName");
                    var target = property.objectReferenceValue;
                    Lines.Append("  listener: ").Append(Prefix).Append('.').Append(path.Substring(0, path.IndexOf(".m_PersistentCalls")))
                        .Append(" -> ").Append(target != null ? target.name + ":" + target.GetType().Name : "null")
                        .Append('.').Append(method != null ? method.stringValue : "?").Append('\n');
                    return;
                }
                if (property.objectReferenceValue == null && property.objectReferenceInstanceIDValue != 0)
                    Lines.Append("  missing ref: ").Append(Prefix).Append('.').Append(path).Append('\n');
            }
        }

        private static void AppendTextFit(StringBuilder sb, string path, GameObject root)
        {
            var texts = root.GetComponentsInChildren<UniTextBase>(true);
            if (texts.Length == 0)
                return;

            // script giữ reference tới chữ (hay GameObject của nó) là dấu hiệu chữ do code ghi, đổi theo dữ liệu
            var setters = new Dictionary<Object, string>();
            foreach (var behaviour in root.GetComponentsInChildren<MonoBehaviour>(true))
            {
                if (behaviour == null || behaviour is UIBehaviour)
                    continue;
                var visitor = new SetterVisitor { Setters = setters, Owner = behaviour.GetType().Name };
                SerializedPropertyWalker.Walk(new SerializedObject(behaviour), ref visitor);
            }

            sb.Append(path).Append('\n');
            foreach (var text in texts)
            {
                var so = new SerializedObject(text);
                var auto = so.FindProperty("autoSize").boolValue;
                if (!setters.TryGetValue(text, out var setter) && !setters.TryGetValue(text.gameObject, out setter))
                    setter = ScriptOnSameObject(text.gameObject);
                var flag = setter != null && !auto ? "fixed" : auto && FillsParentImage(text.rectTransform) ? "image rect" : null;

                sb.Append(flag != null ? "! " : "  ").Append(PathOf(root, text.transform))
                    .Append(" | size ").Append(so.FindProperty("fontSize").floatValue);
                if (auto)
                    sb.Append(" | auto ").Append(so.FindProperty("minFontSize").floatValue).Append('-').Append(so.FindProperty("maxFontSize").floatValue);
                else
                    sb.Append(" | auto off");
                if (setter != null)
                    sb.Append(" | set by ").Append(setter);
                if (flag != null)
                    sb.Append(" | ").Append(flag);
                sb.Append('\n');
            }
        }

        // UniText ngừng co khi chiều cao còn lố dưới 0.01 đơn vị; chặt hơn thì chữ nó coi là vừa bị báo tràn.
        private const float FitTolerance = 0.011f;

        private const int WordJoiner = 0x2060;

        internal static TextFitSample FitText(UniTextBase text, string value)
        {
            text.Text = value;
            return FitShown(text);
        }

        /// <summary>Đo chữ nhãn đang giữ. Lượt đo dùng chung buffer với lượt vẽ: trong Play phải gọi SetDirty sau khi đo.</summary>
        internal static TextFitSample FitShown(UniTextBase text)
        {
            // Lượt co và ngắt dòng của chính UniText; MeasureText chỉ trả cỡ khối chữ, không trả cỡ chữ và từng dòng.
            PlayProbe.Call(text, "EnsureLayoutFit");

            // Đọc hết buffer trước MeasureText: lượt đo chạy lại layout trên cùng buffer. Bề rộng lấy từ dòng vì MeasureText
            // làm tròn nó lên số nguyên, chữ đặt trong world chỉ rộng một hai đơn vị thì chuỗi nào cũng thành tràn.
            var scale = text.CurrentFontSize / (text.AutoSize ? text.MaxFontSize : text.FontSize);
            var lines = ReadLines(text.Buffers);
            var splitsWord = SplitsWord(text.Buffers);
            var missing = MissingGlyphs(text);
            var width = LineWidth(text.Buffers, text.CurrentFontSize) + text.Padding.x + text.Padding.z;

            var rect = text.rectTransform.rect;
            var height = text.MeasureText(new TextMeasureOptions { maxWidth = rect.width, maxHeight = rect.height }).y;
            return new TextFitSample(text.Text, scale, lines,
                width > rect.width + FitTolerance || height > rect.height + FitTolerance, missing, splitsWord);
        }

        private static float LineWidth(UniTextBuffers buffers, float fontSize)
        {
            var width = 0f;
            for (var i = 0; i < buffers.lines.count; i++)
                width = Mathf.Max(width, buffers.lines[i].width + buffers.lines[i].startMargin);
            return width * buffers.GetGlyphScale(fontSize);
        }

        private static string[] ReadLines(UniTextBuffers buffers)
        {
            var lines = new string[buffers.lines.count];
            for (var i = 0; i < lines.Length; i++)
            {
                var range = buffers.lines[i].range;
                var line = new StringBuilder();
                for (var c = range.start; c < range.End; c++)
                    line.Append(char.ConvertFromUtf32(buffers.codepoints[c]));
                lines[i] = line.ToString().TrimEnd();
            }
            return lines;
        }

        private static bool SplitsWord(UniTextBuffers buffers)
        {
            for (var i = 0; i < buffers.lines.count - 1; i++)
            {
                // U+2060 không vẽ ra gì: từ nối bằng nó mà UniText vẫn bẻ thì mắt vẫn thấy một từ bị xé.
                var after = buffers.lines[i].range.End;
                var before = after - 1;
                while (before > 0 && buffers.codepoints[before] == WordJoiner)
                    before--;
                while (after < buffers.codepoints.count - 1 && buffers.codepoints[after] == WordJoiner)
                    after++;
                if (IsLetter(buffers.codepoints[before]) && IsLetter(buffers.codepoints[after]))
                    return true;
            }
            return false;
        }

        private static bool IsLetter(int codepoint) => char.IsLetterOrDigit(char.ConvertFromUtf32(codepoint), 0);

        // font hệ điều hành vẽ thay thì máy người chơi ra hình khác hay ô trống, nên tính là thiếu; U+FFFC là chỗ của icon
        private static string MissingGlyphs(UniTextBase text)
        {
            var missing = "";
            var provider = text.FontProvider;
            var codepoints = text.Buffers.codepoints;
            for (var i = 0; i < codepoints.count; i++)
            {
                var symbol = char.ConvertFromUtf32(codepoints[i]);
                if (codepoints[i] == 0xFFFC || missing.Contains(symbol) || char.IsWhiteSpace(symbol, 0) ||
                    CharUnicodeInfo.GetUnicodeCategory(symbol, 0) is UnicodeCategory.Control or UnicodeCategory.Format)
                    continue;
                var font = provider.GetFont(provider.FindFontForCodepoint(codepoints[i]));
                if (font == null || PlayProbe.Field<bool>(font, "isSystemFont") || font.GetGlyphIndexForUnicode((uint)codepoints[i]) == 0)
                    missing += symbol;
            }
            return missing;
        }

        // script không phải UI cùng object (bản địa hoá, bộ đếm) thường ghi chữ qua GetComponent, không qua ô kéo thả
        private static string ScriptOnSameObject(GameObject go)
        {
            foreach (var behaviour in go.GetComponents<MonoBehaviour>())
                if (behaviour != null && !(behaviour is UIBehaviour))
                    return behaviour.GetType().Name;
            return null;
        }

        private static bool FillsParentImage(RectTransform rect)
        {
            if (rect.parent == null || !rect.parent.TryGetComponent<Image>(out var image))
                return false;
            var own = new Vector3[4];
            var parent = new Vector3[4];
            rect.GetWorldCorners(own);
            image.rectTransform.GetWorldCorners(parent);
            return Vector3.Distance(own[0], parent[0]) < 0.5f && Vector3.Distance(own[2], parent[2]) < 0.5f;
        }

        private struct SetterVisitor : IReferencePropertyVisitor
        {
            public Dictionary<Object, string> Setters;
            public string Owner;

            public void Visit(SerializedObject so, SerializedProperty property, RefPropertyKind kind)
            {
                if (kind != RefPropertyKind.ObjectReference || property.objectReferenceValue == null ||
                    property.propertyPath.Contains("m_PersistentCalls"))
                    return;
                if (!Setters.ContainsKey(property.objectReferenceValue))
                    Setters[property.objectReferenceValue] = Owner + "." + property.propertyPath;
            }
        }

        private static List<GameObject> OutermostInstances(GameObject root)
        {
            var result = new List<GameObject>();
            foreach (var t in root.GetComponentsInChildren<Transform>(true))
                if (PrefabUtility.IsOutermostPrefabInstanceRoot(t.gameObject))
                    result.Add(t.gameObject);
            return result;
        }

        private static List<Entry> Collect(GameObject root, GameObject instance, bool includeDefault = false)
        {
            var entries = new List<Entry>();
            var modifications = PrefabUtility.GetPropertyModifications(instance);
            if (modifications == null)
                return entries;

            // target của override là object trong prefab nguồn trực tiếp; tra ngược ra object trên instance để đọc layout cha
            var bySource = new Dictionary<Object, Object>();
            foreach (var t in instance.GetComponentsInChildren<Transform>(true))
            {
                Map(bySource, t.gameObject);
                foreach (var component in t.GetComponents<Component>())
                    if (component != null)
                        Map(bySource, component);
            }

            var instancePath = PathOf(root, instance.transform);
            foreach (var modification in modifications)
            {
                var isDefault = PrefabUtility.IsDefaultOverride(modification);
                if (isDefault && !includeDefault)
                    continue;
                bySource.TryGetValue(modification.target, out var target);
                var line = new StringBuilder();
                line.Append(IsNoise(target, modification.propertyPath) ? "~ " : "  ").Append(instancePath).Append(" | ");
                line.Append(target != null ? PathOf(root, TransformOf(target)) + ":" + target.GetType().Name : "?" + modification.target);
                line.Append('.').Append(modification.propertyPath).Append(" = ");
                line.Append(modification.objectReference != null ? modification.objectReference.name : modification.value);
                entries.Add(new Entry { Modification = modification, Instance = target, Line = line.ToString(), Default = isDefault });
            }
            return entries;
        }

        private static void Map(Dictionary<Object, Object> bySource, Object instanceObject)
        {
            var source = PrefabUtility.GetCorrespondingObjectFromSource(instanceObject);
            if (source != null)
                bySource[source] = instanceObject;
        }

        private static bool IsNoise(Object target, string propertyPath)
        {
            if (propertyPath == "m_TextStyleHashCode")
                return true;
            if (!(target is RectTransform rect))
                return false;

            var axis = propertyPath.EndsWith(".x") ? 0 : propertyPath.EndsWith(".y") ? 1 : -1;
            if (axis < 0)
                return false;
            var isSize = propertyPath.StartsWith("m_SizeDelta");
            var isPlacement = propertyPath.StartsWith("m_AnchoredPosition") || propertyPath.StartsWith("m_AnchorMin") ||
                              propertyPath.StartsWith("m_AnchorMax");

            // ContentSizeFitter trên chính object ghi cỡ theo trục không Unconstrained
            if (isSize && rect.TryGetComponent<ContentSizeFitter>(out var fitter) && fitter.enabled &&
                (axis == 0 ? fitter.horizontalFit : fitter.verticalFit) != ContentSizeFitter.FitMode.Unconstrained)
                return true;

            // LayoutGroup của cha ghi anchor và vị trí mọi con, ghi cỡ khi Grid hoặc bật childControl theo trục
            if (!(rect.parent != null && rect.parent.TryGetComponent<LayoutGroup>(out var group) && group.enabled))
                return false;
            if (rect.TryGetComponent<LayoutElement>(out var element) && element.ignoreLayout)
                return false;
            if (isPlacement)
                return true;
            if (!isSize)
                return false;
            return group switch
            {
                GridLayoutGroup => true,
                HorizontalOrVerticalLayoutGroup line => axis == 0 ? line.childControlWidth : line.childControlHeight,
                _ => false,
            };
        }

        internal static void ReadOnly(string prefabPath, Action<GameObject> read)
        {
            var root = PrefabUtility.LoadPrefabContents(prefabPath);
            try
            {
                read(root);
            }
            finally
            {
                PrefabUtility.UnloadPrefabContents(root);
            }
        }

        // Ngoài Play không có màn hình: canvas gốc, và khung kéo theo cha ở gốc prefab, có bề rộng 0.
        internal static void FillScreen(GameObject root, Vector2 screen)
        {
            foreach (Canvas canvas in root.GetComponentsInChildren<Canvas>(true).Where(canvas => canvas.isRootCanvas && canvas.renderMode != RenderMode.WorldSpace))
            {
                canvas.renderMode = RenderMode.WorldSpace;
                var rect = (RectTransform)canvas.transform;
                rect.localScale = Vector3.one;
                rect.sizeDelta = screen;
                LayoutRebuilder.ForceRebuildLayoutImmediate(rect);
            }

            if (root.transform is RectTransform frame && !root.TryGetComponent<Canvas>(out _))
            {
                frame.sizeDelta += Vector2.Scale(frame.anchorMax - frame.anchorMin, screen);
                frame.anchorMin = frame.anchorMax = new Vector2(0.5f, 0.5f);
                LayoutRebuilder.ForceRebuildLayoutImmediate(frame);
            }
        }

        private static void AppendIf(StringBuilder sb, string line, string filter)
        {
            if (filter == null || line.Contains(filter))
                sb.Append(line).Append('\n');
        }

        private static Transform TransformOf(Object target) =>
            target is Component component ? component.transform : ((GameObject)target).transform;

        internal static string PathOf(GameObject root, Transform t) =>
            t == root.transform ? root.name : AnimationUtility.CalculateTransformPath(t, root.transform);
    }

    /// <summary>Một chuỗi sau khi UniText co và ngắt dòng trong khung chữ của prefab.</summary>
    public readonly struct TextFitSample
    {
        public readonly string Text;

        /// <summary>Cỡ chữ vẽ ra chia cỡ author (cỡ tối đa khi autosize); 1 là không bị co.</summary>
        public readonly float Scale;

        /// <summary>Chữ từng dòng, để thấy từ bị ngắt giữa chừng. Dòng kết bằng U+00AD không được vẽ dấu gạch.</summary>
        public readonly string[] Lines;

        /// <summary>Chữ vẫn lớn hơn khung dù đã co.</summary>
        public readonly bool Overflows;

        /// <summary>Ký tự không font nào trong font stack có; rỗng là đủ.</summary>
        public readonly string Missing;

        /// <summary>Có dòng hết giữa hai chữ cái, không dấu gạch, không khoảng trắng: người đọc thấy một từ bị xé đôi.</summary>
        public readonly bool SplitsWord;

        public TextFitSample(string text, float scale, string[] lines, bool overflows, string missing, bool splitsWord = false)
        {
            Text = text;
            Scale = scale;
            Lines = lines;
            Overflows = overflows;
            Missing = missing;
            SplitsWord = splitsWord;
        }
    }
}
