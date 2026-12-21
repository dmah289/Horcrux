using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.Common
{
    public static class StaticGUIContent
        {
            // Stable text — eager init.
            public static readonly GUIContent AddGroup       = new("Add Group", "Append a new group");
            public static readonly GUIContent Edit           = new("Edit", "Toggle inline editor");
            public static readonly GUIContent MoveUp         = new("▲", "Move group up");
            public static readonly GUIContent MoveDown       = new("▼", "Move group down");
            public static readonly GUIContent Ping           = new("Ping", "Highlight in Project window");
            public static readonly GUIContent Remove         = new("Remove");
            public static readonly GUIContent PlayGame       = new("▶ Play Game", "Open the loading scene and enter Play mode");
            public static readonly GUIContent TitleField     = new("Title");
            public static readonly GUIContent EmptyGroup     = new("Drop assets or folders here to pin.");
            public static readonly GUIContent MissingItem    = new("<missing>", "Asset was deleted or moved outside the project.");

            // Icon-bearing content — lazy-init from EditorGUIUtility (icons require editor skin).
            public static GUIContent Refresh;
            public static GUIContent Trash;     // group/header X

            // PlayerPrefs Editor — per-row icon buttons
            public static GUIContent PrefsSave;
            public static GUIContent PrefsRevert;
            public static GUIContent PrefsDelete;
            public static GUIContent PrefsJsonEdit;

            // PlayerPrefs Editor — toolbar buttons (icon + text)
            public static GUIContent PrefsSaveAll;
            public static GUIContent PrefsRevertAll;
            public static GUIContent PrefsDeleteAll;

            private static bool _iconsLoaded;

            public static void EnsureIcons()
            {
                if (_iconsLoaded) return;
                _iconsLoaded = true;

                Refresh    = WithIcon("Refresh",            "Refresh", "↻");
                Trash      = WithIcon("d_TreeEditor.Trash", "Remove",  "X");

                PrefsSave     = WithIcon("d_SaveAs",           "Save",      "💾");
                PrefsRevert   = WithIcon("d_RotateTool",       "Revert",    "↩");
                PrefsDelete   = WithIcon("d_TreeEditor.Trash", "Delete",    "✕");
                PrefsJsonEdit = WithIcon("d_UnityEditor.ConsoleWindow", "Edit JSON", "{ }");

                PrefsSaveAll   = WithIconAndText("d_SaveAs",           " Save All",   "Save all modified entries");
                PrefsRevertAll = WithIconAndText("d_RotateTool",       " Revert All", "Revert all changes");
                PrefsDeleteAll = WithIconAndText("d_TreeEditor.Trash", " Delete All", "Delete all entries");
            }

            private static GUIContent WithIcon(string iconName, string tooltip, string textFallback)
            {
                Texture image = EditorGUIUtility.IconContent(iconName)?.image;
                return image != null ? new GUIContent(image, tooltip) : new GUIContent(textFallback, tooltip);
            }

            private static GUIContent WithIconAndText(string iconName, string text, string tooltip)
            {
                Texture image = EditorGUIUtility.IconContent(iconName)?.image;
                return image != null ? new GUIContent(text, image, tooltip) : new GUIContent(text, tooltip);
            }

            // Dynamic label "Scene: <name>" with cached invalidation by current value.
            private static GUIContent _loadingButton;
            private static string     _loadingButtonCachedFor;

            public static GUIContent LoadingButton(string sceneName)
            {
                if (_loadingButton == null)
                    _loadingButton = new GUIContent { tooltip = "Loading scene played by Play Game" };

                if (_loadingButtonCachedFor != sceneName)
                {
                    _loadingButton.text = string.IsNullOrEmpty(sceneName) ? "Scene: <none>" : "Scene: " + sceneName;
                    _loadingButtonCachedFor = sceneName;
                }
                return _loadingButton;
            }
        }
}