using UnityEngine;

namespace Horcrux.Editor.Common
{
    public static class StaticColor
    {
        public static readonly Color DangerColor      = new(0.95f, 0.35f, 0.35f, 1f);
        public static readonly Color SeparatorColor   = new(0.5f, 0.5f, 0.5f, 0.3f);   // thin separator line
        public static readonly Color ScanBtnColor     = new(0.3f, 0.75f, 0.55f, 1f);   // scan button: calm green
        public static readonly Color ScopeActiveColor = new(0.35f, 0.65f, 0.95f, 1f);  // active scope toggle: soft blue
    }
}
