using UnityEngine;

namespace Horcrux.Editor.Common
{
    public static class StaticGUILayout
    {
        public static readonly GUILayoutOption[] Mini24        = { GUILayout.Width(24) };
        public static readonly GUILayoutOption[] ScanFullWidth = { GUILayout.ExpandWidth(true), GUILayout.Height(24) };
    }
}
