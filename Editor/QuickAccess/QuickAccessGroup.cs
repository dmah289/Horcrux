using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.QuickAccess
{
    /// <summary>
    /// One pinned-shortcut group in the Quick Access window.
    /// Owns its serialized pinned lists and their non-serialized IMGUI display cache so every
    /// mutation invalidates the cache in one place.
    /// </summary>
    [Serializable]
    public class QuickAccessGroup
    {
        public const string UnnamedTitle = "unnamed";
        public const string MissingLabel = "<missing>";

        public string title;
        public List<Object> pinnedAssets;
        public List<Object> pinnedFolders;

        [NonSerialized] public bool editExpanded;

        [NonSerialized] private bool _foldoutExpanded;
        [NonSerialized] private bool _foldoutLoaded;
        [NonSerialized] private string _foldoutSessionKey;
        [NonSerialized] private string _foldoutKeyTitle;

        [NonSerialized] private GUIContent _titleContent;
        [NonSerialized] private string _titleContentCachedFor;

        [NonSerialized] private List<string> _pinnedAssetNames;
        [NonSerialized] private List<string> _pinnedFolderNames;
        [NonSerialized] private bool _namesCached;

        public bool FoldoutExpanded
        {
            get
            {
                if (!_foldoutLoaded)
                {
                    _foldoutExpanded = SessionState.GetBool(FoldoutSessionKey, false);
                    _foldoutLoaded = true;
                }
                return _foldoutExpanded;
            }
        }

        public string FoldoutSessionKey
        {
            get
            {
                if (_foldoutSessionKey == null || _foldoutKeyTitle != title)
                {
                    _foldoutKeyTitle = title;
                    _foldoutSessionKey = "QuickAccess_Foldout_" + (string.IsNullOrEmpty(title) ? UnnamedTitle : title);
                }
                return _foldoutSessionKey;
            }
        }

        public string DisplayTitle => string.IsNullOrEmpty(title) ? UnnamedTitle : title;

        public GUIContent TitleContent
        {
            get
            {
                string display = DisplayTitle;
                if (_titleContent == null)
                {
                    _titleContent = new GUIContent(display);
                    _titleContentCachedFor = display;
                }
                else if (_titleContentCachedFor != display)
                {
                    _titleContent.text = display;
                    _titleContentCachedFor = display;
                }
                return _titleContent;
            }
        }

        public int AssetCount => pinnedAssets != null ? pinnedAssets.Count : 0;
        public int FolderCount => pinnedFolders != null ? pinnedFolders.Count : 0;
        public int TotalItemCount => AssetCount + FolderCount;
        public bool HasAnyItems => TotalItemCount > 0;

        public void SetFoldoutExpanded(bool expanded)
        {
            if (_foldoutLoaded && _foldoutExpanded == expanded) return;
            _foldoutExpanded = expanded;
            _foldoutLoaded = true;
            SessionState.SetBool(FoldoutSessionKey, expanded);
        }

        public bool SetTitle(string newTitle)
        {
            if (title == newTitle) return false;

            bool wasExpanded = FoldoutExpanded;
            title = newTitle;
            // Carry over expanded state under the new session key so renaming does not collapse the group.
            SessionState.SetBool(FoldoutSessionKey, wasExpanded);
            return true;
        }

        public void MarkNamesDirty() => _namesCached = false;

        public void EnsureNamesCache()
        {
            int assetCount = AssetCount;
            int folderCount = FolderCount;
            if (_namesCached
                && (_pinnedAssetNames?.Count ?? 0) == assetCount
                && (_pinnedFolderNames?.Count ?? 0) == folderCount)
                return;

            RebuildNameList(pinnedAssets, ref _pinnedAssetNames);
            RebuildNameList(pinnedFolders, ref _pinnedFolderNames);
            _namesCached = true;
        }

        public string GetAssetName(int index)
        {
            EnsureNamesCache();
            return _pinnedAssetNames[index];
        }

        public string GetFolderName(int index)
        {
            EnsureNamesCache();
            return _pinnedFolderNames[index];
        }

        public bool TryAddPinned(Object item, bool isFolder)
        {
            if (item == null) return false;

            List<Object> bucket;
            if (isFolder)
            {
                pinnedFolders ??= new List<Object>();
                bucket = pinnedFolders;
            }
            else
            {
                pinnedAssets ??= new List<Object>();
                bucket = pinnedAssets;
            }

            if (bucket.Contains(item)) return false;
            bucket.Add(item);
            _namesCached = false;
            return true;
        }

        public bool RemovePinnedAssetAt(int index)
        {
            if (pinnedAssets == null || index < 0 || index >= pinnedAssets.Count) return false;
            pinnedAssets.RemoveAt(index);
            _namesCached = false;
            return true;
        }

        public bool RemovePinnedFolderAt(int index)
        {
            if (pinnedFolders == null || index < 0 || index >= pinnedFolders.Count) return false;
            pinnedFolders.RemoveAt(index);
            _namesCached = false;
            return true;
        }

        private static void RebuildNameList(List<Object> source, ref List<string> cache)
        {
            int count = source != null ? source.Count : 0;
            if (cache == null)
                cache = new List<string>(count);
            else
                cache.Clear();

            for (int i = 0; i < count; i++)
            {
                Object obj = source[i];
                cache.Add(obj != null ? obj.name : MissingLabel);
            }
        }
    }
}
