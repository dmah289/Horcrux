using Horcrux.Editor.ParticleCanvas;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Tests
{
    /// <summary>Đổi material Standard Unlit của hạt sang bản Mobile cùng texture, gốc giữ nguyên, chạy lại thì dùng lại bản đã tạo.</summary>
    public sealed class ParticleCanvasMaterialsTests
    {
        private const string Folder = "Assets/HorcruxParticleCanvasTestTemp";
        private const string Output = Folder + "/Out";
        private Texture2D _texture;
        private GameObject _root;

        [SetUp]
        public void SetUp()
        {
            AssetDatabase.CreateFolder("Assets", "HorcruxParticleCanvasTestTemp");
            _texture = new Texture2D(2, 2);
            AssetDatabase.CreateAsset(_texture, Folder + "/tex.asset");
            _root = new GameObject("fx");
        }

        [TearDown]
        public void TearDown()
        {
            Object.DestroyImmediate(_root);
            AssetDatabase.DeleteAsset(Folder);
        }

        // Đối chứng đã chạy: bỏ dòng gán slot → đỏ ở tên shader; bỏ kiểm texture khi dùng lại → đỏ ở ca tên trùng.
        [Test]
        public void Convert_AdditiveSource_AssignsMobileCopyAndKeepsSource()
        {
            var source = SourceMaterial("glow", 5, 1);
            var renderer = Emitter("a", source);

            ParticleCanvasMaterials.Convert(_root, Output);

            var copy = renderer.sharedMaterial;
            Assert.AreEqual("Mobile/Particles/Additive", copy.shader.name);
            // Unity may hand back another C# wrapper for the same native texture, so compare identity by instance id.
            Assert.AreEqual(_texture.GetInstanceID(), copy.mainTexture.GetInstanceID());
            Assert.AreEqual(Output + "/glow_UI.mat", AssetDatabase.GetAssetPath(copy));
            Assert.AreEqual("Particles/Standard Unlit", source.shader.name);
        }

        [Test]
        public void Convert_SecondRun_ReusesCopy()
        {
            var first = Emitter("a", SourceMaterial("glow", 5, 10));
            ParticleCanvasMaterials.Convert(_root, Output);
            var second = Emitter("b", SourceMaterial("glow", 5, 10, "B"));

            var log = ParticleCanvasMaterials.Convert(_root, Output);

            StringAssert.Contains("dùng lại", log);
            Assert.AreSame(first.sharedMaterial, second.sharedMaterial);
            Assert.AreEqual("Mobile/Particles/Alpha Blended", second.sharedMaterial.shader.name);
        }

        [Test]
        public void Convert_SameNameOtherTexture_SkipsAndKeepsSource()
        {
            Emitter("a", SourceMaterial("glow", 5, 1));
            ParticleCanvasMaterials.Convert(_root, Output);
            var other = SourceMaterial("glow", 5, 1, "B");
            other.mainTexture = null;
            var renderer = Emitter("b", other);

            var log = ParticleCanvasMaterials.Convert(_root, Output);

            StringAssert.Contains("bỏ qua b[0]", log);
            Assert.AreEqual(other.GetInstanceID(), renderer.sharedMaterial.GetInstanceID());
        }

        [Test]
        public void Convert_BlendWithoutMobileShader_Skips()
        {
            var source = SourceMaterial("multiply", 2, 0);
            var renderer = Emitter("a", source);

            var log = ParticleCanvasMaterials.Convert(_root, Output);

            StringAssert.Contains("bỏ qua", log);
            Assert.AreEqual(source.GetInstanceID(), renderer.sharedMaterial.GetInstanceID());
        }

        // subfolder: hai material cùng tên ở hai thư mục, như hai gói khác nhau.
        private Material SourceMaterial(string name, int srcBlend, int dstBlend, string subfolder = null)
        {
            var folder = Folder;
            if (subfolder != null)
            {
                AssetDatabase.CreateFolder(Folder, subfolder);
                folder += "/" + subfolder;
            }
            var material = new Material(Shader.Find("Particles/Standard Unlit")) { mainTexture = _texture };
            AssetDatabase.CreateAsset(material, $"{folder}/{name}.mat");
            // CreateAsset đặt lại _SrcBlend, _DstBlend của Standard Unlit về 1/0: gán sau.
            material.SetFloat("_SrcBlend", srcBlend);
            material.SetFloat("_DstBlend", dstBlend);
            return material;
        }

        private ParticleSystemRenderer Emitter(string name, Material material)
        {
            var node = new GameObject(name, typeof(ParticleSystem));
            node.transform.SetParent(_root.transform, false);
            var renderer = node.GetComponent<ParticleSystemRenderer>();
            renderer.sharedMaterial = material;
            return renderer;
        }
    }
}
