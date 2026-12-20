using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.Localization
{
    /// <summary>
    /// Check the translation sheet, read the findings and every cell about to change, import. The project adds a subclass with
    /// a menu item and its own <see cref="ALocalizationImportProject"/>.
    /// </summary>
    public abstract class ALocalizationImportWindow : EditorWindow
    {
        private static readonly GUIContent CheckLabel = new("Kiểm bảng gốc", "Đọc lại CSV gốc trong dự án");
        private static readonly GUIContent PickLabel = new("Chọn CSV khác…", "Bản đã sửa ở nơi khác, như Google Sheet: File › Download › Comma-separated values. Nhập thì nó thay CSV gốc");
        private static readonly GUIContent ImportLabel = new("Nhập", "Kiểm lại lần nữa rồi ghi file chữ, hằng số key và font");
        private static readonly GUIContent AddRowsLabel = new("Thêm dòng còn thiếu", "Ghi vào cuối CSV gốc các key game cần mà bảng chưa có. Chưa có CSV gốc thì tạo, đủ mọi dòng và dòng tiêu đề");
        private static readonly GUIContent ConfirmLabel = new("Bản dịch vẫn đúng", "Câu gốc mới không làm bản dịch này sai: thôi cảnh báo, không đổi chữ nào");
        private static readonly Color BlockingColor = new(1f, 0.4f, 0.35f);
        private static readonly Color WarningColor = new(1f, 0.8f, 0.35f);

        [SerializeField] private string csvPath = "";
        [SerializeField] private string status = "Chưa kiểm.";
        [SerializeField] private bool canImport;
        [SerializeField] private List<LocalizationIssue> issues = new();
        [SerializeField] private List<LocalizationTextChange> changes = new();
        [SerializeField] private Vector2 scroll;

        private GUIStyle _issueStyle;

        /// <summary>One label per entry, rebuilt when the lists change instead of on every repaint.</summary>
        private GUIContent[] _issueLabels;
        private GUIContent[] _changeLabels;
        private string _changeTitle;

        protected abstract ALocalizationImportProject CreateProject();

        private void OnEnable()
        {
            if (csvPath.Length == 0)
                csvPath = CreateProject().SheetPath;
        }

        private void OnGUI()
        {
            _issueStyle ??= new GUIStyle(EditorStyles.label) { wordWrap = true, richText = false };

            using (new EditorGUILayout.HorizontalScope())
            {
                // Each action opens a dialog or changes what is drawn, so the rest of this layout pass is dropped.
                if (GUILayout.Button(CheckLabel))
                {
                    csvPath = CreateProject().SheetPath;
                    Check();
                    GUIUtility.ExitGUI();
                }

                if (GUILayout.Button(PickLabel))
                {
                    Pick();
                    GUIUtility.ExitGUI();
                }

                using (new EditorGUI.DisabledScope(!canImport))
                {
                    if (GUILayout.Button(ImportLabel))
                    {
                        Import();
                        GUIUtility.ExitGUI();
                    }
                }

                if (GUILayout.Button(AddRowsLabel))
                {
                    AddMissingRows();
                    GUIUtility.ExitGUI();
                }
            }

            EditorGUILayout.LabelField("File", csvPath);
            EditorGUILayout.HelpBox(status, MessageType.None);

            scroll = EditorGUILayout.BeginScrollView(scroll);
            DrawIssues();
            DrawChanges();
            EditorGUILayout.EndScrollView();
        }

        private void DrawIssues()
        {
            Color normal = GUI.contentColor;
            _issueLabels ??= issues.Select(issue => new GUIContent((IsBlocking(issue) ? "CHẶN  " : "Cảnh báo  ") + issue)).ToArray();
            for (int i = 0; i < issues.Count; i++)
            {
                using (new EditorGUILayout.HorizontalScope())
                {
                    GUI.contentColor = IsBlocking(issues[i]) ? BlockingColor : WarningColor;
                    GUILayout.Label(_issueLabels[i], _issueStyle);
                    GUI.contentColor = normal;
                    if (issues[i].isOutdatedTranslation && GUILayout.Button(ConfirmLabel, GUILayout.ExpandWidth(false)))
                    {
                        Confirm(issues[i]);
                        GUIUtility.ExitGUI();
                    }
                }
            }
        }

        // A first import changes thousands of cells: one line each, and only the lines on screen are drawn.
        private void DrawChanges()
        {
            if (changes.Count == 0)
                return;

            _changeLabels ??= changes.Select(change => new GUIContent(change.ToString(), change.ToString())).ToArray();
            _changeTitle ??= $"{changes.Count} ô sẽ đổi, chữ đang có → chữ mới";
            EditorGUILayout.LabelField(_changeTitle, EditorStyles.boldLabel);

            float height = EditorGUIUtility.singleLineHeight;
            Rect all = GUILayoutUtility.GetRect(0f, height * changes.Count, GUILayout.ExpandWidth(true));
            int first = Mathf.Max(0, Mathf.FloorToInt((scroll.y - all.y) / height));
            int last = Mathf.Min(changes.Count - 1, Mathf.CeilToInt((scroll.y + position.height - all.y) / height));
            for (int i = first; i <= last; i++)
                GUI.Label(new Rect(all.x, all.y + i * height, all.width, height), _changeLabels[i]);
        }

        private void Pick()
        {
            string picked = EditorUtility.OpenFilePanel("Chọn CSV đã sửa", "", "csv");
            if (picked.Length == 0)
                return;

            csvPath = picked;
            Check();
        }

        private LocalizationImportPlan Check()
        {
            LocalizationImportPlan plan = LocalizationImport.CheckFile(csvPath, CreateProject());

            // Blocking findings first: they are what stops the import.
            issues = plan.Issues.All.OrderByDescending(issue => issue.severity).ToList();
            ShowChanges(plan.Changes);
            _issueLabels = null;
            canImport = !plan.Issues.HasBlocking && plan.ChangedPaths.Any();

            int blocking = issues.Count(IsBlocking);
            string counts = $"{blocking} lỗi chặn, {issues.Count - blocking} cảnh báo. ";
            status = counts + (blocking > 0 ? "Sửa bảng rồi kiểm lại; chưa file nào bị ghi."
                : !plan.ChangedPaths.Any() ? "File trong dự án đã khớp bảng, không có gì để nhập."
                : $"Sẽ ghi {FileNames(plan)}.");
            return plan;
        }

        // The CSV and the files it is compared with may have changed since the list was shown: what is about to be written must
        // be what was read, so a different list is shown again instead of imported.
        private void Import()
        {
            List<string> shown = changes.Select(change => change.ToString()).ToList();
            LocalizationImportPlan plan = Check();
            if (!canImport)
                return;

            if (!shown.SequenceEqual(plan.Changes.Select(change => change.ToString())))
            {
                status = "Bảng hoặc file trong dự án vừa đổi sau lần kiểm trước: xem lại danh sách rồi bấm Nhập. " + status;
                return;
            }

            LocalizationImport.Write(plan);
            csvPath = CreateProject().SheetPath;
            canImport = false;
            ShowChanges(new List<LocalizationTextChange>());
            status = $"Đã ghi {FileNames(plan)}. Còn {issues.Count} cảnh báo bên dưới.";
        }

        private void Confirm(LocalizationIssue shown)
        {
            LocalizationImportPlan plan = Check();
            if (!plan.Issues.All.Any(issue => issue.isOutdatedTranslation && issue.ToString() == shown.ToString()))
            {
                status = "Câu này vừa đổi sau lần kiểm trước: xem lại. " + status;
                return;
            }

            LocalizationImport.ConfirmTranslation(plan.Sheet, CreateProject(), shown.language, shown.key);
            Check();
        }

        private void AddMissingRows()
        {
            ALocalizationImportProject project = CreateProject();
            csvPath = project.SheetPath;
            bool isReadable = LocalizationImport.TryAddMissingRows(project, out int amount);
            Check();
            if (isReadable)
                status = (amount == 0 ? "Bảng đã đủ dòng. " : $"Đã thêm {amount} dòng vào cuối {csvPath}. ") + status;
        }

        private void ShowChanges(IReadOnlyList<LocalizationTextChange> shown)
        {
            changes = shown.ToList();
            _changeLabels = null;
            _changeTitle = null;
        }

        private static bool IsBlocking(LocalizationIssue issue) => issue.severity == LocalizationSeverity.Blocking;

        private static string FileNames(LocalizationImportPlan plan) => string.Join(", ", plan.ChangedPaths.Select(Path.GetFileName));
    }
}
