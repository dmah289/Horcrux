using System;
using System.Collections.Generic;
using System.Text;
using Horcrux.Editor.UI;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;

namespace Horcrux.Editor.PlayerPrefsEditor
{
    public class JsonEditWindow : EditorWindow
    {
        private const string InvalidJsonMessage = "Invalid JSON. Please check syntax before saving.";
        private const int StackBracketLimit = 64;

        private static JsonEditWindow _currentInstance;
        private static StyleSheet _windowStyleSheet;
        private static Font _monoFont;
        private static bool _monoFontTried;

        private string _key = string.Empty;
        private string _indentedJson = string.Empty;
        private Action<string> _onSave;
        private bool _jsonValid = true;
        [NonSerialized] private bool _uiBuilt; // field private sống qua domain reload, element nó nói tới thì không

        private Label _keyLabel;
        private Label _statusBadge;
        private TextField _editorField;
        private VisualElement _noticeWrap;
        private Button _saveBtn;

        public static void Open(string key, string compactJson, Action<string> onSave)
        {
            if (_currentInstance != null)
            {
                _currentInstance.Close();
                _currentInstance = null;
            }

            var window = CreateInstance<JsonEditWindow>();
            window.Initialize(key, compactJson, onSave);
            _currentInstance = window;
            window.ShowUtility();
        }

        private void Initialize(string key, string compactJson, Action<string> onSave)
        {
            _key = key ?? string.Empty;
            _indentedJson = IndentJson(compactJson ?? string.Empty);
            _onSave = onSave;
            _jsonValid = IsJsonLike(_indentedJson);

            titleContent = new GUIContent($"JSON — {_key}");
            minSize = new Vector2(420f, 320f);

            if (_uiBuilt)
                SyncUiFromState();
        }

        private void OnDestroy()
        {
            if (_currentInstance == this)
                _currentInstance = null;
        }

        private void CreateGUI()
        {
            VisualElement root = rootVisualElement;
            root.Clear();

            HorcruxTheme.Apply(root, HorcruxAccent.Sky);
            if (_windowStyleSheet == null)
                _windowStyleSheet = HorcruxTheme.LoadRelativeStyleSheet("PlayerPrefsEditor.uss");
            if (_windowStyleSheet != null && !root.styleSheets.Contains(_windowStyleSheet))
                root.styleSheets.Add(_windowStyleSheet);

            // Header: Key + validity pill
            var header = new VisualElement();
            header.AddToClassList("ppe-json-header");

            _keyLabel = new Label();
            _keyLabel.AddToClassList("ppe-json-key");
            header.Add(_keyLabel);

            _statusBadge = HorcruxControls.CreateBadge("Valid JSON");
            header.Add(_statusBadge);
            root.Add(header);

            // Multiline JSON editor inside a rounded card
            var bodyCard = new VisualElement();
            bodyCard.AddToClassList("hx-card");
            bodyCard.AddToClassList("ppe-json-body");

            _editorField = new TextField
            {
                multiline = true,
                verticalScrollerVisibility = ScrollerVisibility.Auto
            };
            _editorField.AddToClassList("hx-field");
            _editorField.AddToClassList("ppe-json-field");

            Font mono = GetMonoFont();
            if (mono != null)
                _editorField.style.unityFontDefinition = FontDefinition.FromFont(mono);

            _editorField.RegisterValueChangedCallback(evt =>
            {
                _indentedJson = evt.newValue ?? string.Empty;
                UpdateValidity(IsJsonLike(_indentedJson));
            });

            bodyCard.Add(_editorField);
            root.Add(bodyCard);

            // Warning banner (shown only when invalid)
            _noticeWrap = new VisualElement();
            _noticeWrap.AddToClassList("ppe-json-notice-wrap");
            _noticeWrap.Add(HorcruxControls.CreateNotice(InvalidJsonMessage, warning: true));
            root.Add(_noticeWrap);

            // Footer: Cancel + Save
            var footer = new VisualElement();
            footer.AddToClassList("ppe-json-footer");

            Button cancelBtn = HorcruxControls.CreatePillButton(
                "Cancel",
                Close,
                primary: false,
                tooltip: "Close without applying changes");
            cancelBtn.AddToClassList("ppe-json-footer-btn");
            footer.Add(cancelBtn);

            _saveBtn = HorcruxControls.CreatePillButton(
                "Save",
                OnSaveClicked,
                primary: true,
                iconName: "d_SaveAs",
                tooltip: "Minify JSON and apply to row (does not write Registry yet)");
            _saveBtn.AddToClassList("ppe-json-footer-btn");
            footer.Add(_saveBtn);

            root.Add(footer);

            _uiBuilt = true;
            SyncUiFromState();
        }

        private void SyncUiFromState()
        {
            if (_keyLabel != null)
            {
                _keyLabel.text = $"Key: {_key}";
                _keyLabel.tooltip = _key;
            }

            _editorField?.SetValueWithoutNotify(_indentedJson);
            UpdateValidity(_jsonValid);
        }

        private void UpdateValidity(bool valid)
        {
            _jsonValid = valid;

            if (_statusBadge != null)
            {
                _statusBadge.text = valid ? "Valid JSON" : "Invalid JSON";
                _statusBadge.EnableInClassList("hx-badge--success", valid);
                _statusBadge.EnableInClassList("hx-badge--warning", !valid);
            }

            if (_noticeWrap != null)
                _noticeWrap.style.display = valid ? DisplayStyle.None : DisplayStyle.Flex;

            _saveBtn?.SetEnabled(valid);
        }

