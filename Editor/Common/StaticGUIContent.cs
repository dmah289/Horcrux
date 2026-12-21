using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.Common
{
    public static class StaticGUIContent
    {
        // Icon-bearing content — lazy-init from EditorGUIUtility (icons require editor skin).
        public static GUIContent Refresh;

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

            Refresh = WithIcon("Refresh", "Refresh", "↻");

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
    }
}
