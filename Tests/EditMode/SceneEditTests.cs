using System.Collections;
using System.IO;
using Horcrux.Editor.Utilities;
using NUnit.Framework;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace Horcrux.Tests
{
    /// <summary>Sửa scene đang mở qua SceneEdit: lưu xong thì scene sạch, kể cả khi edit có ghi Undo.</summary>
    public sealed class SceneEditTests
    {
        private const string Folder = "Assets/HorcruxSceneEditTestTemp";
        private const string ScenePath = Folder + "/probe.unity";

        private Scene _scene;

        [SetUp]
        public void SetUp()
        {
            AssetDatabase.CreateFolder("Assets", "HorcruxSceneEditTestTemp");
            File.WriteAllText(ScenePath, "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n");
            AssetDatabase.ImportAsset(ScenePath);
            _scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Additive);
        }

        [TearDown]
        public void TearDown()
        {
            foreach (var root in _scene.GetRootGameObjects())
            {
                foreach (var component in root.GetComponents<Component>())
                    Undo.ClearUndo(component);
                Undo.ClearUndo(root);
            }
            EditorSceneManager.CloseScene(_scene, true);
            AssetDatabase.DeleteAsset(Folder);
        }

        // Đối chứng đã chạy: bỏ dòng FlushUndoRecordObjects trong SceneEdit.Edit → đỏ ở phép kiểm cuối.
        [UnityTest]
        public IEnumerator Edit_WithUndoRecord_SceneStaysCleanAfterSave()
        {
            SceneEdit.Edit(ScenePath, scene =>
            {
                var probe = new GameObject("probe");
                SceneManager.MoveGameObjectToScene(probe, scene);
                var box = probe.AddComponent<BoxCollider>();
                Undo.RecordObject(box, "probe");
                box.size = new Vector3(2f, 3f, 4f);
            });

            StringAssert.Contains("m_Size: {x: 2, y: 3, z: 4}", File.ReadAllText(ScenePath));

            // Unity ghi Undo ở cuối khung: lệch chỉ lộ sau khi khung trôi qua.
            yield return null;
            yield return null;
            Assert.IsFalse(_scene.isDirty, "scene bẩn lại sau khi lưu");
        }
    }
}
