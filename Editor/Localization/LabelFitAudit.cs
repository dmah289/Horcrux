using System;
using System.Collections.Generic;
using System.Linq;
using Horcrux.Editor.UIReskin;
using LightSide;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;

namespace Horcrux.Editor.Localization
{
    /// <summary>
    /// Đo câu của mọi ngôn ngữ trong khung của từng nhãn có key, so với câu gốc ở cùng khung, không cần Play. Đọc câu từ file chữ
    /// đã nhập; không lưu prefab, scene nào. Không thấy chữ do code đặt.
    /// </summary>
    public sealed class LabelFitAudit
    {
        private readonly LocKeyFields _fields;
        private readonly Dictionary<string, Dictionary<string, string>> _texts;
        private readonly string _fallback;
        private readonly Vector2 _screen;
        private readonly float _minRatio;
        private readonly List<string> _problems = new();
        private readonly List<string> _unmeasured = new();
        private readonly HashSet<string> _reported = new();

        /// <param name="keyAttribute">Attribute đánh dấu ô <c>string</c> là key.</param>
        /// <param name="screen">Cỡ canvas của màn hẹp nhất game hỗ trợ, cho khung kéo theo màn hình.</param>
        /// <param name="minRatio">Cỡ chữ nhỏ hơn câu gốc quá tỉ lệ này thì báo.</param>
        public LabelFitAudit(ALocalizationImportProject project, Type keyAttribute, Vector2 screen, float minRatio)
        {
            _fields = new LocKeyFields(keyAttribute);
            _texts = LocalizationAudit.TextsByLanguage(project);
            _fallback = project.FallbackCode;
            _screen = screen;
            _minRatio = minRatio;
        }

        /// <summary>Số nhãn đã đo. Bằng 0 là chưa đo được gì, không phải là đạt.</summary>
        public int MeasuredCount { get; private set; }

        /// <summary>
        /// <c>asset › nhãn · key · ngôn ngữ: chữ | size 61% | overflow | missing č</c>. Nhãn cùng tên, cùng key ra kết quả y hệt
        /// thì chỉ ghi chỗ gặp đầu tiên.
        /// </summary>
        public IReadOnlyList<string> Problems => _problems;

        /// <summary>Component có key mà không biết câu hiện ở nhãn nào: kiểm trong Play. Cùng tên, cùng type thì ghi một lần.</summary>
        public IReadOnlyList<string> Unmeasured => _unmeasured;

        public void CheckPrefabs(params string[] folders)
        {
            foreach (string path in LocKeyFields.Paths("t:Prefab", folders))
            {
                // Mở bản sửa được của prefab chậm, nên chỉ mở prefab có key.
                if (HasKeys(AssetDatabase.LoadAssetAtPath<GameObject>(path)))
                    PrefabAudit.ReadOnly(path, root => CheckHierarchy(root, path));
            }
        }

        /// <summary>Mọi scene trong thư mục, đọc bản trên đĩa: scene developer đang mở không bị đổi chữ.</summary>
        public void CheckScenes(params string[] folders)
        {
            foreach (string path in LocKeyFields.Paths("t:Scene", folders))
            {
                var scene = EditorSceneManager.OpenPreviewScene(path);
                try
                {
                    foreach (GameObject root in scene.GetRootGameObjects().Where(HasKeys))
                        CheckHierarchy(root, path);
                }
                finally
                {
                    EditorSceneManager.ClosePreviewScene(scene);
                }
            }
        }

        private bool HasKeys(GameObject root) => root.GetComponentsInChildren<MonoBehaviour>(true)
            .Any(component => component != null && _fields.Of(component.GetType()).Length > 0);

        private void CheckHierarchy(GameObject root, string path)
        {
            FillScreen(root);
            foreach (MonoBehaviour component in root.GetComponentsInChildren<MonoBehaviour>(true))
            {
                if (component == null || _fields.Of(component.GetType()).Length == 0)
                    continue;

                if (_fields.TryGetLabel(component, out string key, out UniTextBase label))
                    Measure(label, key, path);
                else if (_reported.Add($"{component.name} {component.GetType().Name}"))
                    _unmeasured.Add($"{path} › {component.name} › {component.GetType().Name}");
            }
        }

        private void Measure(UniTextBase label, string key, string path)
        {
            if (!_texts[_fallback].TryGetValue(key, out string sourceText))
                return; // key lạ là việc của LocKeyAudit

            MeasuredCount++;
            List<GameObject> hidden = Show(label);
            TextFitSample source = Fit(label, sourceText);
            foreach (var (language, texts) in _texts)
            {
                if (language == _fallback || !texts.TryGetValue(key, out string text))
                    continue;

                string problem = PrefabAudit.FitProblem(source, Fit(label, text), _minRatio);
                if (problem != null && _reported.Add($"{label.name} {key} {language} {problem}"))
                    _problems.Add($"{path} › {label.name} · {key} · {language}: {problem}");
            }
            foreach (GameObject shown in hidden)
                shown.SetActive(false);
        }

        // UniText chưa từng bật mà đang giữ đúng câu sắp gán thì gán là không làm gì, không có dữ liệu để đo; LayoutGroup cũng bỏ qua
        // object tắt. Tắt lại ngay sau khi đo: bật cả hai trạng thái của một màn thì layout xếp sai.
        private static List<GameObject> Show(UniTextBase label)
        {
            var hidden = new List<GameObject>();
            for (Transform node = label.transform; node != null; node = node.parent)
                if (!node.gameObject.activeSelf)
                {
                    node.gameObject.SetActive(true);
                    hidden.Add(node.gameObject);
                }
            label.enabled = true;
            return hidden;
        }

        // Khung do layout xếp thì rộng theo chữ: phải xếp lại trước khi đo.
        private static TextFitSample Fit(UniTextBase label, string text)
        {
            label.Text = text;
            Transform parent = label.transform.parent;
            if (label.TryGetComponent<ILayoutSelfController>(out _) || parent != null && parent.TryGetComponent<ILayoutGroup>(out _))
                LayoutRebuilder.ForceRebuildLayoutImmediate((RectTransform)(parent != null && parent is RectTransform ? parent : label.transform));
            return PrefabAudit.FitText(label, text);
        }

        // Ngoài Play không có màn hình: canvas gốc, và khung kéo theo cha ở gốc prefab, có bề rộng 0.
        private void FillScreen(GameObject root)
        {
            foreach (Canvas canvas in root.GetComponentsInChildren<Canvas>(true).Where(canvas => canvas.isRootCanvas && canvas.renderMode != RenderMode.WorldSpace))
            {
                canvas.renderMode = RenderMode.WorldSpace;
                var rect = (RectTransform)canvas.transform;
                rect.localScale = Vector3.one;
                rect.sizeDelta = _screen;
                LayoutRebuilder.ForceRebuildLayoutImmediate(rect);
            }

            if (root.transform is RectTransform frame && !root.TryGetComponent<Canvas>(out _))
            {
                frame.sizeDelta += Vector2.Scale(frame.anchorMax - frame.anchorMin, _screen);
                frame.anchorMin = frame.anchorMax = new Vector2(0.5f, 0.5f);
                LayoutRebuilder.ForceRebuildLayoutImmediate(frame);
            }
        }
    }
}
