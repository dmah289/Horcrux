using System;
using System.Collections.Generic;
using System.Text;
using Microsoft.Win32;
using UnityEngine;

namespace Horcrux.Editor.PlayerPrefsEditor
{
    public class WindowsPlayerPrefsProvider : IPlayerPrefsProvider
    {
        private readonly List<PlayerPrefsPair> pairs = new(64);
        private string playerPrefsPath;
        private bool isDirty = true;

        private string PlayerPrefsPath
        {
            get
            {
                playerPrefsPath ??=
                    $@"Software\Unity\UnityEditor\{Application.companyName}\{Application.productName}";
                return playerPrefsPath;
            }
        }

        public List<PlayerPrefsPair> PlayerPrefsPairs
        {
            get
            {
                if (!isDirty) return pairs;
                isDirty = false;

                pairs.Clear();

                using RegistryKey registryKey = Registry.CurrentUser.OpenSubKey(PlayerPrefsPath);
                if (registryKey == null) return pairs;

                string[] valueNames = registryKey.GetValueNames();
                for (int i = 0; i < valueNames.Length; i++)
                {
                    string rawName = valueNames[i];
                    object rawValue = registryKey.GetValue(rawName);
                    if (rawValue == null) continue;

                    int idx = rawName.LastIndexOf('_');
                    string key = idx > 0 ? rawName.Substring(0, idx) : rawName;

                    object resolvedValue = ResolveValue(key, rawValue);
                    pairs.Add(new PlayerPrefsPair { Key = key, Value = resolvedValue });
                }

                return pairs;
            }
        }

        public void MarkDirty() => isDirty = true;

        public void SetInt(string key, int value) => PlayerPrefs.SetInt(key, value);

        public void SetFloat(string key, float value) => PlayerPrefs.SetFloat(key, value);

        public void SetString(string key, string value) => PlayerPrefs.SetString(key, value);

        public void DeleteKey(string key) => PlayerPrefs.DeleteKey(key);

        public void Save() => PlayerPrefs.Save();

        internal static object ResolveValue(string key, object rawValue)
        {
            // Unity stores floats in Windows Registry either as QWORD (long) or 32-bit-tagged DWORD (int).
            if (rawValue is long)
                return PlayerPrefs.GetFloat(key, 0f);

            if (rawValue is int)
            {
                if (PlayerPrefs.GetInt(key, -1) == -1 && PlayerPrefs.GetInt(key, 0) == 0)
                    return PlayerPrefs.GetFloat(key, 0f);
                return rawValue;
            }

            if (rawValue is byte[] bytes)
                return DecodeNullTerminatedUtf8(bytes);

            return rawValue;
        }

        public static string DecodeNullTerminatedUtf8(byte[] bytes)
        {
            if (bytes == null || bytes.Length == 0) return string.Empty;

            int len = bytes.Length;
            while (len > 0 && bytes[len - 1] == 0)
                len--;

            return len == 0 ? string.Empty : Encoding.UTF8.GetString(bytes, 0, len);
        }
    }
}
