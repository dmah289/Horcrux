using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.Common
{
    // GUIStyle init is deferred to first OnGUI because GUI.skin is not available before that.
    public static class StaticStyles
    {
        public static GUIStyle SectionTitle;
        public static GUIStyle AssetButton;     // left-aligned for readable names

        public static void Ensure()
        {
            if (SectionTitle != null) return;

            SectionTitle = new GUIStyle(EditorStyles.boldLabel)
            {
                fontSize = 13,
                margin = new RectOffset(2, 2, 6, 0),
            };

            AssetButton = new GUIStyle(GUI.skin.button)
            {
                alignment = TextAnchor.MiddleLeft,
                padding = new RectOffset(8, 4, 2, 2),
            };
        }
    }
}
