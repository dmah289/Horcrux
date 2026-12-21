using UnityEngine;

namespace Horcrux.Editor.Common
{
    public static class StaticGUILayout
    {
        public static readonly GUILayoutOption[] TbAddGroup    = { GUILayout.Width(100) };
        public static readonly GUILayoutOption[] TbScene       = { GUILayout.Width(180) };
        public static readonly GUILayoutOption[] Mini24        = { GUILayout.Width(24) };
        public static readonly GUILayoutOption[] PlayBtn       = { GUILayout.Height(32) };
        public static readonly GUILayoutOption[] ScanFullWidth = { GUILayout.ExpandWidth(true), GUILayout.Height(24) };
    }
}