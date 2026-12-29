using System.IO;
using Horcrux.Editor.RemoteConfigDiff;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Tests
{
    public class RemoteConfigAssetReloadTests
    {
        private const string Folder = "Assets/HorcruxRemoteReloadTestTemp";
        private const string AssetPath = Folder + "/Reload.asset";

        private ReloadTestCollection _collection;

        [SetUp]
        public void SetUp()
        {
            Directory.CreateDirectory(Folder);
            AssetDatabase.Refresh();
            _collection = ScriptableObject.CreateInstance<ReloadTestCollection>();
            SetCount(_collection, 3);
            AssetDatabase.CreateAsset(_collection, AssetPath);
            AssetDatabase.SaveAssetIfDirty(_collection);
        }

        [TearDown]
        public void TearDown() => AssetDatabase.DeleteAsset(Folder);

        [Test]
        public void ClearStaleDirtyFlags_ContentSameAsDisk_ClearsFlag()
        {
            EditorUtility.SetDirty(_collection);

            RemoteConfigAssetReload.ClearStaleDirtyFlags();

            Assert.IsFalse(EditorUtility.IsDirty(_collection));
        }

        [Test]
        public void ClearStaleDirtyFlags_RealUnsavedEdit_KeepsFlagAndValue()
        {
            SetCount(_collection, 9);
            EditorUtility.SetDirty(_collection);

            RemoteConfigAssetReload.ClearStaleDirtyFlags();

            Assert.IsTrue(EditorUtility.IsDirty(_collection));
            StringAssert.Contains("\"value\":9", JsonUtility.ToJson(_collection));
        }

        private static void SetCount(ReloadTestCollection collection, int value) =>
            JsonUtility.FromJsonOverwrite(
                $"{{\"count\":{{\"firebaseKey\":\"k_count\",\"allowFetching\":true,\"value\":{value}}}}}", collection);
    }
}
