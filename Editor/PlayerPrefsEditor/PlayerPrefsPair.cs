using System.Globalization;
using UnityEngine;

namespace Horcrux.Editor.PlayerPrefsEditor
{
    public enum PlayerPrefsValueType
    {
        Unknown,
        Int,
        Float,
        String
    }

    public struct PlayerPrefsPair
    {
        private const string AliasInt = "int";
        private const string AliasFloat = "float";
        private const string AliasString = "string";

        public string Key;
        public object Value;

        public PlayerPrefsValueType ValueType =>
            Value switch
            {
                int => PlayerPrefsValueType.Int,
                float => PlayerPrefsValueType.Float,
                string => PlayerPrefsValueType.String,
                _ => PlayerPrefsValueType.Unknown
            };

        public Color TypeColor =>
            Value switch
            {
                int => Color.cyan,
                float => Color.magenta,
                string => Color.green,
                _ => Color.white
            };

        public string AliasType =>
            Value switch
            {
                int => AliasInt,
                float => AliasFloat,
                string => AliasString,
                _ => string.Empty
            };

        public string FormatValue() =>
            Value switch
            {
                string s => s,
                int i => i.ToString(CultureInfo.InvariantCulture),
                float f => f.ToString(CultureInfo.InvariantCulture),
                null => string.Empty,
                _ => Value.ToString() ?? string.Empty
            };
    }
}
