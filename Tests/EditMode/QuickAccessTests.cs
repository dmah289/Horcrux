using System.Collections.Generic;
using Horcrux.Editor.QuickAccess;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Horcrux.Tests
{
    public class QuickAccessTests
    {
        private readonly List<Object> _created = new();

        [TearDown]
        public void TearDown()
        {
            for (int i = 0; i < _created.Count; i++)
            {
                if (_created[i] != null)
                    Object.DestroyImmediate(_created[i]);
            }
            _created.Clear();
        }

        private ScriptableObject CreateDummy(string name)
        {
            var obj = ScriptableObject.CreateInstance<ScriptableObject>();
            obj.name = name;
            _created.Add(obj);
            return obj;
        }

        [Test]
        public void TryAddPinned_SplitsAssetsAndFolders_AndDeduplicates()
        {
            var group = new QuickAccessGroup { title = "TestGroup" };
            var asset = CreateDummy("HeroConfig");
            var folder = CreateDummy("PrefabsFolder");

            Assert.IsTrue(group.TryAddPinned(asset, isFolder: false));
            Assert.IsFalse(group.TryAddPinned(asset, isFolder: false));
            Assert.IsTrue(group.TryAddPinned(folder, isFolder: true));
            Assert.IsFalse(group.TryAddPinned(folder, isFolder: true));
            Assert.IsFalse(group.TryAddPinned(null, isFolder: false));

            Assert.AreEqual(1, group.AssetCount);
            Assert.AreEqual(1, group.FolderCount);
            Assert.AreEqual(2, group.TotalItemCount);
            Assert.AreEqual("HeroConfig", group.GetAssetName(0));
            Assert.AreEqual("PrefabsFolder", group.GetFolderName(0));
        }

        [Test]
        public void MissingEntry_IsExposedAsMissingLabel_AndRemovableByIndex()
        {
            var group = new QuickAccessGroup { title = "MissingGroup" };
            var live = CreateDummy("LiveAsset");
            var doomed = CreateDummy("DeletedAsset");

            group.TryAddPinned(live, isFolder: false);
            group.TryAddPinned(doomed, isFolder: false);
            Object.DestroyImmediate(doomed);
            group.MarkNamesDirty();

            Assert.AreEqual(2, group.AssetCount);
            Assert.AreEqual("LiveAsset", group.GetAssetName(0));
            Assert.AreEqual(QuickAccessGroup.MissingLabel, group.GetAssetName(1));

            Assert.IsTrue(group.RemovePinnedAssetAt(1));
            Assert.AreEqual(1, group.AssetCount);
            Assert.AreEqual("LiveAsset", group.GetAssetName(0));
            Assert.IsFalse(group.RemovePinnedAssetAt(1));
            Assert.IsFalse(group.RemovePinnedAssetAt(-1));
        }

        [Test]
        public void MarkNamesDirty_RefreshesCachedAssetNameAfterRename()
        {
            var group = new QuickAccessGroup { title = "RenameCacheGroup" };
            var asset = CreateDummy("OldName");
            group.TryAddPinned(asset, isFolder: false);

            Assert.AreEqual("OldName", group.GetAssetName(0));

            asset.name = "NewName";
            // Still cached until dirty mark fires.
            Assert.AreEqual("OldName", group.GetAssetName(0));

            group.MarkNamesDirty();
            Assert.AreEqual("NewName", group.GetAssetName(0));
        }

        [Test]
        public void SetTitle_UpdatesTitleContent_AndPreservesFoldoutState()
        {
            string oldTitle = "__QA_Test_OldTitle__";
            string newTitle = "__QA_Test_NewTitle__";
            var group = new QuickAccessGroup { title = oldTitle };

            try
            {
                group.SetFoldoutExpanded(true);
                Assert.IsTrue(group.FoldoutExpanded);
                Assert.AreEqual(oldTitle, group.TitleContent.text);

                Assert.IsFalse(group.SetTitle(oldTitle));
                Assert.IsTrue(group.SetTitle(newTitle));

                Assert.AreEqual(newTitle, group.TitleContent.text);
                Assert.IsTrue(SessionState.GetBool(group.FoldoutSessionKey, false));
                Assert.IsTrue(group.FoldoutExpanded);
            }
            finally
            {
                SessionState.EraseBool("QuickAccess_Foldout_" + oldTitle);
                SessionState.EraseBool("QuickAccess_Foldout_" + newTitle);
            }
        }

        [Test]
        public void TitleContent_FallsBackToUnnamed_WhenTitleEmpty()
        {
            var group = new QuickAccessGroup { title = "" };
            Assert.AreEqual(QuickAccessGroup.UnnamedTitle, group.DisplayTitle);
            Assert.AreEqual(QuickAccessGroup.UnnamedTitle, group.TitleContent.text);
            Assert.AreEqual("QuickAccess_Foldout_" + QuickAccessGroup.UnnamedTitle, group.FoldoutSessionKey);
        }
    }
}
