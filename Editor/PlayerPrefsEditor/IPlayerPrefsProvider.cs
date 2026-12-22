using System.Collections.Generic;

namespace Horcrux.Editor.PlayerPrefsEditor
{
    public interface IPlayerPrefsProvider
    {
        List<PlayerPrefsPair> PlayerPrefsPairs { get; }
        void MarkDirty();
        void SetInt(string key, int value);
        void SetFloat(string key, float value);
        void SetString(string key, string value);
        void DeleteKey(string key);
        void Save();
    }
}
