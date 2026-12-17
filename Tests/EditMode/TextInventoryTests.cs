using System.IO;
using System.Linq;
using Horcrux.Editor.Localization;
using LightSide;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Tests
{
    /// <summary>Kiểm kê thấy cả nhãn đang tắt và nhãn ở prefab mà gốc chỉ kéo theo, kèm nơi giữ tham chiếu tới nhãn.</summary>
    public sealed class TextInventoryTests
    {
        private const string Folder = "Assets/HorcruxTextInventoryTestTemp";
        private const string OutputFolder = "Temp/HorcruxTextInventoryTest";

        [SetUp]
        public void SetUp() => AssetDatabase.CreateFolder("Assets", "HorcruxTextInventoryTestTemp");

        [TearDown]
        public void TearDown()
        {
            AssetDatabase.DeleteAsset(Folder);
            if (Directory.Exists(OutputFolder))
                Directory.Delete(OutputFolder, true);
        }

        // Đối chứng đã chạy: GetDependencies không đệ quy thì mất dòng của chính prefab gốc; mọi nhãn ghi "on" thì đỏ ở nhãn tắt.
        [Test]
        public void Write_ListsLabelsOfPulledPrefabs_HiddenOnesToo()
        {
            GameObject child = AssetDatabase.LoadAssetAtPath<GameObject>(Save(AddLabel(null, "child", "two\nlines\\"), "child"));
            var parent = new GameObject("parent", typeof(RectTransform));
            PrefabUtility.InstantiatePrefab(child, parent.transform);
            AddLabel(parent, "off", "hidden").SetActive(false);
            string root = Save(parent, "parent");

            TextInventory.Write(OutputFolder, new[] { root });

            string[][] rows = File.ReadAllLines(OutputFolder + "/labels.tsv").Skip(1).Select(line => line.Split('\t')).ToArray();
            CollectionAssert.AreEquivalent(new[]
            {
                "child.prefab|child|two\\nlines\\\\|on|",
                "parent.prefab|parent/child|two\\nlines\\\\|on|child.prefab",
                "parent.prefab|parent/off|hidden|off|",
            }, rows.Select(row => $"{Path.GetFileName(row[0])}|{row[1]}|{row[3]}|{row[4]}|{Path.GetFileName(row[7])}"));
        }

        [Test]
        public void Write_FieldsOnlyFromScriptsInTheGivenFolders()
        {
            var config = ScriptableObject.CreateInstance<TextInventorySample>();
            config.note = "Tap here";
            config.number = "42";
            config.guid = GUID.Generate().ToString();
            string path = Folder + "/config.asset";
            AssetDatabase.CreateAsset(config, path);
            string scriptFolder = Path.GetDirectoryName(AssetDatabase.GetAssetPath(MonoScript.FromScriptableObject(config))).Replace('\\', '/');

            TextInventory.Write(OutputFolder, new[] { path }, scriptFolder);
            string[] inside = File.ReadAllLines(OutputFolder + "/fields.tsv").Skip(1).ToArray();
            TextInventory.Write(OutputFolder, new[] { path }, "Assets/Elsewhere");
            string[] outside = File.ReadAllLines(OutputFolder + "/fields.tsv").Skip(1).ToArray();

            Assert.AreEqual(new[] { path + "\tconfig\tTextInventorySample\tnote\tTap here" }, inside);
            CollectionAssert.IsEmpty(outside);
        }

        private static string Save(GameObject go, string name)
        {
            string path = $"{Folder}/{name}.prefab";
            PrefabUtility.SaveAsPrefabAsset(go, path);
            Object.DestroyImmediate(go);
            return path;
        }

        private static GameObject AddLabel(GameObject parent, string name, string text)
        {
            var go = new GameObject(name, typeof(RectTransform));
            if (parent != null)
                go.transform.SetParent(parent.transform, false);
            go.AddComponent<UniText>().Text = text;
            return go;
        }
    }
}
