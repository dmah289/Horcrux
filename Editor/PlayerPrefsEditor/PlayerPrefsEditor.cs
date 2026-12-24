using System;
using System.Collections.Generic;
using Horcrux.Editor.UI;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;

namespace Horcrux.Editor.PlayerPrefsEditor
{
    public class PlayerPrefsEditor : EditorWindow
    {
        private const float CompactBreakpointWidth = 600f;
        private const string UnsupportedPlatformMessage = "PlayerPrefs Editor is only supported on Windows.";
        private const string EmptyPrefsHint = "No PlayerPrefs found for this project.";
        private const string EmptyFilterHint = "No entries match the search filter.";

        private static StyleSheet _windowStyleSheet;

        private PlayerPrefsModel _model;
        private readonly Dictionary<string, RowView> _boundRows = new(32);
        private readonly List<string> _errorBuffer = new(8);

        // Chrome elements
        private Button _saveAllBtn;
        private Button _revertAllBtn;
        private Button _deleteAllBtn;
        private TextField _searchField;
        private ListView _listView;
        private VisualElement _emptyWrap;
        private Label _emptyHint;
        private Label _statusLabel;
        private Label _modifiedBadge;

        // Cached status bar values — avoid string allocation when unchanged
        // field private sống qua domain reload, element nó nói tới thì không
        [NonSerialized] private int _lastStatusTotal = -1;
        [NonSerialized] private int _lastStatusVisible = -1;
        [NonSerialized] private int _lastStatusModified = -1;
        [NonSerialized] private bool _lastStatusHasSearch;

        private bool _isCompact;
        [NonSerialized] private bool _uiBuilt;

        public PlayerPrefsModel Model => EnsureModel();

        [MenuItem("Horcrux/Player Prefs Editor")]
        public static void ShowWindow()
        {
            var window = GetWindow<PlayerPrefsEditor>();
            window.minSize = new Vector2(360f, 300f);
            window.titleContent = new GUIContent("Player Prefs Editor");
            window.Show();
        }

        /// <summary>
        /// Replaces the backing provider (primarily for EditMode tests using a mock provider
        /// without touching the OS Registry) and refreshes the UI if already built.
        /// </summary>
        public void SetProvider(IPlayerPrefsProvider provider)
        {
            EnsureModel().SetProvider(provider);
            if (_uiBuilt)
                RebuildView();
        }

        public void SetSearchFilter(string query)
        {
            if (_searchField != null)
            {
                _searchField.value = query ?? string.Empty;
                return;
            }

            if (EnsureModel().SetSearch(query) && _uiBuilt)
                SyncFilteredView();
        }

        #region Lifecycle

        private void OnEnable()
        {
            minSize = new Vector2(360f, 300f);
            EnsureModel();
            EditorApplication.playModeStateChanged += OnPlayModeChanged;

            if (_uiBuilt)
                RefreshFromSource();
        }

        private void OnDisable()
        {
            EditorApplication.playModeStateChanged -= OnPlayModeChanged;
            _boundRows.Clear();
        }

        private void OnFocus()
        {
            if (_uiBuilt)
                RefreshFromSource();
        }

        private void OnPlayModeChanged(PlayModeStateChange change)
        {
            if (_uiBuilt)
                RefreshFromSource();
        }

        private PlayerPrefsModel EnsureModel()
        {
            if (_model != null) return _model;

            IPlayerPrefsProvider defaultProvider =
#if UNITY_EDITOR_WIN
                new WindowsPlayerPrefsProvider();
#else
                null;
#endif
            _model = new PlayerPrefsModel(defaultProvider);
            return _model;
        }

        #endregion

        #region UI Construction