        private void OnSaveClicked()
        {
            if (!_jsonValid) return;

            string compact = MinifyJson(_indentedJson);
            _onSave?.Invoke(compact);
            Close();
        }

        private static Font GetMonoFont()
        {
            if (!_monoFontTried)
            {
                _monoFontTried = true;
                _monoFont = Font.CreateDynamicFontFromOSFont("Consolas", 13);
            }
            return _monoFont;
        }

        // ──────────────── Zero-alloc JSON structure validation ────────────────

        /// <summary>
        /// Zero-allocation structural JSON check: verifies root <c>{}</c> or <c>[]</c>, matched bracket
        /// nesting, properly closed quoted strings and escapes, and no trailing non-whitespace tokens.
        /// </summary>
        public static bool IsJsonLike(string value)
        {
            if (string.IsNullOrEmpty(value)) return false;

            int len = value.Length;
            int i = 0;
            while (i < len && char.IsWhiteSpace(value[i])) i++;
            if (len - i < 2) return false;

            char first = value[i];
            if (first != '{' && first != '[') return false;

            Span<char> stack = stackalloc char[StackBracketLimit];
            Stack<char> overflow = null;
            int depth = 0;
            bool inString = false;

            for (; i < len; i++)
            {
                char c = value[i];
                if (inString)
                {
                    if (c == '\\')
                    {
                        i++;
                        if (i >= len) return false;
                        continue;
                    }
                    if (c == '"') inString = false;
                    continue;
                }

                if (c == '"')
                {
                    inString = true;
                    continue;
                }

                if (c == '{' || c == '[')
                {
                    char expectedClose = c == '{' ? '}' : ']';
                    if (depth < StackBracketLimit)
                    {
                        stack[depth++] = expectedClose;
                    }
                    else
                    {
                        overflow ??= new Stack<char>(16);
                        overflow.Push(expectedClose);
                        depth++;
                    }
                }
                else if (c == '}' || c == ']')
                {
                    if (depth == 0) return false;

                    char expectedClose;
                    if (depth > StackBracketLimit)
                    {
                        expectedClose = overflow.Pop();
                        depth--;
                    }
                    else
                    {
                        expectedClose = stack[--depth];
                    }

                    if (c != expectedClose) return false;

                    if (depth == 0)
                    {
                        for (int tail = i + 1; tail < len; tail++)
                        {
                            if (!char.IsWhiteSpace(value[tail])) return false;
                        }
                        return true;
                    }
                }
            }

            return !inString && depth == 0;
        }

        // ──────────────── JSON indent / minify ────────────────

        public static string IndentJson(string json)
        {
            if (string.IsNullOrEmpty(json)) return json;

            var sb = new StringBuilder(json.Length * 2);
            int depth = 0;
            bool inString = false;

            for (int i = 0; i < json.Length; i++)
            {
                char c = json[i];

                if (inString)
                {
                    sb.Append(c);
                    if (c == '\\')
                    {
                        i++;
                        if (i < json.Length) sb.Append(json[i]);
                        continue;
                    }
                    if (c == '"') inString = false;
                    continue;
                }

                switch (c)
                {
                    case '"':
                        inString = true;
                        sb.Append(c);
                        break;

                    case '{':
                    case '[':
                        sb.Append(c);
                        int closeIndex = FindEmptyPairCloseIndex(json, i);
                        if (closeIndex > i)
                        {
                            sb.Append(json[closeIndex]);
                            i = closeIndex;
                        }
                        else
                        {
                            depth++;
                            sb.Append('\n');
                            AppendIndent(sb, depth);
                        }
                        break;

                    case '}':
                    case ']':
                        if (depth > 0) depth--;
                        sb.Append('\n');
                        AppendIndent(sb, depth);
                        sb.Append(c);
                        break;

                    case ',':
                        sb.Append(c);
                        sb.Append('\n');
                        AppendIndent(sb, depth);
                        break;

                    case ':':
                        sb.Append(": ");
                        break;

                    default:
                        if (!char.IsWhiteSpace(c))
                            sb.Append(c);
                        break;
                }
            }

            return sb.ToString();
        }

        public static string MinifyJson(string json)
        {
            if (string.IsNullOrEmpty(json)) return json;

            var sb = new StringBuilder(json.Length);
            bool inString = false;

            for (int i = 0; i < json.Length; i++)
            {
                char c = json[i];

                if (inString)
                {
                    sb.Append(c);
                    if (c == '\\')
                    {
                        i++;
                        if (i < json.Length) sb.Append(json[i]);
                        continue;
                    }
                    if (c == '"') inString = false;
                    continue;
                }

                if (char.IsWhiteSpace(c)) continue;
                if (c == '"') inString = true;
                sb.Append(c);
            }

            return sb.ToString();
        }

        private static int FindEmptyPairCloseIndex(string json, int openIndex)
        {
            char close = json[openIndex] == '{' ? '}' : ']';
            for (int j = openIndex + 1; j < json.Length; j++)
            {
                if (char.IsWhiteSpace(json[j])) continue;
                return json[j] == close ? j : -1;
            }
            return -1;
        }

        private static void AppendIndent(StringBuilder sb, int depth)
        {
            for (int i = 0; i < depth; i++)
                sb.Append("    ");
        }
    }
}
