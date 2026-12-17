using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using Horcrux.Editor.Utilities;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.Localization
{
    /// <summary>
    /// Soát mọi ô key của bảng chữ trên asset: ô mang attribute chọn key, kể cả ô nằm trong struct, class, danh sách lồng nhau.
    /// Ô trống hay trỏ key không có trong bảng vào <see cref="Problems"/>.
    /// </summary>
    public sealed class LocKeyAudit
    {
        private const BindingFlags DeclaredFields = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly;

        private readonly Type _keyAttribute;
        private readonly Func<string, bool> _hasKey;
        private readonly Dictionary<Type, FieldInfo[]> _keyFields = new();
        private readonly List<string> _problems = new();

        /// <param name="keyAttribute">Attribute đánh dấu ô <c>string</c> (hay danh sách <c>string</c>) là key.</param>
        /// <param name="hasKey">Bảng chữ có key này không.</param>
        public LocKeyAudit(Type keyAttribute, Func<string, bool> hasKey)
        {
            _keyAttribute = keyAttribute;
            _hasKey = hasKey;
        }

        /// <summary>Số ô key đã đọc. Bằng 0 là chưa soát được gì, không phải là sạch.</summary>
        public int CheckedCount { get; private set; }

        /// <summary>Mỗi dòng một ô hỏng: asset, object, component, field và giá trị.</summary>
        public IReadOnlyList<string> Problems => _problems;

        public void CheckPrefabs(params string[] folders)
        {
            foreach (string path in Paths("t:Prefab", folders))
                CheckHierarchy(AssetDatabase.LoadAssetAtPath<GameObject>(path), path);
        }

        public void CheckConfigs(params string[] folders)
        {
            foreach (string path in Paths("t:ScriptableObject", folders))
            {
                // Lọc theo type trước khi nạp: nạp hàng nghìn asset nội dung chỉ để thấy không có key thì chậm.
                Type type = AssetDatabase.GetMainAssetTypeAtPath(path);
                if (type != null && KeyFieldsOf(type).Length > 0)
                    Check(AssetDatabase.LoadMainAssetAtPath(path), path);
            }
        }

        /// <summary>Mọi scene trong thư mục, không chỉ scene trong Build Settings: scene nạp qua Addressables không có ở đó.</summary>
        public void CheckScenes(params string[] folders)
        {
            foreach (string path in Paths("t:Scene", folders))
                SceneEdit.Read(path, scene =>
                {
                    foreach (GameObject root in scene.GetRootGameObjects())
                        CheckHierarchy(root, path);
                    return true;
                });
        }

        /// <param name="place">Chỗ của object, ghi trước tên field trong <see cref="Problems"/>.</param>
        public void Check(object owner, string place)
        {
            foreach (FieldInfo field in KeyFieldsOf(owner.GetType()))
                CheckValue(field.GetValue(owner), $"{place}.{field.Name}", field.IsDefined(_keyAttribute));
        }

        private void CheckValue(object value, string place, bool isKey)
        {
            if (value is string || value == null)
            {
                if (isKey)
                    CheckKey((string)value, place);
            }
            else if (value is IEnumerable items)
            {
                int i = 0;
                foreach (object item in items)
                    CheckValue(item, $"{place}[{i++}]", isKey);
            }
            else
                Check(value, place);
        }

        private void CheckKey(string key, string place)
        {
            CheckedCount++;
            if (string.IsNullOrEmpty(key) || !_hasKey(key))
                _problems.Add($"{place}: '{key}'");
        }

        private void CheckHierarchy(GameObject root, string path)
        {
            foreach (MonoBehaviour component in root.GetComponentsInChildren<MonoBehaviour>(true))
                if (component != null)
                    Check(component, $"{path} › {component.name} › {component.GetType().Name}");
        }

        private static IEnumerable<string> Paths(string filter, string[] folders) =>
            AssetDatabase.FindAssets(filter, folders).Select(AssetDatabase.GUIDToAssetPath).Distinct();

        /// <summary>Ô key của type, và ô chứa type có ô key bên trong.</summary>
        private FieldInfo[] KeyFieldsOf(Type type)
        {
            if (_keyFields.TryGetValue(type, out FieldInfo[] known))
                return known;

            _keyFields[type] = Array.Empty<FieldInfo>(); // chặn lặp vô hạn ở type chứa chính nó
            var fields = new List<FieldInfo>();
            for (Type level = type; level != null; level = level.BaseType)
                fields.AddRange(level.GetFields(DeclaredFields).Where(field => field.IsDefined(_keyAttribute) || HoldsKeys(field)));

            return _keyFields[type] = fields.ToArray();
        }

        private bool HoldsKeys(FieldInfo field)
        {
            if (!field.IsPublic && !field.IsDefined(typeof(SerializeField)) || field.IsDefined(typeof(NonSerializedAttribute)))
                return false;

            Type type = field.FieldType;
            if (type.IsArray)
                type = type.GetElementType();
            else if (type.IsGenericType && type.GetGenericTypeDefinition() == typeof(List<>))
                type = type.GetGenericArguments()[0];

            return type.IsSerializable && !type.IsPrimitive && !type.IsEnum && type != typeof(string) &&
                   !typeof(UnityEngine.Object).IsAssignableFrom(type) && KeyFieldsOf(type).Length > 0;
        }
    }
}