        private void CreateGUI()
        {
            EnsureModel();

            VisualElement root = rootVisualElement;
            root.Clear();
            _boundRows.Clear();

            HorcruxTheme.Apply(root, HorcruxAccent.Sky);
            if (_windowStyleSheet == null)
                _windowStyleSheet = HorcruxTheme.LoadRelativeStyleSheet("PlayerPrefsEditor.uss");
            if (_windowStyleSheet != null && !root.styleSheets.Contains(_windowStyleSheet))
                root.styleSheets.Add(_windowStyleSheet);

            root.RegisterCallback<GeometryChangedEvent>(OnRootGeometryChanged);

            if (!_model.HasProvider)
            {
                var unsupportedWrap = new VisualElement();
                unsupportedWrap.AddToClassList("ppe-unsupported-wrap");
                unsupportedWrap.Add(HorcruxControls.CreateNotice(UnsupportedPlatformMessage, warning: true));
                root.Add(unsupportedWrap);
                _uiBuilt = true;
                return;
            }

            BuildToolbar(root);
            BuildSearchBar(root);
            BuildTableCard(root);
            BuildStatusBar(root);

            _uiBuilt = true;
            UpdateCompactLayout(root.resolvedStyle.width > 0f ? root.resolvedStyle.width : position.width);
            RefreshFromSource();
        }

        private void RebuildView()
        {
            CreateGUI();
        }

        private void BuildToolbar(VisualElement root)
        {
            var toolbar = new VisualElement();
            toolbar.AddToClassList("hx-topbar");
            toolbar.AddToClassList("ppe-toolbar");

            var actions = new VisualElement();
            actions.AddToClassList("ppe-toolbar-actions");

            _saveAllBtn = HorcruxControls.CreatePillButton(
                "Save All",
                OnSaveAllClicked,
                primary: true,
                iconName: "d_SaveAs",
                tooltip: "Save all modified entries");
            _saveAllBtn.AddToClassList("ppe-toolbar-btn");
            actions.Add(_saveAllBtn);

            _revertAllBtn = HorcruxControls.CreatePillButton(
                "Revert All",
                OnRevertAllClicked,
                primary: false,
                iconName: "d_RotateTool",
                tooltip: "Revert all uncommitted changes");
            _revertAllBtn.AddToClassList("ppe-toolbar-btn");
            actions.Add(_revertAllBtn);

            _deleteAllBtn = HorcruxControls.CreatePillButton(
                "Delete All",
                OnDeleteAllClicked,
                primary: false,
                iconName: "d_TreeEditor.Trash",
                tooltip: "Delete all PlayerPrefs entries",
                danger: true);
            _deleteAllBtn.AddToClassList("ppe-toolbar-btn");
            actions.Add(_deleteAllBtn);

            toolbar.Add(actions);

            Button refreshBtn = HorcruxControls.CreatePillButton(
                "Refresh",
                RefreshFromSource,
                primary: false,
                iconName: "Refresh",
                tooltip: "Reload PlayerPrefs from storage");
            refreshBtn.AddToClassList("ppe-toolbar-refresh");
            toolbar.Add(refreshBtn);

            root.Add(toolbar);
        }

        private void BuildSearchBar(VisualElement root)
        {
            var wrap = new VisualElement();
            wrap.AddToClassList("ppe-search-wrap");

            (VisualElement container, TextField field) = HorcruxControls.CreateSearchField(
                "Search by key, value, or type...",
                OnSearchChanged);
            _searchField = field;
            if (!string.IsNullOrEmpty(_model.SearchQuery))
                _searchField.SetValueWithoutNotify(_model.SearchQuery);

            wrap.Add(container);
            root.Add(wrap);
        }

