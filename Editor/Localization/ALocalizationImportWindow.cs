using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.Localization
{
    /// <summary>
    /// Pick a downloaded CSV, read the findings, import. The project adds a subclass with a menu item and its own
    /// <see cref="ALocalizationImportProject"/>.
    /// </summary>
    public abstract class ALocalizationImportWindow : EditorWindow
    {
        private static readonly GUIContent PickLabel = new("Chọn CSV…", "File tải từ Google Sheet: File › Download › Comma-separated values");
        private static readonly GUIContent CheckLabel = new("Kiểm lại", "Đọc lại đúng file đang chọn");
        private static readonly GUIContent ImportLabel = new("Nhập", "Kiểm lại lần nữa rồi ghi file chữ, hằng số key và font");
        private static readonly GUIContent CopyLabel = new("Chép dòng còn thiếu", "Đưa vào clipboard các dòng Sheet chưa có, để dán dưới dòng cuối của Sheet. Chưa chọn CSV thì chép đủ mọi dòng kèm dòng tiêu đề");
        private static readonly Color BlockingColor = new(1f, 0.4f, 0.35f);
        private static readonly Color WarningColor = new(1f, 0.8f, 0.35f);

        [SerializeField] private string csvPath = "";
        [SerializeField] private string status = "Chưa chọn file.";
        [SerializeField] private bool canImport;
        [SerializeField] private List<LocalizationIssue> issues = new();
        [SerializeField] private Vector2 scroll;

        private GUIStyle _issueStyle;

        /// <summary>One label per issue, rebuilt when the list changes instead of on every repaint.</summary>
        private GUIContent[] _issueLabels;

        protected abstract ALocalizationImportProject CreateProject();

        private void OnGUI()
        {
            _issueStyle ??= new GUIStyle(EditorStyles.label) { wordWrap = true, richText = false };

            using (new EditorGUILayout.HorizontalScope())
            {
                // Each action opens a dialog or changes what is drawn, so the rest of this layout pass is dropped.
                if (GUILayout.Button(PickLabel))
                {
                    Pick();
                    GUIUtility.ExitGUI();
                }

                using (new EditorGUI.DisabledScope(csvPath.Length == 0))
                {
                    if (GUILayout.Button(CheckLabel))
                    {
                        Check();
                        GUIUtility.ExitGUI();
                    }
                }

                using (new EditorGUI.DisabledScope(!canImport))
                {
                    if (GUILayout.Button(ImportLabel))
                    {
                        Import();
                        GUIUtility.ExitGUI();
                    }
                }

                if (GUILayout.Button(CopyLabel))
                {
                    CopyMissingRows();
                    GUIUtility.ExitGUI();
                }
            }

            EditorGUILayout.LabelField("File", csvPath);
            EditorGUILayout.HelpBox(status, MessageType.None);

            scroll = EditorGUILayout.BeginScrollView(scroll);
            Color normal = GUI.contentColor;
            _issueLabels ??= issues.Select(issue => new GUIContent((IsBlocking(issue) ? "CHẶN  " : "Cảnh báo  ") + issue)).ToArray();
            for (int i = 0; i < issues.Count; i++)
            {
                GUI.contentColor = IsBlocking(issues[i]) ? BlockingColor : WarningColor;
                GUILayout.Label(_issueLabels[i], _issueStyle);
            }

            GUI.contentColor = normal;
            EditorGUILayout.EndScrollView();
        }

        private void Pick()
        {
            string folder = csvPath.Length > 0 ? Path.GetDirectoryName(csvPath) : "";
            string picked = EditorUtility.OpenFilePanel("Chọn CSV đã tải từ Sheet", folder, "csv");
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
            _issueLabels = null;
            canImport = !plan.Issues.HasBlocking && plan.ChangedPaths.Any();

            int blocking = issues.Count(IsBlocking);
            string counts = $"{blocking} lỗi chặn, {issues.Count - blocking} cảnh báo. ";
            status = counts + (blocking > 0 ? "Sửa trên Sheet rồi tải lại; chưa file nào bị ghi."
                : !plan.ChangedPaths.Any() ? "File trong dự án đã khớp Sheet, không có gì để nhập."
                : $"Sẽ ghi {FileNames(plan)}.");
            return plan;
        }

        // The CSV and the files it is compared with may have changed since the list was shown, so check again right before writing.
        private void Import()
        {
            LocalizationImportPlan plan = Check();
            if (!canImport)
                return;

            LocalizationImport.Write(plan);
            canImport = false;
            status = $"Đã ghi {FileNames(plan)}. Còn {issues.Count} cảnh báo bên dưới.";
        }

        private void CopyMissingRows()
        {
            ALocalizationImportProject project = CreateProject();
            LocalizationSheet sheet = null;
            if (csvPath.Length > 0)
            {
                sheet = Check().Sheet;
                if (sheet == null)
                    return;
            }

            string rows = LocalizationImport.FormatMissingRows(sheet, project, out int amount);
            if (amount == 0)
            {
                status = "Sheet đã đủ dòng.";
                return;
            }

            EditorGUIUtility.systemCopyBuffer = rows;
            status = $"Đã chép {amount} dòng" + (sheet == null ? " kèm dòng tiêu đề, dán vào ô A1 của Sheet trống." : ", dán dưới dòng cuối của Sheet.");
        }

        private static bool IsBlocking(LocalizationIssue issue) => issue.severity == LocalizationSeverity.Blocking;

        private static string FileNames(LocalizationImportPlan plan) => string.Join(", ", plan.ChangedPaths.Select(Path.GetFileName));
    }
}
