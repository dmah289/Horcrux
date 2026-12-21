using System;
using System.Collections.Generic;
using System.IO;
using Horcrux.Editor.Common;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.QuickAccess
{
    public class QuickAccessWindow : EditorWindow
    {
        // ──────────────── Layout constants ────────────────

        private const float HeaderHeight     = 20f;
        private const float RowHeight        = 20f;
        private const float RowSpacing       = 2f;
        private const float RowStep          = RowHeight + RowSpacing;
        private const float ControlGap       = 2f;
        private const float PingWidth        = 46f;
        private const float RemoveWidth      = 56f;
        private const float EditBtnWidth     = 40f;
        private const float MiniBtnWidth     = 24f;
        private const float ScrollWheelBoost = 20f;

        private static readonly GUILayoutOption[] ExpandWidth = { GUILayout.ExpandWidth(true) };
        private static readonly GUIContent NoBuildScenesItem  = new("No scenes in Build Settings");

        // ──────────────── Build-scenes cache (shared across windows) ────────────────

        private static string[] _buildSceneNames  = Array.Empty<string>();
        private static string[] _buildScenePaths  = Array.Empty<string>();
        private static bool     _buildScenesDirty = true;

        // ──────────────── Per-instance state ────────────────

        private QuickAccessConfig _config;
        private Vector2           _scroll;
        private float             _scrollViewHeight;
        private readonly List<Rect> _groupRects = new(8);
        private readonly GUIContent _itemLabel  = new();
        private int _hoveredGroup = -1;
        private int _pendingConfirmRemoveGroup = -1;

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
            _config = QuickAccessConfig.instance;
            _buildScenesDirty = true;
            _config.MarkAllNamesDirty();

            EditorBuildSettings.sceneListChanged += OnBuildScenesChanged;
            EditorApplication.projectChanged += OnProjectChanged;
        }

        private void OnDisable()
        {
            EditorBuildSettings.sceneListChanged -= OnBuildScenesChanged;
            EditorApplication.projectChanged -= OnProjectChanged;
            _hoveredGroup = -1;
        }

        private void OnBuildScenesChanged()
        {
            _buildScenesDirty = true;
            Repaint();
        }

        private void OnProjectChanged()
        {
            _config?.MarkAllNamesDirty();
            Repaint();
        }

        private void OnGUI()
        {
            StaticStyles.Ensure();
            StaticGUIContent.EnsureIcons();
            if (_config == null) _config = QuickAccessConfig.instance;
            EnsureSceneNames();

            Event evt = Event.current;
            EventType eventType = evt.type;

            if (eventType == EventType.Repaint)
                _groupRects.Clear();

            HandleScrollWheelBoost(evt);

            DrawToolbar();

            _scroll = GUILayout.BeginScrollView(_scroll);
            DrawPlaySection();
            DrawGroupsSection(eventType);
            HandleDragAndDrop(evt);
            GUILayout.EndScrollView();

            if (eventType == EventType.Repaint)
                _scrollViewHeight = GUILayoutUtility.GetLastRect().height;

            ProcessPendingRemoveDialog();
        }

        // ──────────────── Scene-name cache (for loading-scene picker) ────────────────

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

        // ──────────────── Toolbar ────────────────

        private void DrawToolbar()
        {
            EditorGUILayout.BeginHorizontal(EditorStyles.toolbar);

            if (GUILayout.Button(StaticGUIContent.AddGroup, EditorStyles.toolbarButton, StaticGUILayout.TbAddGroup))
            {
                _config.AddGroup("New Group");
                Repaint();
                GUIUtility.ExitGUI();
            }

            GUILayout.FlexibleSpace();

            GUIContent dropdownLabel = StaticGUIContent.LoadingButton(_config.loadingSceneName);
            if (EditorGUILayout.DropdownButton(dropdownLabel, FocusType.Keyboard, EditorStyles.toolbarDropDown, StaticGUILayout.TbScene))
                ShowLoadingSceneMenu();

            EditorGUILayout.EndHorizontal();
        }

        private void ShowLoadingSceneMenu()
        {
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
            Repaint();
        }

        // ──────────────── Top-level sections ────────────────

        private void DrawPlaySection()
        {
            GUILayout.Space(10);

            bool disabled = string.IsNullOrEmpty(_config.loadingSceneName);
            EditorGUI.BeginDisabledGroup(disabled);
            Color savedBg = GUI.backgroundColor;
            GUI.backgroundColor = StaticColor.PlayTintColor;
            if (GUILayout.Button(StaticGUIContent.PlayGame, StaticStyles.PlayButton, StaticGUILayout.PlayBtn))
                PlayLoadingScene();
            GUI.backgroundColor = savedBg;
            EditorGUI.EndDisabledGroup();

            GUILayout.Space(8);
        }

        private void DrawGroupsSection(EventType eventType)
        {
            List<QuickAccessGroup> groups = _config.groups;
            if (groups == null) return;

            int count = groups.Count;
            for (int i = 0; i < count; i++)
                DrawGroup(i, count, groups[i], eventType);
        }

        // ──────────────── Group rendering ────────────────

        private void DrawGroup(int index, int groupCount, QuickAccessGroup group, EventType eventType)
        {
            bool hovered = _hoveredGroup == index;
            Color savedBg = default;

            if (hovered)
            {
                savedBg = GUI.backgroundColor;
                GUI.backgroundColor = StaticColor.PinHoverColor;
            }

            EditorGUILayout.BeginVertical(StaticStyles.GroupBox);
            if (hovered) GUI.backgroundColor = savedBg;

            DrawGroupHeader(index, groupCount, group, eventType);
            if (group.editExpanded)    DrawGroupEditor(index, group);
            if (group.FoldoutExpanded) DrawGroupItems(index, group, eventType);

            EditorGUILayout.EndVertical();

            if (eventType == EventType.Repaint)
                _groupRects.Add(GUILayoutUtility.GetLastRect());
        }

        private void DrawGroupHeader(int index, int groupCount, QuickAccessGroup group, EventType eventType)
        {
            Rect row = EditorGUILayout.GetControlRect(false, HeaderHeight);
            if (eventType == EventType.Layout) return;

            // Slice fixed-width action buttons from right to left so foldout fills the rest.
            float xRight = row.xMax;

            xRight -= MiniBtnWidth;
            var trashRect = new Rect(xRight, row.y, MiniBtnWidth, row.height);

            xRight -= MiniBtnWidth + ControlGap;
            var downRect = new Rect(xRight, row.y, MiniBtnWidth, row.height);

            xRight -= MiniBtnWidth + ControlGap;
            var upRect = new Rect(xRight, row.y, MiniBtnWidth, row.height);

            xRight -= EditBtnWidth + ControlGap;
            var editRect = new Rect(xRight, row.y, EditBtnWidth, row.height);

            var foldoutRect = new Rect(row.x, row.y, Mathf.Max(0f, xRight - row.x - ControlGap), row.height);

            bool wasExpanded = group.FoldoutExpanded;
            bool nowExpanded = EditorGUI.Foldout(foldoutRect, wasExpanded, group.TitleContent, true, StaticStyles.GroupTitle);
            if (nowExpanded != wasExpanded)
            {
                group.SetFoldoutExpanded(nowExpanded);
                Repaint();
                GUIUtility.ExitGUI();
            }

            if (GUI.Button(editRect, StaticGUIContent.Edit, EditorStyles.miniButton))
            {
                group.editExpanded = !group.editExpanded;
                Repaint();
                GUIUtility.ExitGUI();
            }

            EditorGUI.BeginDisabledGroup(index == 0);
            bool moveUp = GUI.Button(upRect, StaticGUIContent.MoveUp, EditorStyles.miniButton);
            EditorGUI.EndDisabledGroup();
            if (moveUp)
            {
                _config.MoveGroup(index, -1);
                Repaint();
                GUIUtility.ExitGUI();
            }

            EditorGUI.BeginDisabledGroup(index >= groupCount - 1);
            bool moveDown = GUI.Button(downRect, StaticGUIContent.MoveDown, EditorStyles.miniButton);
            EditorGUI.EndDisabledGroup();
            if (moveDown)
            {
                _config.MoveGroup(index, +1);
                Repaint();
                GUIUtility.ExitGUI();
            }

            if (DangerButton(trashRect, StaticGUIContent.Trash, EditorStyles.miniButton))
            {
                _pendingConfirmRemoveGroup = index;
                Repaint();
            }
        }

        private void DrawGroupEditor(int index, QuickAccessGroup group)
        {
            EditorGUILayout.BeginVertical(EditorStyles.helpBox);

            float savedLabelWidth = EditorGUIUtility.labelWidth;
            EditorGUIUtility.labelWidth = 50f;

            EditorGUI.BeginChangeCheck();
            string newTitle = EditorGUILayout.DelayedTextField(StaticGUIContent.TitleField, group.title);
            if (EditorGUI.EndChangeCheck())
            {
                EditorGUIUtility.labelWidth = savedLabelWidth;
                EditorGUILayout.EndVertical();
                _config.RenameGroup(index, newTitle);
                Repaint();
                GUIUtility.ExitGUI();
            }

            EditorGUIUtility.labelWidth = savedLabelWidth;
            EditorGUILayout.EndVertical();
        }

        private void DrawGroupItems(int groupIndex, QuickAccessGroup group, EventType eventType)
        {
            int totalRows = group.TotalItemCount;
            if (totalRows == 0)
            {
                GUILayout.Label(StaticGUIContent.EmptyGroup, StaticStyles.DropHint);
                return;
            }

            float totalHeight = totalRows * RowStep - RowSpacing;
            Rect listRect = GUILayoutUtility.GetRect(0f, totalHeight, ExpandWidth);
            if (eventType == EventType.Layout) return;

            // Viewport culling in scroll-content coordinates.
            float viewHeight = _scrollViewHeight > 0f ? _scrollViewHeight : position.height;
            float visibleTop = _scroll.y - RowStep;
            float visibleBottom = _scroll.y + viewHeight + RowStep;
            if (listRect.yMax < visibleTop || listRect.y > visibleBottom) return;

            int firstRow = Mathf.Max(0, (int)((visibleTop - listRect.y) / RowStep));
            int lastRow  = Mathf.Min(totalRows - 1, (int)((visibleBottom - listRect.y) / RowStep));

            group.EnsureNamesCache();

            int assetCount = group.AssetCount;
            for (int row = firstRow; row <= lastRow; row++)
            {
                float y = listRect.y + row * RowStep;
                var rowRect = new Rect(listRect.x, y, listRect.width, RowHeight);

                if (row < assetCount)
                    DrawAssetRow(rowRect, group.pinnedAssets[row], group.GetAssetName(row), groupIndex, row);
                else
                {
                    int folderIdx = row - assetCount;
                    DrawFolderRow(rowRect, group.pinnedFolders[folderIdx], group.GetFolderName(folderIdx), groupIndex, folderIdx);
                }
            }
        }

        private void DrawAssetRow(Rect row, Object asset, string displayName, int groupIndex, int assetIndex)
        {
            bool valid = asset != null;

            var pingRect   = new Rect(row.x, row.y, PingWidth, row.height);
            var removeRect = new Rect(row.xMax - RemoveWidth, row.y, RemoveWidth, row.height);
            float nameX    = pingRect.xMax + ControlGap;
            var nameRect   = new Rect(nameX, row.y, Mathf.Max(0f, removeRect.x - nameX - ControlGap), row.height);

            if (!valid) EditorGUI.BeginDisabledGroup(true);
            if (GUI.Button(pingRect, StaticGUIContent.Ping) && valid)
                EditorGUIUtility.PingObject(asset);

            GUIContent label = valid ? SetItemLabel(displayName) : StaticGUIContent.MissingItem;
            if (GUI.Button(nameRect, label, StaticStyles.AssetButton) && valid && AssetDatabase.OpenAsset(asset))
                EditorApplication.ExecuteMenuItem("Window/General/Inspector");
            if (!valid) EditorGUI.EndDisabledGroup();

            if (DangerButton(removeRect, StaticGUIContent.Remove, GUI.skin.button))
            {
                _config.RemovePinnedAssetAt(groupIndex, assetIndex);
                Repaint();
                GUIUtility.ExitGUI();
            }
        }

        private void DrawFolderRow(Rect row, Object folder, string displayName, int groupIndex, int folderIndex)
        {
            bool valid = folder != null;

            var removeRect = new Rect(row.xMax - RemoveWidth, row.y, RemoveWidth, row.height);
            var nameRect   = new Rect(row.x, row.y, Mathf.Max(0f, removeRect.x - row.x - ControlGap), row.height);

            if (!valid) EditorGUI.BeginDisabledGroup(true);
            GUIContent label = valid ? SetItemLabel(displayName) : StaticGUIContent.MissingItem;
            if (GUI.Button(nameRect, label, StaticStyles.AssetButton) && valid)
                EditorGUIUtility.PingObject(folder);
            if (!valid) EditorGUI.EndDisabledGroup();

            if (DangerButton(removeRect, StaticGUIContent.Remove, GUI.skin.button))
            {
                _config.RemovePinnedFolderAt(groupIndex, folderIndex);
                Repaint();
                GUIUtility.ExitGUI();
            }
        }

        private GUIContent SetItemLabel(string text)
        {
            _itemLabel.text = text;
            return _itemLabel;
        }

        // ──────────────── Drag-drop (pin only) ────────────────

        private void HandleDragAndDrop(Event evt)
        {
            EventType et = evt.type;

            if (et == EventType.DragExited)
            {
                ClearHover();
                return;
            }
            if (et != EventType.DragUpdated && et != EventType.DragPerform) return;

            Object[] dragged = DragAndDrop.objectReferences;
            if (dragged.Length == 0) return;

            int targetGroup = FindGroupAt(evt.mousePosition);
            if (targetGroup < 0)
            {
                ClearHover();
                DragAndDrop.visualMode = DragAndDropVisualMode.Rejected;
                evt.Use();
                return;
            }

            UpdateHover(targetGroup);
            DragAndDrop.visualMode = DragAndDropVisualMode.Copy;

            if (et == EventType.DragPerform)
            {
                DragAndDrop.AcceptDrag();
                _config.AddPinnedToGroup(targetGroup, dragged);
                ClearHover();
                evt.Use();
                Repaint();
                GUIUtility.ExitGUI();
            }

            evt.Use();
        }

        private int FindGroupAt(Vector2 pos)
        {
            for (int i = 0; i < _groupRects.Count; i++)
                if (_groupRects[i].Contains(pos)) return i;
            return -1;
        }

        private void UpdateHover(int group)
        {
            if (_hoveredGroup == group) return;
            _hoveredGroup = group;
            Repaint();
        }

        private void ClearHover()
        {
            if (_hoveredGroup == -1) return;
            _hoveredGroup = -1;
            Repaint();
        }

        // ──────────────── Misc ────────────────

        private void HandleScrollWheelBoost(Event evt)
        {
            if (evt.type != EventType.ScrollWheel) return;
            _scroll += evt.delta * ScrollWheelBoost;
            evt.Use();
        }

        // Runs outside BeginScrollView/BeginVertical so opening the modal dialog never breaks IMGUI layout groups.
        private void ProcessPendingRemoveDialog()
        {
            if (_pendingConfirmRemoveGroup < 0) return;

            int index = _pendingConfirmRemoveGroup;
            _pendingConfirmRemoveGroup = -1;

            if (_config.groups == null || index >= _config.groups.Count) return;

            string title = _config.groups[index].title;
            if (EditorUtility.DisplayDialog("Remove group",
                    $"Remove group '{title}'? This cannot be undone.", "Remove", "Cancel"))
                _config.RemoveGroup(index);

            Repaint();
            GUIUtility.ExitGUI();
        }

        private void PlayLoadingScene()
        {
            string sceneName = _config.loadingSceneName;
            int idx = Array.IndexOf(_buildSceneNames, sceneName);
            if (idx < 0)
                throw new Exception($"Scene '{sceneName}' set in QuickAccessConfig is not in Build Settings.");

            EditorSceneManager.SaveScene(SceneManager.GetActiveScene());
            EditorSceneManager.OpenScene(_buildScenePaths[idx]);
            EditorApplication.isPlaying = true;
        }

        private static bool DangerButton(Rect rect, GUIContent content, GUIStyle style)
        {
            Color bg = GUI.backgroundColor;
            GUI.backgroundColor = StaticColor.DangerColor;
            bool clicked = GUI.Button(rect, content, style);
            GUI.backgroundColor = bg;
            return clicked;
        }
    }
}