        private void BuildTableCard(VisualElement root)
        {
            var card = new VisualElement();
            card.AddToClassList("hx-card");
            card.AddToClassList("ppe-table-card");

            // Column headers (auto-hidden in compact mode)
            var header = new VisualElement();
            header.AddToClassList("ppe-header");

            var metaHeader = new VisualElement();
            metaHeader.AddToClassList("ppe-meta");

            var keyHeader = new Label("Key");
            keyHeader.AddToClassList("ppe-header__label");
            keyHeader.AddToClassList("ppe-col-key");
            metaHeader.Add(keyHeader);

            var typeHeader = new Label("Type");
            typeHeader.AddToClassList("ppe-header__label");
            typeHeader.AddToClassList("ppe-header__type");
            typeHeader.AddToClassList("ppe-col-type");
            metaHeader.Add(typeHeader);

            header.Add(metaHeader);

            var editHeader = new VisualElement();
            editHeader.AddToClassList("ppe-edit");

            var valueHeader = new Label("Value");
            valueHeader.AddToClassList("ppe-header__label");
            valueHeader.AddToClassList("ppe-col-value");
            editHeader.Add(valueHeader);

            var actionsHeader = new Label("Actions");
            actionsHeader.AddToClassList("ppe-header__label");
            actionsHeader.AddToClassList("ppe-header__actions");
            actionsHeader.AddToClassList("ppe-col-actions");
            editHeader.Add(actionsHeader);

            header.Add(editHeader);
            card.Add(header);

            // Virtualized ListView with dynamic row heights
            _listView = new ListView
            {
                itemsSource = _model.FilteredIndices,
                virtualizationMethod = CollectionVirtualizationMethod.DynamicHeight,
                selectionType = SelectionType.None,
                reorderable = false,
                makeItem = MakeRowElement,
                bindItem = BindRowElement,
                unbindItem = UnbindRowElement
            };
            _listView.AddToClassList("hx-scroll");
            _listView.AddToClassList("ppe-list");
            card.Add(_listView);

            // Empty state hint (shown when visible count == 0)
            _emptyWrap = new VisualElement();
            _emptyWrap.AddToClassList("ppe-empty-wrap");
            _emptyHint = HorcruxControls.CreateEmptyHint(EmptyPrefsHint);
            _emptyWrap.Add(_emptyHint);
            _emptyWrap.style.display = DisplayStyle.None;
            card.Add(_emptyWrap);

            root.Add(card);
        }

        private void BuildStatusBar(VisualElement root)
        {
            (VisualElement bar, Label label) = HorcruxControls.CreateStatusBar();
            _statusLabel = label;

            _modifiedBadge = HorcruxControls.CreateBadge(string.Empty);
            _modifiedBadge.AddToClassList("hx-badge--warning");
            _modifiedBadge.AddToClassList("ppe-status-modified");
            _modifiedBadge.style.display = DisplayStyle.None;
            bar.Add(_modifiedBadge);

            root.Add(bar);
        }

        private void OnRootGeometryChanged(GeometryChangedEvent evt)
        {
            UpdateCompactLayout(evt.newRect.width);
        }

        private void UpdateCompactLayout(float width)
        {
            if (width <= 0f) return;

            bool compact = width < CompactBreakpointWidth;
            if (compact == _isCompact && rootVisualElement.ClassListContains("ppe-compact") == compact)
                return;

            _isCompact = compact;
            rootVisualElement.EnableInClassList("ppe-compact", compact);
            _listView?.RefreshItems();
        }

        #endregion

        #region ListView Recycling & Binding

        private VisualElement MakeRowElement()
        {
            var rowView = new RowView(this);
            return rowView.Root;
        }

        private void BindRowElement(VisualElement element, int listIndex)
        {
            if (element.userData is not RowView rowView) return;
            if (listIndex < 0 || listIndex >= _model.FilteredIndices.Count) return;

            int entryIndex = _model.FilteredIndices[listIndex];
            PlayerPrefsEntry entry = _model.Entries[entryIndex];
            string displayValue = _model.GetDisplayValue(entryIndex, out bool isDirty);

            if (!string.IsNullOrEmpty(rowView.BoundKey) &&
                _boundRows.TryGetValue(rowView.BoundKey, out RowView existing) &&
                existing == rowView)
            {
                _boundRows.Remove(rowView.BoundKey);
            }

            rowView.Bind(entry, displayValue, isDirty, isAlt: (listIndex & 1) == 1);
            _boundRows[entry.Key] = rowView;
        }

