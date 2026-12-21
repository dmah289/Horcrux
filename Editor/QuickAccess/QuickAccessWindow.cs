using System;
using System.Collections.Generic;
using System.IO;
using Horcrux.Editor.UI;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.QuickAccess
{
    public class QuickAccessWindow : EditorWindow
    {
        private const string EmptyGroupHint   = "Drop assets or folders here to pin.";
        private const string EmptyWindowHint  = "Click + Group to create your first shortcut group.";
        private const string MissingTooltip   = "Asset was deleted or moved outside the project.";

        private static readonly GUIContent NoBuildScenesItem = new("No scenes in Build Settings");
        private static StyleSheet _windowStyleSheet;

        // ──────────────── Build-scenes cache (shared across windows) ────────────────

        private static string[] _buildSceneNames  = Array.Empty<string>();
        private static string[] _buildScenePaths  = Array.Empty<string>();
        private static bool     _buildScenesDirty = true;

        // ──────────────── Per-instance state ────────────────

        private QuickAccessConfig _config;
        private Button            _playButton;
        private Label             _sceneDropdownLabel;
        private ScrollView        _scrollView;
        private VisualElement     _groupsContainer;

        private readonly List<VisualElement> _groupCards = new(8);
        private int  _hoveredGroup = -1;
        private int  _pendingFocusEditGroup = -1;
        private bool _uiBuilt;

        // ──────────────── Lifecycle ────────────────

        [MenuItem("Horcrux/Quick Access")]
        private static void ShowWindow()
        {
            var window = GetWindow<QuickAccessWindow>();
            window.titleContent = new GUIContent("Quick Access");
            window.Show();
        }

        private void OnEnable()
        {
            minSize = new Vector2(240f, 220f);
            _config = QuickAccessConfig.instance;
            _buildScenesDirty = true;
            _config.MarkAllNamesDirty();

            EditorBuildSettings.sceneListChanged += OnBuildScenesChanged;
            EditorApplication.projectChanged += OnProjectChanged;

            if (_uiBuilt)
            {
                RefreshHeaderControls();
                RebuildGroups();
            }
        }

        private void OnDisable()
        {
            EditorBuildSettings.sceneListChanged -= OnBuildScenesChanged;
            EditorApplication.projectChanged -= OnProjectChanged;
            ClearHover();
        }

        private void CreateGUI()
        {
            if (_config == null) _config = QuickAccessConfig.instance;

            VisualElement root = rootVisualElement;
            root.Clear();

            HorcruxTheme.Apply(root, HorcruxAccent.Amber);
            if (_windowStyleSheet == null)
                _windowStyleSheet = HorcruxTheme.LoadRelativeStyleSheet("QuickAccess.uss");
            if (_windowStyleSheet != null && !root.styleSheets.Contains(_windowStyleSheet))
                root.styleSheets.Add(_windowStyleSheet);

            BuildTopBar(root);
            BuildHeroPlayBar(root);
            BuildGroupsScrollView(root);

            _uiBuilt = true;
            EnsureSceneNames();
            RefreshHeaderControls();
            RebuildGroups();
        }

        private void OnBuildScenesChanged()
        {
            _buildScenesDirty = true;
            if (_uiBuilt)
            {
                EnsureSceneNames();
                RefreshHeaderControls();
            }
        }

        private void OnProjectChanged()
        {
            _config?.MarkAllNamesDirty();
            if (_uiBuilt)
                RebuildGroups();
        }

        // ──────────────── Chrome builders ────────────────

        private void BuildTopBar(VisualElement root)
        {
            var topBar = new VisualElement();
            topBar.AddToClassList("hx-topbar");

            Button addGroupBtn = HorcruxControls.CreatePillButton(
                "Group",
                OnAddGroupClicked,
                primary: false,
                iconName: "d_Toolbar Plus",
                tooltip: "Append a new group");
            topBar.Add(addGroupBtn);

            (Button sceneBtn, Label sceneLabel) = HorcruxControls.CreateDropdownPill(
                FormatSceneLabel(_config.loadingSceneName),
                ShowLoadingSceneMenu,
                tooltip: "Loading scene played by Play Game");
            sceneBtn.AddToClassList("qa-scene-pill");
            _sceneDropdownLabel = sceneLabel;
            topBar.Add(sceneBtn);

            root.Add(topBar);
        }

        private void BuildHeroPlayBar(VisualElement root)
        {
            var heroWrap = new VisualElement();
            heroWrap.AddToClassList("qa-hero-wrap");

            _playButton = HorcruxControls.CreatePillButton(
                "Play Game",
                PlayLoadingScene,
                primary: true,
                iconName: "d_PlayButton",
                tooltip: "Open the loading scene and enter Play mode");
            _playButton.AddToClassList("qa-play-btn");
            heroWrap.Add(_playButton);

            root.Add(heroWrap);
        }

        private void BuildGroupsScrollView(VisualElement root)
        {
            _scrollView = new ScrollView(ScrollViewMode.Vertical);
            _scrollView.AddToClassList("hx-scroll");

            _groupsContainer = new VisualElement();
            _scrollView.Add(_groupsContainer);

            _scrollView.RegisterCallback<DragUpdatedEvent>(OnDragUpdated);
            _scrollView.RegisterCallback<DragPerformEvent>(OnDragPerform);
            _scrollView.RegisterCallback<DragLeaveEvent>(OnDragLeave);
            _scrollView.RegisterCallback<DragExitedEvent>(OnDragExited);

            root.Add(_scrollView);
        }

        private void RefreshHeaderControls()
        {
            if (_sceneDropdownLabel != null)
                _sceneDropdownLabel.text = FormatSceneLabel(_config.loadingSceneName);
            if (_playButton != null)
                _playButton.SetEnabled(!string.IsNullOrEmpty(_config.loadingSceneName));
        }

        private static string FormatSceneLabel(string sceneName) =>
            string.IsNullOrEmpty(sceneName) ? "Scene: <none>" : "Scene: " + sceneName;

        // ──────────────── Scene-name cache ────────────────

        private static void EnsureSceneNames()
        {
            if (!_buildScenesDirty) return;

            EditorBuildSettingsScene[] scenes = EditorBuildSettings.scenes;
            int n = scenes.Length;
            if (_buildSceneNames.Length != n) _buildSceneNames = new string[n];
            if (_buildScenePaths.Length != n) _buildScenePaths = new string[n];

            for (int i = 0; i < n; i++)
            {
                string path = scenes[i].path;
                bool exists = !string.IsNullOrEmpty(path) && !string.IsNullOrEmpty(AssetDatabase.AssetPathToGUID(path));
                _buildScenePaths[i] = path;
                _buildSceneNames[i] = exists ? Path.GetFileNameWithoutExtension(path) : QuickAccessGroup.MissingLabel;
            }

            _buildScenesDirty = false;
        }

        private void ShowLoadingSceneMenu()
        {
            EnsureSceneNames();

            var menu = new GenericMenu();
            if (_buildSceneNames.Length == 0)
            {
                menu.AddDisabledItem(NoBuildScenesItem);
                menu.ShowAsContext();
                return;
            }

            string current = _config.loadingSceneName;
            for (int i = 0; i < _buildSceneNames.Length; i++)
            {
                string sceneName = _buildSceneNames[i];
                menu.AddItem(new GUIContent(sceneName), sceneName == current, OnSelectLoadingScene, sceneName);
            }
            menu.ShowAsContext();
        }

        private void OnSelectLoadingScene(object userData)
        {
            if (userData is not string sceneName) return;
            if (_config.loadingSceneName == sceneName) return;
            _config.loadingSceneName = sceneName;
            _config.Persist();
            RefreshHeaderControls();
        }

        // ──────────────── Groups & item cards ────────────────

        private void RebuildGroups()
        {
            if (_groupsContainer == null) return;

            _groupsContainer.Clear();
            _groupCards.Clear();
            _hoveredGroup = -1;

            List<QuickAccessGroup> groups = _config.groups;
            if (groups == null || groups.Count == 0)
            {
                _groupsContainer.Add(HorcruxControls.CreateEmptyHint(EmptyWindowHint));
                _pendingFocusEditGroup = -1;
                return;
            }

            int count = groups.Count;
            TextField fieldToFocus = null;

            for (int i = 0; i < count; i++)
            {
                VisualElement card = BuildGroupCard(i, count, groups[i], out TextField editField);
                _groupCards.Add(card);
                _groupsContainer.Add(card);

                if (i == _pendingFocusEditGroup && editField != null)
                    fieldToFocus = editField;
            }

            _pendingFocusEditGroup = -1;
            if (fieldToFocus != null)
            {
                fieldToFocus.schedule.Execute(() =>
                {
                    fieldToFocus.Focus();
                    fieldToFocus.SelectAll();
                });
            }
        }

        private VisualElement BuildGroupCard(int index, int groupCount, QuickAccessGroup group, out TextField editField)
        {
            editField = null;

            var card = new VisualElement();
            card.AddToClassList("hx-card");

            bool expanded = group.FoldoutExpanded;

            // Header row: [▾ Title (count)]  [Edit] [↑] [↓] [Trash]
            var header = new VisualElement();
            header.AddToClassList("qa-group-header");

            var toggle = new VisualElement();
            toggle.AddToClassList("qa-group-toggle");

            var chevron = new Label(expanded ? "▾" : "▸") { pickingMode = PickingMode.Ignore };
            chevron.AddToClassList("qa-chevron");
            if (expanded) chevron.AddToClassList("qa-chevron--open");
            toggle.Add(chevron);

            var titleLabel = new Label(group.DisplayTitle) { pickingMode = PickingMode.Ignore };
            titleLabel.AddToClassList("qa-group-title");
            toggle.Add(titleLabel);

            toggle.Add(HorcruxControls.CreateBadge(group.TotalItemCount.ToString()));
            toggle.RegisterCallback<ClickEvent>(_ =>
            {
                group.SetFoldoutExpanded(!group.FoldoutExpanded);
                RebuildGroups();
            });
            header.Add(toggle);

            var actions = new VisualElement();
            actions.AddToClassList("qa-group-actions");

            Button editBtn = HorcruxControls.CreateIconButton(
                null, "✎", "Toggle inline editor",
                () =>
                {
                    group.editExpanded = !group.editExpanded;
                    if (group.editExpanded) _pendingFocusEditGroup = index;
                    RebuildGroups();
                });
            if (group.editExpanded) editBtn.AddToClassList("hx-icon-btn--active");
            actions.Add(editBtn);

            Button upBtn = HorcruxControls.CreateIconButton(
                null, "↑", "Move group up",
                () =>
                {
                    _config.MoveGroup(index, -1);
                    RebuildGroups();
                });
            upBtn.SetEnabled(index > 0);
            actions.Add(upBtn);

            Button downBtn = HorcruxControls.CreateIconButton(
                null, "↓", "Move group down",
                () =>
                {
                    _config.MoveGroup(index, +1);
                    RebuildGroups();
                });
            downBtn.SetEnabled(index < groupCount - 1);
            actions.Add(downBtn);

            Button trashBtn = HorcruxControls.CreateIconButton(
                "d_TreeEditor.Trash", "✕", "Remove group",
                () => ConfirmRemoveGroup(index),
                danger: true);
            actions.Add(trashBtn);

            header.Add(actions);
            card.Add(header);

            // Inline title editor
            if (group.editExpanded)
            {
                var editWrap = new VisualElement();
                editWrap.AddToClassList("qa-edit-wrap");

                editField = HorcruxControls.CreateDelayedTextField(group.title, newTitle =>
                {
                    _config.RenameGroup(index, newTitle);
                    titleLabel.text = group.DisplayTitle;
                });
                editWrap.Add(editField);
                card.Add(editWrap);
            }

            // Pinned items body
            if (expanded)
                card.Add(BuildGroupBody(index, group));

            return card;
        }

        private VisualElement BuildGroupBody(int groupIndex, QuickAccessGroup group)
        {
            var body = new VisualElement();
            body.AddToClassList("qa-items");

            int totalRows = group.TotalItemCount;
            if (totalRows == 0)
            {
                body.Add(HorcruxControls.CreateEmptyHint(EmptyGroupHint));
                return body;
            }

            group.EnsureNamesCache();

            int assetCount = group.AssetCount;
            for (int i = 0; i < assetCount; i++)
                body.Add(BuildAssetRow(group.pinnedAssets[i], group.GetAssetName(i), groupIndex, i));

            int folderCount = group.FolderCount;
            for (int i = 0; i < folderCount; i++)
                body.Add(BuildFolderRow(group.pinnedFolders[i], group.GetFolderName(i), groupIndex, i));

            return body;
        }

        private VisualElement BuildAssetRow(Object asset, string displayName, int groupIndex, int assetIndex)
        {
            bool valid = asset != null;

            var row = new VisualElement();
            row.AddToClassList("hx-row");
            if (!valid) row.AddToClassList("qa-item-row--missing");

            VisualElement main = BuildItemMain(
                valid ? AssetPreview.GetMiniThumbnail(asset) : HorcruxTheme.LoadIcon("d_console.warnicon.sml"),
                valid ? displayName : QuickAccessGroup.MissingLabel,
                valid ? displayName : MissingTooltip,
                valid,
                () =>
                {
                    if (asset != null && AssetDatabase.OpenAsset(asset))
                        EditorApplication.ExecuteMenuItem("Window/General/Inspector");
                });
            row.Add(main);

            var actions = new VisualElement();
            actions.AddToClassList("qa-item-actions");

            Button pingBtn = HorcruxControls.CreateIconButton(
                "d_VisibilityOn", "◎", "Highlight in Project window",
                () =>
                {
                    if (asset != null) EditorGUIUtility.PingObject(asset);
                });
            pingBtn.SetEnabled(valid);
            actions.Add(pingBtn);

            Button removeBtn = HorcruxControls.CreateIconButton(
                null, "✕", "Remove",
                () =>
                {
                    _config.RemovePinnedAssetAt(groupIndex, assetIndex);
                    RebuildGroups();
                },
                danger: true);
            actions.Add(removeBtn);

            row.Add(actions);
            return row;
        }

        private VisualElement BuildFolderRow(Object folder, string displayName, int groupIndex, int folderIndex)
        {
            bool valid = folder != null;
            Texture icon = valid
                ? AssetPreview.GetMiniThumbnail(folder) ?? HorcruxTheme.LoadIcon("d_Folder Icon")
                : HorcruxTheme.LoadIcon("d_console.warnicon.sml");

            var row = new VisualElement();
            row.AddToClassList("hx-row");
            if (!valid) row.AddToClassList("qa-item-row--missing");

            VisualElement main = BuildItemMain(
                icon,
                valid ? displayName : QuickAccessGroup.MissingLabel,
                valid ? displayName : MissingTooltip,
                valid,
                () =>
                {
                    if (folder != null) EditorGUIUtility.PingObject(folder);
                });
            row.Add(main);

            var actions = new VisualElement();
            actions.AddToClassList("qa-item-actions");

            Button removeBtn = HorcruxControls.CreateIconButton(
                null, "✕", "Remove",
                () =>
                {
                    _config.RemovePinnedFolderAt(groupIndex, folderIndex);
                    RebuildGroups();
                },
                danger: true);
            actions.Add(removeBtn);

            row.Add(actions);
            return row;
        }

        private static VisualElement BuildItemMain(
            Texture iconTexture,
            string labelText,
            string tooltip,
            bool valid,
            Action onClick)
        {
            var main = new VisualElement { tooltip = tooltip ?? string.Empty };
            main.AddToClassList("qa-item-main");

            var tile = new VisualElement { pickingMode = PickingMode.Ignore };
            tile.AddToClassList("hx-icon-tile");

            if (iconTexture != null)
            {
                var img = new Image
                {
                    image = iconTexture,
                    scaleMode = ScaleMode.ScaleToFit,
                    pickingMode = PickingMode.Ignore
                };
                img.AddToClassList("hx-icon-tile__img");
                tile.Add(img);
            }
            main.Add(tile);

            var nameLabel = new Label(labelText) { pickingMode = PickingMode.Ignore };
            nameLabel.AddToClassList("qa-item-name");
            main.Add(nameLabel);

            if (valid)
                main.RegisterCallback<ClickEvent>(_ => onClick?.Invoke());
            else
                main.SetEnabled(false);

            return main;
        }

        // ──────────────── Actions ────────────────

        private void OnAddGroupClicked()
        {
            _config.AddGroup("New Group");
            _pendingFocusEditGroup = _config.groups.Count - 1;
            RebuildGroups();
        }

        private void ConfirmRemoveGroup(int index)
        {
            if (_config.groups == null || index < 0 || index >= _config.groups.Count) return;

            string title = _config.groups[index].title;
            if (!EditorUtility.DisplayDialog("Remove group",
                    $"Remove group '{title}'? This cannot be undone.", "Remove", "Cancel"))
                return;

            _config.RemoveGroup(index);
            RebuildGroups();
        }

        private void PlayLoadingScene()
        {
            EnsureSceneNames();
            string sceneName = _config.loadingSceneName;
            int idx = Array.IndexOf(_buildSceneNames, sceneName);
            if (idx < 0)
                throw new Exception($"Scene '{sceneName}' set in QuickAccessConfig is not in Build Settings.");

            EditorSceneManager.SaveScene(SceneManager.GetActiveScene());
            EditorSceneManager.OpenScene(_buildScenePaths[idx]);
            EditorApplication.isPlaying = true;
        }

        // ──────────────── Drag-and-drop (pin only) ────────────────

        private void OnDragUpdated(DragUpdatedEvent evt)
        {
            Object[] dragged = DragAndDrop.objectReferences;
            if (dragged == null || dragged.Length == 0) return;

            int targetGroup = FindGroupAt(evt.mousePosition);
            if (targetGroup < 0)
            {
                ClearHover();
                DragAndDrop.visualMode = DragAndDropVisualMode.Rejected;
                evt.StopPropagation();
                return;
            }

            UpdateHover(targetGroup);
            DragAndDrop.visualMode = DragAndDropVisualMode.Copy;
            evt.StopPropagation();
        }

        private void OnDragPerform(DragPerformEvent evt)
        {
            Object[] dragged = DragAndDrop.objectReferences;
            if (dragged == null || dragged.Length == 0) return;

            int targetGroup = FindGroupAt(evt.mousePosition);
            ClearHover();
            if (targetGroup < 0)
            {
                DragAndDrop.visualMode = DragAndDropVisualMode.Rejected;
                evt.StopPropagation();
                return;
            }

            DragAndDrop.AcceptDrag();
            _config.AddPinnedToGroup(targetGroup, dragged);
            RebuildGroups();
            evt.StopPropagation();
        }

        private void OnDragLeave(DragLeaveEvent evt) => ClearHover();
        private void OnDragExited(DragExitedEvent evt) => ClearHover();

        private int FindGroupAt(Vector2 panelPos)
        {
            for (int i = 0; i < _groupCards.Count; i++)
                if (_groupCards[i].worldBound.Contains(panelPos)) return i;
            return -1;
        }

        private void UpdateHover(int group)
        {
            if (_hoveredGroup == group) return;
            if (_hoveredGroup >= 0 && _hoveredGroup < _groupCards.Count)
                _groupCards[_hoveredGroup].RemoveFromClassList("hx-card--drop-hover");

            _hoveredGroup = group;
            if (_hoveredGroup >= 0 && _hoveredGroup < _groupCards.Count)
                _groupCards[_hoveredGroup].AddToClassList("hx-card--drop-hover");
        }

        private void ClearHover()
        {
            if (_hoveredGroup < 0) return;
            if (_hoveredGroup < _groupCards.Count)
                _groupCards[_hoveredGroup].RemoveFromClassList("hx-card--drop-hover");
            _hoveredGroup = -1;
        }
    }
}
