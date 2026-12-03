using System.Text;
using Horcrux.Editor.Utilities;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.ParticleCanvas
{
    /// <summary>
    /// Đổi material hạt dùng <c>Particles/Standard Unlit</c> sang bản <c>Mobile/Particles/*</c> cùng texture, cùng phép blend,
    /// để hạt bake lên canvas (UIParticle) hiện được. Material gốc không sửa; renderer nhận bản mới bằng override.
    /// </summary>
    public static class ParticleCanvasMaterials
    {
        // Qua canvas, shader này cần dữ liệu camera: bật soft particle thì hạt không hiện, tắt thì thành ô vuông đen.
        private const string CameraBoundShader = "Particles/Standard Unlit";
        private const string CopySuffix = "_UI";

        // Giá trị UnityEngine.Rendering.BlendMode mà Standard Unlit ghi vào _SrcBlend, _DstBlend.
        private const int SrcAlpha = 5, One = 1, OneMinusSrcAlpha = 10;

        /// <summary>
        /// Mọi ParticleSystemRenderer dưới <paramref name="root"/> (kể cả đang tắt) có slot material dùng Standard Unlit thì trỏ
        /// sang bản <c>&lt;tên&gt;_UI.mat</c> trong <paramref name="outputFolder"/> (tạo nếu chưa có, có rồi thì dùng lại).
        /// </summary>
        /// <returns>Mỗi dòng một slot: <c>tạo</c>, <c>dùng lại</c>, <c>bỏ qua</c> (blend chưa có shader tương ứng, tên trùng khác texture);
        /// <c>cảnh báo</c> khi tint <c>_Color</c> khác trắng (shader Mobile không có tint).</returns>
        public static string Convert(GameObject root, string outputFolder)
        {
            var log = new StringBuilder();
            foreach (var renderer in root.GetComponentsInChildren<ParticleSystemRenderer>(true))
            {
                var so = new SerializedObject(renderer);
                var slots = so.FindProperty("m_Materials");
                for (var i = 0; i < slots.arraySize; i++)
                {
                    var slot = slots.GetArrayElementAtIndex(i);
                    var source = slot.objectReferenceValue as Material;
                    if (source == null || source.shader.name != CameraBoundShader)
                        continue;

                    var where = $"{PathFrom(root.transform, renderer.transform)}[{i}] {source.name}";
                    var copy = FindOrCreateCopy(source, outputFolder, where, log);
                    if (copy == null)
                        continue;
                    slot.objectReferenceValue = copy;
                    if (source.HasProperty("_Color") && source.GetColor("_Color") != Color.white)
                        log.AppendLine($"cảnh báo {where}: tint _Color {source.GetColor("_Color")} bị bỏ, shader Mobile chỉ nhân màu hạt");
                }
                so.ApplyModifiedProperties();
            }
            return log.Length == 0 ? "không slot nào dùng " + CameraBoundShader : log.ToString();
        }

        /// <summary>Tên shader Mobile cùng phép blend, null khi chưa có bản tương ứng.</summary>
        public static string CanvasShaderFor(int srcBlend, int dstBlend)
        {
            if (srcBlend == SrcAlpha && dstBlend == One) return "Mobile/Particles/Additive";
            if (srcBlend == SrcAlpha && dstBlend == OneMinusSrcAlpha) return "Mobile/Particles/Alpha Blended";
            return null;
        }

        private static Material FindOrCreateCopy(Material source, string outputFolder, string where, StringBuilder log)
        {
            var src = (int)source.GetFloat("_SrcBlend");
            var dst = (int)source.GetFloat("_DstBlend");
            var shaderName = CanvasShaderFor(src, dst);
            if (shaderName == null)
            {
                log.AppendLine($"bỏ qua {where}: blend {src}/{dst} chưa có shader Mobile tương ứng");
                return null;
            }

            var path = $"{outputFolder.TrimEnd('/')}/{source.name}{CopySuffix}.mat";
            var existing = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (existing != null)
            {
                // Hai gói có material trùng tên: dùng nhầm bản kia là đổi texture hạt, không gì báo.
                if (existing.mainTexture != source.mainTexture || existing.shader.name != shaderName)
                {
                    log.AppendLine($"bỏ qua {where}: {path} đã có nhưng khác texture hoặc shader");
                    return null;
                }
                log.AppendLine($"dùng lại {where} → {path}");
                return existing;
            }

            var copy = new Material(Shader.Find(shaderName))
            {
                mainTexture = source.mainTexture,
                mainTextureScale = source.mainTextureScale,
                mainTextureOffset = source.mainTextureOffset,
            };
            FolderUtility.CreateFolderRecursively(outputFolder);
            AssetDatabase.CreateAsset(copy, path);
            log.AppendLine($"tạo {where} → {path} ({shaderName})");
            return copy;
        }

        private static string PathFrom(Transform root, Transform node)
        {
            var relative = AnimationUtility.CalculateTransformPath(node, root);
            return relative.Length == 0 ? root.name : relative;
        }

        [MenuItem("GameObject/Horcrux/Particle Materials For Canvas", false, 31)]
        private static void ConvertSelection()
        {
            var root = Selection.activeGameObject;
            var folder = EditorUtility.SaveFolderPanel("Thư mục chứa material cho canvas", "Assets", "");
            if (string.IsNullOrEmpty(folder))
                return;
            var assets = Application.dataPath;
            if (!folder.StartsWith(assets))
            {
                Debug.LogError("[ParticleCanvasMaterials] thư mục phải nằm trong Assets: " + folder);
                return;
            }
            Debug.Log("[ParticleCanvasMaterials]\n" + Convert(root, "Assets" + folder.Substring(assets.Length)), root);
        }

        [MenuItem("GameObject/Horcrux/Particle Materials For Canvas", true)]
        private static bool CanConvertSelection() => Selection.activeGameObject != null;
    }
}
