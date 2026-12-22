using System.Collections.Generic;
using UnityEditor;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.QuickAccess
{
    /// <summary>
    /// Persistent state for the Quick Access window. Editor-only — the asset lives under
    /// <c>ProjectSettings/</c> so Unity excludes it from player builds. All mutations go through
    /// methods here so the file is saved exactly once per logical change.
    /// </summary>
    [FilePath("ProjectSettings/manhnd_sdk_QuickAccessConfig.asset", FilePathAttribute.Location.ProjectFolder)]
    public class QuickAccessConfig : ScriptableSingleton<QuickAccessConfig>
    {
        public string loadingSceneName;
        public List<QuickAccessGroup> groups;

        private void OnEnable()
        {
            groups ??= new List<QuickAccessGroup>();
        }

        // ──────────────── Group lifecycle ────────────────

        public void AddGroup(string title)
        {
            groups ??= new List<QuickAccessGroup>();
            groups.Add(new QuickAccessGroup
            {
                title = title,
                editExpanded = true
            });
            Persist();
        }

        public void RemoveGroup(int index)
        {
            if (!IsValidGroupIndex(index)) return;
            groups.RemoveAt(index);
            Persist();
        }

        public void MoveGroup(int index, int delta)
        {
            int target = index + delta;
            if (!IsValidGroupIndex(index) || !IsValidGroupIndex(target)) return;
            (groups[index], groups[target]) = (groups[target], groups[index]);
            Persist();
        }

        public void RenameGroup(int index, string newTitle)
        {
            if (!TryGetGroup(index, out QuickAccessGroup group)) return;
            if (group.SetTitle(newTitle)) Persist();
        }

        // ──────────────── Pinned (per-group shortcuts) ────────────────

        public void AddPinnedToGroup(int groupIndex, IList<Object> items)
        {
            if (items == null || items.Count == 0) return;
            if (!TryGetGroup(groupIndex, out QuickAccessGroup group)) return;

            bool anyAdded = false;
            for (int i = 0; i < items.Count; i++)
            {
                Object item = items[i];
                if (item == null) continue;

                string path = AssetDatabase.GetAssetPath(item);
                if (string.IsNullOrEmpty(path)) continue;

                anyAdded |= group.TryAddPinned(item, AssetDatabase.IsValidFolder(path));
            }

            if (anyAdded) Persist();
        }

        public void RemovePinnedAssetAt(int groupIndex, int assetIndex)
        {
            if (!TryGetGroup(groupIndex, out QuickAccessGroup group)) return;
            if (group.RemovePinnedAssetAt(assetIndex)) Persist();
        }

        public void RemovePinnedFolderAt(int groupIndex, int folderIndex)
        {
            if (!TryGetGroup(groupIndex, out QuickAccessGroup group)) return;
            if (group.RemovePinnedFolderAt(folderIndex)) Persist();
        }

        public void MarkAllNamesDirty()
        {
            if (groups == null) return;
            for (int i = 0; i < groups.Count; i++)
                groups[i]?.MarkNamesDirty();
        }

        // ──────────────── Helpers ────────────────

        // Writes the singleton to its FilePath as text (yaml). Call after every logical mutation
        // so the file survives crashes — ScriptableSingleton has no AssetDatabase auto-save cycle.
        public void Persist() => Save(saveAsText: true);

        private bool IsValidGroupIndex(int index) =>
            groups != null && index >= 0 && index < groups.Count;

        private bool TryGetGroup(int index, out QuickAccessGroup group)
        {
            if (IsValidGroupIndex(index)) { group = groups[index]; return true; }
            group = null;
            return false;
        }
    }
}
