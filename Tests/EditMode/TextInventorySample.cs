using UnityEngine;

namespace Horcrux.Tests
{
    /// <summary>Config mẫu cho <see cref="TextInventoryTests"/>; file riêng vì Unity tìm script theo tên file.</summary>
    public sealed class TextInventorySample : ScriptableObject
    {
        public string note;
        public string number;
        public string guid;
    }
}
