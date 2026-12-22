using System;
using System.Collections.Generic;
using System.Globalization;

namespace Horcrux.Editor.PlayerPrefsEditor
{
    public readonly struct PlayerPrefsEntry
    {
        public readonly string Key;
        public readonly object RawValue;
        public readonly PlayerPrefsValueType ValueType;
        public readonly string AliasType;
        public readonly string ValueText;
        public readonly bool IsJson;

        public PlayerPrefsEntry(PlayerPrefsPair pair)
        {
            Key = pair.Key ?? string.Empty;
            RawValue = pair.Value;
            ValueType = pair.ValueType;
            AliasType = pair.AliasType;
            ValueText = pair.FormatValue();
            IsJson = ValueType == PlayerPrefsValueType.String && JsonEditWindow.IsJsonLike(ValueText);
        }
    }

    /// <summary>
    /// Cached table state, search filter, dirty-edit tracking, and typed persistence over an
    /// <see cref="IPlayerPrefsProvider"/>. Pure C# with no Unity UI dependency so EditMode tests
    /// can exercise every operation via a mock provider without touching OS storage.
    /// </summary>
    public sealed class PlayerPrefsModel
    {
        private IPlayerPrefsProvider _provider;
        private readonly List<PlayerPrefsEntry> _entries = new(64);
        private readonly Dictionary<string, int> _keyToIndex = new(64);
        private readonly List<int> _filteredIndices = new(64);
        private readonly Dictionary<string, string> _dirtyValues = new(16);
        private readonly List<string> _tempKeys = new(16);
        private string _searchQuery = string.Empty;

        public PlayerPrefsModel(IPlayerPrefsProvider provider)
        {
            _provider = provider;
        }

        public bool HasProvider => _provider != null;
        public IReadOnlyList<PlayerPrefsEntry> Entries => _entries;
        public List<int> FilteredIndices => _filteredIndices;
        public int TotalCount => _entries.Count;
        public int VisibleCount => _filteredIndices.Count;
        public int ModifiedCount => _dirtyValues.Count;
        public string SearchQuery => _searchQuery;
        public bool HasSearch => _searchQuery.Length > 0;

        public void SetProvider(IPlayerPrefsProvider provider)
        {
            _provider = provider;
            _dirtyValues.Clear();
            Reload(markDirty: true);
        }

        public void Reload(bool markDirty = false)
        {
            _entries.Clear();
            _keyToIndex.Clear();

            if (_provider != null)
            {
                if (markDirty) _provider.MarkDirty();

                List<PlayerPrefsPair> pairs = _provider.PlayerPrefsPairs;
                if (pairs != null)
                {
                    int count = pairs.Count;
                    if (_entries.Capacity < count) _entries.Capacity = count;

                    for (int i = 0; i < count; i++)
                    {
                        var entry = new PlayerPrefsEntry(pairs[i]);
                        _keyToIndex[entry.Key] = _entries.Count;
                        _entries.Add(entry);
                    }
                }
            }

            PurgeStaleDirtyEntries();
            RebuildFilter();
        }

        public bool SetSearch(string query)
        {
            string normalized = query ?? string.Empty;
            if (string.Equals(_searchQuery, normalized, StringComparison.Ordinal))
                return false;

            _searchQuery = normalized;
            RebuildFilter();
            return true;
        }

        public int FindEntryIndex(string key) =>
            key != null && _keyToIndex.TryGetValue(key, out int index) ? index : -1;

        public bool IsDirty(string key) =>
            key != null && _dirtyValues.ContainsKey(key);

        public string GetDisplayValue(int entryIndex, out bool isDirty)
        {
            PlayerPrefsEntry entry = _entries[entryIndex];
            if (_dirtyValues.TryGetValue(entry.Key, out string dirtyValue))
            {
                isDirty = true;
                return dirtyValue;
            }

            isDirty = false;
            return entry.ValueText;
        }

        public bool SetEdit(string key, string newValue)
        {
            int index = FindEntryIndex(key);
            if (index < 0) return false;

            string candidate = newValue ?? string.Empty;
            if (string.Equals(candidate, _entries[index].ValueText, StringComparison.Ordinal))
            {
                _dirtyValues.Remove(key);
                return false;
            }

            _dirtyValues[key] = candidate;
            return true;
        }

        public bool Revert(string key) =>
            key != null && _dirtyValues.Remove(key);

        public void RevertAll() => _dirtyValues.Clear();

