using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Horcrux.Editor.BuildSize;
using Horcrux.Editor.Utilities;
using LightSide;
using TMPro;
using UnityEditor;
using UnityEditor.AddressableAssets;
using UnityEditor.AddressableAssets.Settings;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.Localization
{
    /// <summary>
    /// Kiểm kê mọi chữ nằm trong asset mà build mang theo, kể cả màn chưa từng mở: nhãn trên prefab, scene và ô chuỗi trong
    /// component, config. Chỉ đọc. Không thấy chữ ghép trong code và chữ vẽ trong ảnh.
    /// </summary>
    public static class TextInventory
    {
        private const string LabelHeader = "asset\tobject\tlabel\ttext\tshown\treferenced by\tcomponents\tfrom prefab";
        private const string FieldHeader = "asset\tobject\tscript\tfield\ttext";

        // Ô chuỗi của chính Unity và của AssetReference, không phải của script.
        private static readonly HashSet<string> EngineFields = new() { "m_Name", "m_EditorClassIdentifier", "m_SubObjectName", "m_SubObjectType" };

        /// <summary>Asset gốc của build: thứ Player luôn mang và mọi entry Addressables.</summary>
        public static IReadOnlyList<string> BuildRoots()
        {
            var entries = new List<AddressableAssetEntry>();
            AddressableAssetSettings settings = AddressableAssetSettingsDefaultObject.Settings;
            if (settings != null)
                settings.GetAllAssets(entries, true);

            return AssetBuildSize.PlayerRoots().Concat(entries.Select(entry => entry.AssetPath))
                .Where(path => !string.IsNullOrEmpty(path)).Distinct().ToArray();
        }

        /// <summary>
        /// Ghi <c>labels.tsv</c> (mọi nhãn) và <c>fields.tsv</c> (ô chuỗi có chữ cái) vào <paramref name="outputFolder"/>, trả một
        /// dòng đếm. Ô chuỗi chỉ lấy ở script nằm dưới <paramref name="scriptFolders"/>: ô của SDK và package không phải chữ của game.
        /// </summary>
        public static string Write(string outputFolder, IEnumerable<string> roots, params string[] scriptFolders)
        {
            var labels = new List<string>();
            var fields = new List<string>();
            string[] assets = AssetDatabase.GetDependencies(roots.ToArray(), true);
            Array.Sort(assets, StringComparer.Ordinal);

            foreach (string path in assets)
            {
                if (path.EndsWith(".unity", StringComparison.Ordinal))
                {
                    SceneEdit.Read(path, scene =>
                    {
                        ReadHierarchy(path, scene.GetRootGameObjects(), scriptFolders, labels, fields);
                        return true;
                    });
                }
                else if (path.EndsWith(".prefab", StringComparison.Ordinal))
                {
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
                    if (prefab != null)
                        ReadHierarchy(path, new[] { prefab }, scriptFolders, labels, fields);
                }
                else if (path.EndsWith(".asset", StringComparison.Ordinal))
                {
                    foreach (ScriptableObject config in AssetDatabase.LoadAllAssetsAtPath(path).OfType<ScriptableObject>())
                        ReadFields(path, config.name, config, MonoScript.FromScriptableObject(config), scriptFolders, fields);
                }
            }

            Directory.CreateDirectory(outputFolder);
            File.WriteAllLines(Path.Combine(outputFolder, "labels.tsv"), labels.Prepend(LabelHeader));
            File.WriteAllLines(Path.Combine(outputFolder, "fields.tsv"), fields.Prepend(FieldHeader));
            return $"{assets.Length} asset, {labels.Count} nhãn, {fields.Count} ô chuỗi → {outputFolder}";
        }

        private static void ReadHierarchy(string asset, GameObject[] roots, string[] scriptFolders, List<string> labels, List<string> fields)
        {
            Component[] components = roots.SelectMany(root => root.GetComponentsInChildren<Component>(true)).Where(component => component != null).ToArray();
            var users = new Dictionary<Object, List<string>>();

            foreach (MonoBehaviour behaviour in components.OfType<MonoBehaviour>())
            {
                CollectLabelUsers(behaviour, users);
                ReadFields(asset, PathOf(behaviour), behaviour, MonoScript.FromMonoBehaviour(behaviour), scriptFolders, fields);
            }

            foreach (Component component in components)
            {
                if (!TryGetText(component, out string text))
                    continue;

                Object source = PrefabUtility.GetCorrespondingObjectFromOriginalSource(component);
                string sourcePath = source != null ? AssetDatabase.GetAssetPath(source) : asset;
                labels.Add(string.Join("\t", asset, PathOf(component), component.GetType().Name, Escape(text),
                    IsShown((Behaviour)component) ? "on" : "off",
                    users.TryGetValue(component, out List<string> usedBy) ? string.Join(", ", usedBy) : "",
                    string.Join(", ", component.GetComponents<MonoBehaviour>().Where(other => other != null && other != component).Select(other => other.GetType().Name)),
                    sourcePath == asset ? "" : sourcePath));
            }
        }

        // Component giữ tham chiếu tới nhãn là nơi code có thể ghi đè chữ của nó.
        private static void CollectLabelUsers(MonoBehaviour behaviour, Dictionary<Object, List<string>> users)
        {
            using var serialized = new SerializedObject(behaviour);
            SerializedProperty property = serialized.GetIterator();
            while (property.Next(true))
            {
                if (property.propertyType != SerializedPropertyType.ObjectReference || property.objectReferenceValue is not Component label ||
                    label == behaviour || !TryGetText(label, out _))
                    continue;

                if (!users.TryGetValue(label, out List<string> usedBy))
                    users.Add(label, usedBy = new List<string>());
                usedBy.Add($"{behaviour.GetType().Name}.{property.propertyPath}");
            }
        }

        private static void ReadFields(string asset, string owner, Object target, MonoScript script, string[] scriptFolders, List<string> fields)
        {
            string scriptPath = AssetDatabase.GetAssetPath(script);
            if (!scriptFolders.Any(folder => scriptPath.StartsWith(folder.TrimEnd('/') + "/", StringComparison.Ordinal)))
                return;

            using var serialized = new SerializedObject(target);
            SerializedProperty property = serialized.GetIterator();
            while (property.Next(true))
            {
                if (property.propertyType == SerializedPropertyType.String && !EngineFields.Contains(property.name) &&
                    property.stringValue.Any(char.IsLetter) && !GUID.TryParse(property.stringValue, out _))
                    fields.Add(string.Join("\t", asset, owner, target.GetType().Name, property.propertyPath, Escape(property.stringValue)));
            }
        }

        private static bool TryGetText(Component component, out string text)
        {
            text = component switch
            {
                UniTextBase label => label.Text,
                TMP_Text label => label.text,
                Text label => label.text,
                _ => null,
            };
            return component is UniTextBase or TMP_Text or Text;
        }

        private static bool IsShown(Behaviour label)
        {
            bool shown = label.enabled;
            for (Transform node = label.transform; node != null; node = node.parent)
                shown &= node.gameObject.activeSelf;
            return shown;
        }

        private static string PathOf(Component component) => AnimationUtility.CalculateTransformPath(component.transform, null);

        private static string Escape(string text) =>
            (text ?? "").Replace("\\", "\\\\").Replace("\r", "").Replace("\n", "\\n").Replace("\t", "\\t");
    }
}