        private void UnbindRowElement(VisualElement element, int listIndex)
        {
            if (element.userData is not RowView rowView) return;

            if (!string.IsNullOrEmpty(rowView.BoundKey) &&
                _boundRows.TryGetValue(rowView.BoundKey, out RowView existing) &&
                existing == rowView)
            {
                _boundRows.Remove(rowView.BoundKey);
            }

            rowView.Unbind();
        }

        #endregion

        #region Data & Interaction Handlers

        private void RefreshFromSource()
        {
            if (!_model.HasProvider) return;

            _model.Reload(markDirty: true);
            SyncFilteredView();
        }

        private void OnSearchChanged(string newQuery)
        {
            if (!_model.SetSearch(newQuery)) return;
            SyncFilteredView();
        }

        private void SyncFilteredView()
        {
            bool hasVisible = _model.VisibleCount > 0;
            if (_listView != null)
            {
                _listView.style.display = hasVisible ? DisplayStyle.Flex : DisplayStyle.None;
                _listView.RefreshItems();
            }

            if (_emptyWrap != null)
            {
                _emptyWrap.style.display = hasVisible ? DisplayStyle.None : DisplayStyle.Flex;
                if (!hasVisible && _emptyHint != null)
                    _emptyHint.text = _model.TotalCount == 0 ? EmptyPrefsHint : EmptyFilterHint;
            }

            SyncChromeState();
        }

        private void SyncChromeState()
        {
            bool hasModified = _model.ModifiedCount > 0;
            bool hasEntries = _model.TotalCount > 0;

            _saveAllBtn?.SetEnabled(hasModified);
            _revertAllBtn?.SetEnabled(hasModified);
            _deleteAllBtn?.SetEnabled(hasEntries);

            UpdateStatusBar();
        }

        private void UpdateStatusBar()
        {
            int total = _model.TotalCount;
            int visible = _model.VisibleCount;
            int modified = _model.ModifiedCount;
            bool hasSearch = _model.HasSearch;

            if (total == _lastStatusTotal && visible == _lastStatusVisible
                && modified == _lastStatusModified && hasSearch == _lastStatusHasSearch)
                return;

            _lastStatusTotal = total;
            _lastStatusVisible = visible;
            _lastStatusModified = modified;
            _lastStatusHasSearch = hasSearch;

            if (_statusLabel != null)
            {
                _statusLabel.text = hasSearch
                    ? $"{visible} / {total} entries"
                    : $"{total} entries";
            }

            if (_modifiedBadge != null)
            {
                if (modified > 0)
                {
                    _modifiedBadge.text = $"{modified} modified";
                    _modifiedBadge.style.display = DisplayStyle.Flex;
                }
                else
                {
                    _modifiedBadge.style.display = DisplayStyle.None;
                }
            }
        }

        private void OnRowValueEdited(RowView rowView, string newValue)
        {
            string key = rowView.BoundKey;
            if (string.IsNullOrEmpty(key)) return;

            bool isDirty = _model.SetEdit(key, newValue);
            rowView.ApplyDirtyState(isDirty);
            SyncChromeState();
        }

        private void OnRowJsonClicked(RowView rowView)
        {
            string key = rowView.BoundKey;
            if (string.IsNullOrEmpty(key)) return;

            int entryIndex = _model.FindEntryIndex(key);
            if (entryIndex < 0) return;

            string currentValue = _model.GetDisplayValue(entryIndex, out _);
            string capturedKey = key;

            JsonEditWindow.Open(capturedKey, currentValue, compact =>
            {
                bool isDirty = _model.SetEdit(capturedKey, compact);
                if (_boundRows.TryGetValue(capturedKey, out RowView boundRow))
                    boundRow.SyncValue(compact, isDirty);
                SyncChromeState();
            });
        }