        public bool TrySave(string key, out string error)
        {
            error = null;
            if (_provider == null) return false;
            if (!_dirtyValues.TryGetValue(key, out string dirtyValue)) return false;

            int index = FindEntryIndex(key);
            if (index < 0)
            {
                _dirtyValues.Remove(key);
                return false;
            }

            if (!TryWriteEntry(_entries[index], dirtyValue, out error))
                return false;

            _dirtyValues.Remove(key);
            _provider.Save();
            Reload(markDirty: true);
            return true;
        }

        public int SaveAll(List<string> errors = null)
        {
            if (_provider == null || _dirtyValues.Count == 0) return 0;

            _tempKeys.Clear();
            foreach (var kvp in _dirtyValues)
            {
                int index = FindEntryIndex(kvp.Key);
                if (index < 0) continue;

                if (TryWriteEntry(_entries[index], kvp.Value, out string error))
                    _tempKeys.Add(kvp.Key);
                else if (error != null)
                    errors?.Add(error);
            }

            int savedCount = _tempKeys.Count;
            if (savedCount > 0)
            {
                for (int i = 0; i < savedCount; i++)
                    _dirtyValues.Remove(_tempKeys[i]);
                _tempKeys.Clear();

                _provider.Save();
                Reload(markDirty: true);
            }

            return savedCount;
        }

        public bool Delete(string key)
        {
            if (_provider == null || string.IsNullOrEmpty(key)) return false;

            _dirtyValues.Remove(key);
            _provider.DeleteKey(key);
            _provider.Save();
            Reload(markDirty: true);
            return true;
        }

        public int DeleteAll()
        {
            if (_provider == null || _entries.Count == 0) return 0;

            int count = _entries.Count;
            for (int i = 0; i < count; i++)
                _provider.DeleteKey(_entries[i].Key);

            _dirtyValues.Clear();
            _provider.Save();
            Reload(markDirty: true);
            return count;
        }

        private bool TryWriteEntry(in PlayerPrefsEntry entry, string newValue, out string error)
        {
            error = null;
            switch (entry.ValueType)
            {
                case PlayerPrefsValueType.Int:
                    if (int.TryParse(newValue, NumberStyles.Integer, CultureInfo.InvariantCulture, out int intVal))
                    {
                        _provider.SetInt(entry.Key, intVal);
                        return true;
                    }
                    error = $"[PlayerPrefsEditor] Cannot parse \"{newValue}\" as int for key \"{entry.Key}\"";
                    return false;

                case PlayerPrefsValueType.Float:
                    if (float.TryParse(newValue, NumberStyles.Float, CultureInfo.InvariantCulture, out float floatVal))
                    {
                        _provider.SetFloat(entry.Key, floatVal);
                        return true;
                    }
                    error = $"[PlayerPrefsEditor] Cannot parse \"{newValue}\" as float for key \"{entry.Key}\"";
                    return false;

                case PlayerPrefsValueType.String:
                    _provider.SetString(entry.Key, newValue);
                    return true;

                default:
                    error = $"[PlayerPrefsEditor] Unsupported value type for key \"{entry.Key}\"";
                    return false;
            }
        }

        private void RebuildFilter()
        {
            _filteredIndices.Clear();
            int count = _entries.Count;
            if (_filteredIndices.Capacity < count) _filteredIndices.Capacity = count;

            if (_searchQuery.Length == 0)
            {
                for (int i = 0; i < count; i++)
                    _filteredIndices.Add(i);
                return;
            }

            for (int i = 0; i < count; i++)
            {
                PlayerPrefsEntry entry = _entries[i];
                if (entry.Key.IndexOf(_searchQuery, StringComparison.OrdinalIgnoreCase) >= 0
                    || entry.ValueText.IndexOf(_searchQuery, StringComparison.OrdinalIgnoreCase) >= 0
                    || entry.AliasType.IndexOf(_searchQuery, StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    _filteredIndices.Add(i);
                }
            }
        }

        private void PurgeStaleDirtyEntries()
        {
            if (_dirtyValues.Count == 0) return;

            _tempKeys.Clear();
            foreach (string key in _dirtyValues.Keys)
            {
                if (!_keyToIndex.ContainsKey(key))
                    _tempKeys.Add(key);
            }

            for (int i = 0; i < _tempKeys.Count; i++)
                _dirtyValues.Remove(_tempKeys[i]);
            _tempKeys.Clear();
        }
    }
}
