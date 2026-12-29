using Horcrux.Runtime.Implementations.RemoteConfigSystem;
using UnityEditor;
using UnityEditorInternal;
using UnityEngine;

namespace Horcrux.Editor.RemoteConfigDiff
{
    /// <summary>Thoát Play thì nạp lại asset remote config từ đĩa: giá trị remote ghi vào bản trong bộ nhớ lúc chạy không sống sang Edit mode.</summary>
    [InitializeOnLoad]
    public static class RemoteConfigAssetReload
    {
        static RemoteConfigAssetReload() => EditorApplication.playModeStateChanged += OnPlayModeStateChanged;

        private static void OnPlayModeStateChanged(PlayModeStateChange change)
        {
            // Phải làm trước Play: vào Play rồi thì giá trị remote đã làm asset khác đĩa, không phân biệt được với sửa thật.
            if (change == PlayModeStateChange.ExitingEditMode)
                ClearStaleDirtyFlags();
            else if (change == PlayModeStateChange.EnteredEditMode)
                ReloadAll();
        }

        /// <summary>Bỏ cờ chưa lưu của collection có nội dung vẫn y hệt file trên đĩa; trả số asset đã bỏ cờ. Sửa thật thì giữ cờ.</summary>
        public static int ClearStaleDirtyFlags()
        {
            var cleared = 0;
            foreach (var collection in Resources.FindObjectsOfTypeAll<BaseRemoteConfigCollection>())
            {
                var path = AssetDatabase.GetAssetPath(collection);
                if (string.IsNullOrEmpty(path) || !EditorUtility.IsDirty(collection) || !MatchesDisk(collection, path)) continue;

                EditorUtility.ClearDirty(collection);
                cleared++;
            }

            return cleared;
        }

        /// <summary>Nạp lại mọi collection đang nằm trong bộ nhớ; trả số asset đã nạp lại. Asset có thay đổi chưa lưu thì giữ nguyên và cảnh báo.</summary>
        public static int ReloadAll()
        {
            var reloaded = 0;
            foreach (var collection in Resources.FindObjectsOfTypeAll<BaseRemoteConfigCollection>())
            {
                var path = AssetDatabase.GetAssetPath(collection);
                if (string.IsNullOrEmpty(path)) continue;

                // Nạp lại sẽ bỏ thay đổi developer chưa lưu: để họ quyết.
                if (EditorUtility.IsDirty(collection))
                {
                    Debug.LogWarning($"{path} có thay đổi chưa lưu nên không nạp lại sau Play: Value có thể đang là giá trị remote, " +
                                     "và lần lưu bất kỳ kế tiếp (kể cả lưu scene) ghi nó xuống đĩa. Soát diff trước khi commit.", collection);
                    continue;
                }

                Resources.UnloadAsset(collection);
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate);
                reloaded++;
            }

            return reloaded;
        }

        private static bool MatchesDisk(BaseRemoteConfigCollection collection, string path)
        {
            // Bản nạp riêng, không đụng bản AssetDatabase đang giữ.
            var onDisk = InternalEditorUtility.LoadSerializedFileAndForget(path);
            try
            {
                foreach (var copy in onDisk)
                    if (copy != null && copy.GetType() == collection.GetType() && copy.name == collection.name)
                        return EditorJsonUtility.ToJson(copy) == EditorJsonUtility.ToJson(collection);

                return false;
            }
            finally
            {
                foreach (var copy in onDisk)
                    if (copy != null) Object.DestroyImmediate(copy);
            }
        }
    }
}