        private void OnRowSaveClicked(RowView rowView)
        {
            string key = rowView.BoundKey;
            if (string.IsNullOrEmpty(key)) return;

            if (_model.TrySave(key, out string error))
                SyncFilteredView();
            else if (!string.IsNullOrEmpty(error))
                Debug.LogWarning(error);
        }

        private void OnRowRevertClicked(RowView rowView)
        {
            string key = rowView.BoundKey;
            if (string.IsNullOrEmpty(key)) return;

            int entryIndex = _model.FindEntryIndex(key);
            if (!_model.Revert(key) || entryIndex < 0) return;

            rowView.SyncValue(_model.Entries[entryIndex].ValueText, isDirty: false);
            SyncChromeState();
        }

        private void OnRowDeleteClicked(RowView rowView)
        {
            string key = rowView.BoundKey;
            if (string.IsNullOrEmpty(key)) return;

            if (_model.Delete(key))
                SyncFilteredView();
        }

        private void OnSaveAllClicked()
        {
            _errorBuffer.Clear();
            int savedCount = _model.SaveAll(_errorBuffer);

            for (int i = 0; i < _errorBuffer.Count; i++)
                Debug.LogWarning(_errorBuffer[i]);
            _errorBuffer.Clear();

            if (savedCount > 0)
                SyncFilteredView();
        }

        private void OnRevertAllClicked()
        {
            if (_model.ModifiedCount == 0) return;

            _model.RevertAll();
            foreach (var kvp in _boundRows)
            {
                int entryIndex = _model.FindEntryIndex(kvp.Key);
                if (entryIndex >= 0)
                    kvp.Value.SyncValue(_model.Entries[entryIndex].ValueText, isDirty: false);
            }

            SyncChromeState();
        }

        private void OnDeleteAllClicked()
        {
            int count = _model.TotalCount;
            if (count == 0) return;

            string message = _model.HasSearch
                ? $"This will delete ALL {count} entries, not just the filtered results.\nThis cannot be undone."
                : $"Delete all {count} entries? This cannot be undone.";

            if (!EditorUtility.DisplayDialog("Delete All PlayerPrefs", message, "Delete All", "Cancel"))
                return;

            _model.DeleteAll();
            SyncFilteredView();
        }

        #endregion

        #region Recycled Row View

        private sealed class RowView
        {
            public readonly VisualElement Root;
            private readonly Label _keyLabel;
            private readonly Label _typeBadge;
            private readonly TextField _valueField;
            private readonly Button _jsonBtn;
            private readonly Button _saveBtn;
            private readonly Button _revertBtn;

            private bool _isBinding;
            private PlayerPrefsValueType _boundType = PlayerPrefsValueType.Unknown;

            public string BoundKey { get; private set; }

