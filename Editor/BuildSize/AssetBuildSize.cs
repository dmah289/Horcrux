using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Pipeline;

namespace Horcrux.Editor.BuildSize
{
    /// <summary>Đo trong Editor, không cần build game: asset chiếm bao nhiêu byte khi vào bundle, và asset nào bị Player kéo theo.</summary>
    public static class AssetBuildSize
    {
        /// <summary>
        /// Mọi asset gốc Player luôn mang: scene bật trong Build Settings, thư mục Resources, Preloaded Assets. Thứ chúng trỏ tới
        /// mà cũng nằm trong bundle thì build mang hai bản.
        /// </summary>
        public static IReadOnlyList<string> PlayerRoots() =>
            EditorBuildSettings.scenes.Where(scene => scene.enabled).Select(scene => scene.path)
                .Concat(AssetDatabase.GetAllAssetPaths().Where(IsInResources))
                .Concat(PlayerSettings.GetPreloadedAssets().Where(asset => asset != null).Select(AssetDatabase.GetAssetPath))
                .Distinct().ToArray();

        /// <summary>Asset nào trong danh sách nằm trong Player, kèm mọi gốc kéo nó vào. Rỗng là không asset nào.</summary>
        public static Dictionary<string, List<string>> PulledIntoPlayer(IEnumerable<string> assetPaths)
        {
            var wanted = new HashSet<string>(assetPaths);
            var pulled = new Dictionary<string, List<string>>();
            foreach (string root in PlayerRoots())
            {
                foreach (string path in AssetDatabase.GetDependencies(root, true).Where(wanted.Contains))
                {
                    if (!pulled.TryGetValue(path, out List<string> roots))
                        pulled.Add(path, roots = new List<string>());
                    roots.Add(root);
                }
            }

            return pulled;
        }

        /// <summary>
        /// Cỡ bundle nén LZ4 chứa các asset này và mọi thứ chúng kéo theo, cho platform đang mở. Dựng bằng Scriptable Build Pipeline
        /// như Addressables: bước build package gắn vào đó (như byte font) chỉ chạy ở đường này.
        /// </summary>
        public static long BundleBytes(params string[] assetPaths)
        {
            string folder = FileUtil.GetUniqueTempPathInProject();
            Directory.CreateDirectory(folder);
            try
            {
                var build = new AssetBundleBuild { assetBundleName = "measured", assetNames = assetPaths };
                const BuildAssetBundleOptions options = BuildAssetBundleOptions.ChunkBasedCompression | BuildAssetBundleOptions.ForceRebuildAssetBundle;
                if (CompatibilityBuildPipeline.BuildAssetBundles(folder, new[] { build }, options, EditorUserBuildSettings.activeBuildTarget) == null)
                    throw new InvalidOperationException("không dựng được bundle thử, xem Console (scene đang mở chưa lưu cũng bị từ chối)");
                return new FileInfo(folder + "/measured").Length;
            }
            finally
            {
                Directory.Delete(folder, true);
            }
        }

        private static bool IsInResources(string path) =>
            path.Contains("/Resources/") && !path.Contains("/Editor/") && !AssetDatabase.IsValidFolder(path);
    }
}
