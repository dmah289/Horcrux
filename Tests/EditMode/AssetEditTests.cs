using System;
using System.IO;
using Horcrux.Editor.Utilities;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Tests
{
    /// <summary>Sửa hàng loạt asset: lưu xuống đĩa đúng asset đổi, chạy lại thì không đổi gì, asset đang bẩn thì dừng trước khi sửa.</summary>
    public sealed class AssetEditTests
    {
        private const string Folder = "Assets/HorcruxAssetEditTestTemp";
        private static readonly string[] Folders = { Folder };

        [SetUp]
        public void SetUp() => AssetDatabase.CreateFolder("Assets", "HorcruxAssetEditTestTemp");

        [TearDown]
        public void TearDown() => AssetDatabase.DeleteAsset(Folder);

        // Đối chứng đã chạy: bỏ dòng SaveAssetIfDirty → đỏ ở phép đọc file trên đĩa.
        [Test]
        public void EditAll_SavesChangedAssets_SecondRunChangesNothing()
        {
            var a = CreateMaterial("a");
            var b = CreateMaterial("b");

            var first = AssetEdit.EditAll("t:Material", Folders, SetQueue3001);

            Assert.AreEqual(3001, a.renderQueue);
            StringAssert.Contains("m_CustomRenderQueue: 3001", File.ReadAllText(AssetDatabase.GetAssetPath(b)));
            StringAssert.DoesNotContain("không đổi", first);

            var second = AssetEdit.EditAll("t:Material", Folders, SetQueue3001);

            Assert.AreEqual(2, second.Split("không đổi").Length - 1, second);
        }

        // Đối chứng đã chạy: bỏ vòng kiểm IsDirty → đỏ vì edit đã chạy.
        [Test]
        public void EditAll_DirtyAsset_ThrowsBeforeAnyEdit()
        {
            CreateMaterial("a");
            var dirty = CreateMaterial("b");
            dirty.renderQueue = 2500;
            EditorUtility.SetDirty(dirty);
            int calls = 0;

            Assert.Throws<InvalidOperationException>(() => AssetEdit.EditAll("t:Material", Folders, so =>
            {
                calls++;
                return SetQueue3001(so);
            }));
            Assert.AreEqual(0, calls);
        }

        private static string SetQueue3001(SerializedObject so)
        {
            so.FindProperty("m_CustomRenderQueue").intValue = 3001;
            return "queue 3001";
        }

        private static Material CreateMaterial(string name)
        {
            var material = new Material(Shader.Find("Unlit/Color"));
            AssetDatabase.CreateAsset(material, Folder + "/" + name + ".mat");
            return material;
        }
    }
}