            public RowView(PlayerPrefsEditor owner)
            {
                Root = new VisualElement { userData = this };
                Root.AddToClassList("ppe-row");

                // Meta track: Key + Type badge
                var meta = new VisualElement();
                meta.AddToClassList("ppe-meta");

                var keyWrap = new VisualElement();
                keyWrap.AddToClassList("ppe-col-key");
                _keyLabel = new Label();
                _keyLabel.AddToClassList("ppe-key-label");
                keyWrap.Add(_keyLabel);
                meta.Add(keyWrap);

                var typeWrap = new VisualElement();
                typeWrap.AddToClassList("ppe-col-type");
                _typeBadge = HorcruxControls.CreateBadge(string.Empty);
                _typeBadge.AddToClassList("ppe-type-badge");
                typeWrap.Add(_typeBadge);
                meta.Add(typeWrap);

                Root.Add(meta);

                // Edit track: Value (+ optional JSON button) + Save / Revert / Delete
                var edit = new VisualElement();
                edit.AddToClassList("ppe-edit");

                var valueWrap = new VisualElement();
                valueWrap.AddToClassList("ppe-col-value");

                _valueField = new TextField();
                _valueField.AddToClassList("hx-field");
                _valueField.AddToClassList("ppe-value-field");
                _valueField.RegisterValueChangedCallback(evt =>
                {
                    if (!_isBinding)
                        owner.OnRowValueEdited(this, evt.newValue);
                });
                valueWrap.Add(_valueField);

                _jsonBtn = HorcruxControls.CreateIconButton(
                    "d_UnityEditor.ConsoleWindow",
                    "{ }",
                    "Edit JSON",
                    () => owner.OnRowJsonClicked(this));
                _jsonBtn.AddToClassList("ppe-json-btn");
                _jsonBtn.style.display = DisplayStyle.None;
                valueWrap.Add(_jsonBtn);

                edit.Add(valueWrap);

                var actions = new VisualElement();
                actions.AddToClassList("ppe-col-actions");
                actions.AddToClassList("ppe-row-actions");

                _saveBtn = HorcruxControls.CreateIconButton(
                    "d_SaveAs",
                    "✓",
                    "Save",
                    () => owner.OnRowSaveClicked(this));
                actions.Add(_saveBtn);

                _revertBtn = HorcruxControls.CreateIconButton(
                    "d_RotateTool",
                    "↩",
                    "Revert",
                    () => owner.OnRowRevertClicked(this));
                actions.Add(_revertBtn);

                Button deleteBtn = HorcruxControls.CreateIconButton(
                    "d_TreeEditor.Trash",
                    "✕",
                    "Delete",
                    () => owner.OnRowDeleteClicked(this),
                    danger: true);
                actions.Add(deleteBtn);

                edit.Add(actions);
                Root.Add(edit);
            }

            public void Bind(in PlayerPrefsEntry entry, string displayValue, bool isDirty, bool isAlt)
            {
                _isBinding = true;
                BoundKey = entry.Key;

                Root.EnableInClassList("ppe-row--alt", isAlt);

                _keyLabel.text = entry.Key;
                _keyLabel.tooltip = entry.Key;

                ApplyTypeBadge(entry.ValueType, entry.AliasType);

                bool isString = entry.ValueType == PlayerPrefsValueType.String;
                if (_valueField.multiline != isString)
                {
                    _valueField.multiline = isString;
                    _valueField.verticalScrollerVisibility = isString ? ScrollerVisibility.Auto : ScrollerVisibility.Hidden;
                    _valueField.EnableInClassList("ppe-value-field--multiline", isString);
                }
                _valueField.SetValueWithoutNotify(displayValue);

                _jsonBtn.style.display = entry.IsJson ? DisplayStyle.Flex : DisplayStyle.None;

                ApplyDirtyState(isDirty);
                _isBinding = false;
            }

            public void Unbind()
            {
                BoundKey = null;
            }

            public void SyncValue(string value, bool isDirty)
            {
                _isBinding = true;
                _valueField.SetValueWithoutNotify(value ?? string.Empty);
                ApplyDirtyState(isDirty);
                _isBinding = false;
            }

            public void ApplyDirtyState(bool isDirty)
            {
                Root.EnableInClassList("ppe-row--dirty", isDirty);
                _saveBtn.SetEnabled(isDirty);
                _saveBtn.EnableInClassList("hx-icon-btn--active", isDirty);
                _revertBtn.SetEnabled(isDirty);
            }

            private void ApplyTypeBadge(PlayerPrefsValueType type, string alias)
            {
                _typeBadge.text = alias;
                if (_boundType == type) return;
                _boundType = type;

                _typeBadge.EnableInClassList("hx-badge--info", type == PlayerPrefsValueType.Int);
                _typeBadge.EnableInClassList("hx-badge--violet", type == PlayerPrefsValueType.Float);
                _typeBadge.EnableInClassList("hx-badge--success", type == PlayerPrefsValueType.String);
            }
        }

        #endregion
    }
}
