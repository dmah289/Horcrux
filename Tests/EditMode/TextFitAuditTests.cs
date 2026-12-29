using System.IO;
using Horcrux.Editor.UIReskin;
using Horcrux.Runtime.Utilities.UI;
using LightSide;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace Horcrux.Tests
{
    /// <summary>
    /// Chữ đổi theo dữ liệu co trong vùng art: InnerRegion đo đúng lòng art kể cả lòng gradient, TextFit chỉ đánh dấu chữ do
    /// script ghi mà cỡ cố định và chữ autosize phủ cả rect Image.
    /// </summary>
    public sealed class TextFitAuditTests
    {
        private const string Folder = "Assets/HorcruxTextFitTestTemp";
        private string _pngFolder;

        [SetUp]
        public void SetUp()
        {
            AssetDatabase.CreateFolder("Assets", "HorcruxTextFitTestTemp");
            _pngFolder = Path.Combine(Path.GetTempPath(), "HorcruxTextFitTests");
            Directory.CreateDirectory(_pngFolder);
        }

        [TearDown]
        public void TearDown()
        {
            AssetDatabase.DeleteAsset(Folder);
            Directory.Delete(_pngFolder, true);
        }

        // Nút 40x20: lề trong suốt 2 px, viền tối 3 px, lòng gradient dọc 8 mỗi hàng. Đối chứng đã chạy, so với seed thay vì
        // pixel kề trên cùng ảnh: "5,7 34,13 (30 x 7)" — hàng thứ tư tính từ tâm lệch 32 > 24, case đỏ.
        [Test]
        public void InnerRegion_FindsGradientFaceInsideOutline()
        {
            var path = WriteButtonPng();
            Assert.AreEqual("5,5 34,14 (30 x 10)", DemoCompare.InnerRegion(path));
        }

        [Test]
        public void InnerRegion_SeedOnOutlineStaysOnOutline()
        {
            var path = WriteButtonPng();
            Assert.AreEqual("2,2 4,17 (3 x 16)", DemoCompare.InnerRegion(path, seedX: 3, seedY: 10));
        }

        [Test]
        public void InnerRegion_SeedOutsideImageThrows()
        {
            var path = WriteButtonPng();
            Assert.Throws<System.ArgumentException>(() => DemoCompare.InnerRegion(path, seedX: 40, seedY: 0));
        }

        [Test]
        public void TextFit_FlagsFixedDataTextAndAutosizeOverWholeImage()
        {
            var root = new GameObject("button", typeof(RectTransform), typeof(Image));
            try
            {
                ((RectTransform)root.transform).sizeDelta = new Vector2(200, 80);
                var price = AddText(root.transform, "price", Vector2.zero, true);
                AddText(root.transform, "inset", new Vector2(12, 8), true);
                AddText(root.transform, "label", Vector2.zero, false);
                var count = AddText(root.transform, "count", new Vector2(12, 8), false);
                var setter = new SerializedObject(root.AddComponent<UniTextTypewriter>());
                setter.FindProperty("text").objectReferenceValue = count;
                setter.ApplyModifiedPropertiesWithoutUndo();
                Assert.IsNotNull(price);
                PrefabUtility.SaveAsPrefabAsset(root, Folder + "/button.prefab");
            }
            finally
            {
                Object.DestroyImmediate(root);
            }

            Assert.AreEqual(
                Folder + "/button.prefab\n" +
                "! price | size 40 | auto 10-40 | image rect\n" +
                "  inset | size 40 | auto 10-40\n" +
                "  label | size 40 | auto off\n" +
                "! count | size 40 | auto off | set by UniTextTypewriter.text | fixed\n",
                PrefabAudit.TextFit(Folder));
        }

        // Khung 200x120, cỡ 40: bốn chữ m vừa một dòng, mười chữ m rộng hơn khung, hai dòng vừa chiều cao, năm dòng thì không.
        [Test]
        public void FitTexts_ReadsShrinkLinesAndOverflowFromUniTextItself()
        {
            var prefab = Folder + "/tag.prefab";
            var root = new GameObject("tag", typeof(RectTransform));
            try
            {
                var font = CreateFont();
                ((RectTransform)root.transform).sizeDelta = new Vector2(200, 120);
                SetFont(AddText(root.transform, "auto", Vector2.zero, true), font);
                SetFont(AddText(root.transform, "fixed", Vector2.zero, false), font);
                // chữ đặt trong world: khung 1.5x1.2 đơn vị, cỡ 0.4
                SetFont(AddText(root.transform, "world", new Vector2(99.25f, 59.4f), true, 0.4f), font);
                PrefabUtility.SaveAsPrefabAsset(root, prefab);
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
            var written = File.ReadAllText(prefab);

            var auto = PrefabAudit.FitTexts(prefab, "auto", new[] { "mmmm", "mmmm mmmm", "mmmmmmmmmm", "mmmm\u00ADmmmm" });
            AssertFit(auto[0], 1f, "mmmm");
            AssertFit(auto[1], 1f, "mmmm", "mmmm");
            Assert.That(auto[2].Scale, Is.InRange(0.25f, 0.95f), "từ rộng hơn khung thì co");
            Assert.AreEqual(new[] { "mmmmmmmmmm" }, auto[2].Lines, "co chứ không ngắt giữa từ");
            AssertFit(auto[3], 1f, "mmmm\u00AD", "mmmm");

            var world = PrefabAudit.FitTexts(prefab, "world", new[] { "mmmm", "mmmm mmmm", "mmmmmmmmmm" });
            AssertFit(world[0], 1f, "mmmm");
            AssertFit(world[1], 1f, "mmmm", "mmmm");
            Assert.IsFalse(world[2].Overflows, "co xong thì vừa khung");

            var tooTall = PrefabAudit.FitTexts(prefab, "fixed", new[] { "mmmm mmmm mmmm mmmm mmmm" })[0];
            Assert.AreEqual(1f, tooTall.Scale);
            Assert.AreEqual(5, tooTall.Lines.Length);
            Assert.IsTrue(tooTall.Overflows);

            Assert.IsTrue(PrefabAudit.FitTexts(prefab, "fixed", new[] { "mmmmmmmmmm" })[0].SplitsWord, "từ rộng hơn khung, cỡ cố định");
            var joined = string.Join("\u2060", "mmmmmmmmmm".ToCharArray());
            Assert.IsTrue(PrefabAudit.FitTexts(prefab, "fixed", new[] { joined })[0].SplitsWord, "bẻ ngay cạnh U+2060 thì mắt vẫn thấy từ bị xé");
            Assert.IsFalse(tooTall.SplitsWord, "ngắt ở dấu cách");
            foreach (var sample in PrefabAudit.FitTexts(prefab, "auto", new[] { "mmmm-mmmm", "mmmm\nmmmm", "mm\u2060\n\u2060mm", "mmmm\u00ADmmmm", "mmmmmmmmmm", joined }))
                Assert.IsFalse(sample.SplitsWord, sample.Text);

            // U+E123 thuộc vùng dùng riêng, font chữ thường không có
            Assert.AreEqual("", auto[3].Missing, "ngắt mềm không phải ký tự thiếu");
            Assert.AreEqual("\uE123", PrefabAudit.FitTexts(prefab, "auto", new[] { "m\uE123m\uE123" })[0].Missing);
            Assert.AreEqual("", PrefabAudit.FitTexts(prefab, "auto", new[] { "m\uFFFC" })[0].Missing, "chỗ của icon không phải ký tự thiếu");

            Assert.AreEqual("", PrefabAudit.FitProblems(prefab, "auto", "mmmm", new[] { "mmmm mmmm", "mm" }, 0.96f));
            StringAssert.IsMatch(@"^mmmmmmmmmm \| size \d\d%\nm\uE123 \| size 100% \| missing \uE123\n$",
                PrefabAudit.FitProblems(prefab, "auto", "mmmm", new[] { "mmmmmmmmmm", "m\uE123" }, 0.96f));
            Assert.AreEqual("", PrefabAudit.FitProblems(prefab, "auto", "mmmmmmmmmm", new[] { "mmmmmmmmmm" }, 0.96f), "so với câu gốc, không so với cỡ author");
            Assert.AreEqual("mmmm⏎mmmm⏎mmmm⏎mmmm⏎mmmm | size 100% | overflow\n",
                PrefabAudit.FitProblems(prefab, "fixed", "mmmm", new[] { tooTall.Text }, 0.96f));
            Assert.AreEqual("", PrefabAudit.FitProblems(prefab, "fixed", tooTall.Text, new[] { tooTall.Text }, 0.96f), "câu gốc cũng tràn thì không báo");

            Assert.AreEqual(written, File.ReadAllText(prefab), "prefab không bị lưu");
            Assert.Throws<System.ArgumentException>(() => PrefabAudit.FitTexts(prefab, "tag", new[] { "m" }));
        }

        // Khung và cỡ chữ cùng to lên nhưng khung thấp đi so với cỡ chữ: chuỗi nhiều dòng giảm phần trăm mà chữ thật không nhỏ hơn.
        // Khung hẹp lại thì chữ nhỏ đi thật.
        [Test]
        public void CompareFrames_TellsAPercentageDropFromTextThatReallyShrank()
        {
            var font = CreateFont();
            var before = SaveFrame("before", new Vector2(200, 120), 40, font);
            var after = SaveFrame("after", new Vector2(300, 130), 50, font);
            var narrow = SaveFrame("narrow", new Vector2(120, 120), 40, font);
            var texts = new[] { "m", "m\nm\nm\nm", "mmmm" };

            var lines = TextFrameDiff.CompareFrames(before, "text", after, "text", texts).Split('\n');
            Assert.AreEqual("200x120 size 40 auto từ 10 → 300x130 size 50 auto từ 12.5 | rộng 5 → 6em, cao 3 → 2.6em", lines[0]);
            StringAssert.StartsWith("3 chuỗi | nhỏ nhất ", lines[1]);
            StringAssert.StartsWith("% m⏎m⏎m⏎m | ", lines[2]);
            Assert.AreEqual("", lines[3], "chuỗi không kém đi thì không ghi");

            StringAssert.Contains("\n! mmmm | 100% → ", TextFrameDiff.CompareFrames(before, "text", narrow, "text", texts));

            // popup lưu ở scale 0, chờ tween hiện ra
            var hidden = SaveFrame("hidden", new Vector2(200, 120), 40, font, 0);
            StringAssert.StartsWith("200x120 size 40 auto từ 10 → 200x120 size 40 auto từ 10 |", TextFrameDiff.CompareFrames(before, "text", hidden, "text", texts));
        }

        [Test]
        public void RemovableBreaks_ListsOnlyBreaksWhoseRemovalFitsEveryFrameAndChangesTheLines()
        {
            var font = CreateFont();
            // m rộng 33, dấu cách 11: chín chữ m và hai dấu cách là 322, vừa khung 400
            var wide = SaveFrame("wide", new Vector2(400, 120), 40, font);
            var texts = new[] { "mm-\nmm", "mmmmmmm\nmmmmmmm", "m\nmmmm mmmm mmm", "mm mm", "椅\n子" };

            Assert.AreEqual("mm-⏎mm → mmmm | 100%\nmm-⏎mm → mm-mm | 100%\nm⏎mmmm mmmm mmm → m mmmm mmmm mmm | 100% m mmmm mmmm⏎mmm\n", TextFrameDiff.RemovableBreaks(wide, texts, ("text", 0.9f)),
                "hai từ dài vẫn tự xuống dòng ở chỗ cũ thì không ghi, font thiếu chữ thì không đạt");

            var narrow = SaveFrame("narrow", new Vector2(100, 120), 40, font);
            Assert.AreEqual("", TextFrameDiff.RemovableBreaks(narrow, new[] { "mm-\nmm" }, ("text", 0.9f)));
        }

        private static string SaveFrame(string name, Vector2 area, float size, UniTextFont font, float scale = 1)
        {
            var root = new GameObject(name, typeof(RectTransform));
            try
            {
                ((RectTransform)root.transform).sizeDelta = area;
                root.transform.localScale = Vector3.one * scale;
                SetFont(AddText(root.transform, "text", Vector2.zero, true, size), font);
                PrefabUtility.SaveAsPrefabAsset(root, Folder + "/" + name + ".prefab");
                return Folder + "/" + name + ".prefab";
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        // UniText không gán font thì không dàn dòng nào. Lấy font của máy để test không cần asset font trong repo.
        private static UniTextFont CreateFont()
        {
            var path = System.Array.Find(Font.GetPathsToOSFonts(),
                p => Path.GetFileName(p).Equals("arial.ttf", System.StringComparison.OrdinalIgnoreCase));
            if (path == null)
                Assert.Ignore("máy không có arial.ttf");
            var font = UniTextFont.CreateFontAsset(File.ReadAllBytes(path));
            AssetDatabase.CreateAsset(font, Folder + "/font.asset");
            return font;
        }

        private static void SetFont(UniTextBase text, UniTextFont font)
        {
            var so = new SerializedObject(text);
            so.FindProperty("font").objectReferenceValue = font;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void AssertFit(TextFitSample sample, float scale, params string[] lines)
        {
            Assert.AreEqual(scale, sample.Scale, 1e-3f, sample.Text);
            Assert.AreEqual(lines, sample.Lines);
            Assert.IsFalse(sample.Overflows, sample.Text);
        }

        private static UniTextBase AddText(Transform parent, string name, Vector2 inset, bool autoSize, float size = 40)
        {
            var go = new GameObject(name, typeof(RectTransform));
            var rect = (RectTransform)go.transform;
            rect.SetParent(parent, false);
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = inset;
            rect.offsetMax = -inset;
            var text = go.AddComponent<UniText>();
            var so = new SerializedObject(text);
            so.FindProperty("fontSize").floatValue = size;
            so.FindProperty("autoSize").boolValue = autoSize;
            so.FindProperty("minFontSize").floatValue = size / 4;
            so.FindProperty("maxFontSize").floatValue = size;
            so.ApplyModifiedPropertiesWithoutUndo();
            return text;
        }

        private string WriteButtonPng()
        {
            var texture = new Texture2D(40, 20, TextureFormat.RGBA32, false);
            try
            {
                for (var y = 0; y < 20; y++)
                for (var x = 0; x < 40; x++)
                {
                    // Texture2D gốc dưới trái; ảnh đọc ra gốc trên trái nên hàng top = 19 - y
                    var top = 19 - y;
                    Color32 c;
                    if (x < 2 || x >= 38 || top < 2 || top >= 18)
                        c = new Color32(0, 0, 0, 0);
                    else if (x < 5 || x >= 35 || top < 5 || top >= 15)
                        c = new Color32(20, 60, 20, 255);
                    else
                        c = new Color32(100, (byte)(100 + top * 8), 100, 255);
                    texture.SetPixel(x, y, c);
                }
                var path = Path.Combine(_pngFolder, "button.png");
                File.WriteAllBytes(path, texture.EncodeToPNG());
                return path;
            }
            finally
            {
                Object.DestroyImmediate(texture);
            }
        }
    }
}
