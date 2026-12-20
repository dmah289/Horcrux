using System;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using LightSide;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.Localization
{
    /// <summary>Ô nào của một type là key của bảng chữ, và nhãn nào trên màn hiện câu của key đó.</summary>
    internal sealed class LocKeyFields
    {
        private const BindingFlags DeclaredFields = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly;

        private readonly Type _keyAttribute;
        private readonly Dictionary<Type, FieldInfo[]> _known = new();

        public LocKeyFields(Type keyAttribute) => _keyAttribute = keyAttribute;

        public static IEnumerable<string> Paths(string filter, string[] folders) =>
            AssetDatabase.FindAssets(filter, folders).Select(AssetDatabase.GUIDToAssetPath).Distinct();

        public bool IsKey(FieldInfo field) => field.IsDefined(_keyAttribute);

        /// <summary>Ô key của type, và ô chứa type có ô key bên trong.</summary>
        public FieldInfo[] Of(Type type)
        {
            if (_known.TryGetValue(type, out FieldInfo[] known))
                return known;

            _known[type] = Array.Empty<FieldInfo>(); // chặn lặp vô hạn ở type chứa chính nó
            return _known[type] = AllFields(type).Where(field => IsKey(field) || HoldsKeys(field)).ToArray();
        }

        /// <summary>
        /// Component có đúng một key và trỏ tới đúng một nhãn, hay không trỏ nhãn nào mà nằm trên nhãn. Ngoài hai dạng đó thì chỉ
        /// code biết câu nào hiện ở nhãn nào.
        /// </summary>
        public bool TryGetLabel(MonoBehaviour component, out string key, out UniTextBase label)
        {
            key = null;
            label = null;
            FieldInfo[] keys = Of(component.GetType());
            if (keys.Length != 1 || keys[0].FieldType != typeof(string))
                return false;

            UniTextBase[] labels = AllFields(component.GetType()).Where(field => typeof(UniTextBase).IsAssignableFrom(field.FieldType))
                .Select(field => (UniTextBase)field.GetValue(component)).Where(referenced => referenced != null).Distinct().ToArray();
            key = (string)keys[0].GetValue(component);
            label = labels.Length == 1 ? labels[0] : labels.Length == 0 ? component.GetComponent<UniTextBase>() : null;
            return label != null && !string.IsNullOrEmpty(key);
        }

        private static IEnumerable<FieldInfo> AllFields(Type type)
        {
            for (Type level = type; level != null; level = level.BaseType)
                foreach (FieldInfo field in level.GetFields(DeclaredFields))
                    yield return field;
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
                   !typeof(UnityEngine.Object).IsAssignableFrom(type) && Of(type).Length > 0;
        }
    }
}
