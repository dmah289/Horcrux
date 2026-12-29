using Horcrux.Runtime.Implementations.RemoteConfigSystem;
using UnityEngine;

namespace Horcrux.Tests
{
    /// <summary>File riêng cùng tên class: asset ScriptableObject nạp lại từ đĩa cần MonoScript khớp tên.</summary>
    public sealed class ReloadTestCollection : BaseRemoteConfigCollection
    {
        [MarkedRemoteConfig, SerializeField] private RemoteConfig<int> count = new();
    }
}
