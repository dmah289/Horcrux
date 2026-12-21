using System;
using System.Collections.Generic;
using System.IO;
using Horcrux.Editor.Probe;
using LightSide;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;
using Object = UnityEngine.Object;

namespace Horcrux.Tests
{
    /// <summary>Probe helpers: reflection reaches private members of a base, sheet layout puts shot 0 top-left, dump reports bounds in root space.</summary>
    public sealed class ProbeTests
    {
        private readonly List<Object> created = new();

        private class Base
        {
            private int secret = 7;
            private int Twice(int value) => value * 2 + secret - 7;
        }

        private sealed class Derived : Base { }

        private sealed class DummyBenchWindow : EditorWindow
        {
            private void OnGUI()
            {
                GUILayout.Label("bench");
            }
        }

        private sealed class DummyColorWindow : EditorWindow
        {
            private void CreateGUI()
            {
                rootVisualElement.style.flexGrow = 1f;
                rootVisualElement.style.backgroundColor = (Color)new Color32(56, 56, 56, 255); // #383838
            }
        }

        [TearDown]
        public void TearDown()
        {
            foreach (var o in created)
                Object.DestroyImmediate(o);
            created.Clear();
        }

        [Test]
        public void Field_ReadsPrivateFieldDeclaredOnBase() => Assert.AreEqual(7, PlayProbe.Field<int>(new Derived(), "secret"));

        [Test]
        public void Call_InvokesPrivateMethodDeclaredOnBase() => Assert.AreEqual(10, PlayProbe.Call(new Derived(), "Twice", 5));

        [Test]
        public void Field_MissingName_Throws() =>
            Assert.Throws<MissingFieldException>(() => PlayProbe.Field<int>(new Derived(), "nothing"));

        [Test]
        public void Shrink_AveragesEachBlockInsideCrop()
        {
            var source = Solid(4, 2, new Color32(0, 0, 0, 255));
            source.SetPixel(2, 0, new Color32(200, 0, 0, 255));
            source.SetPixel(3, 1, new Color32(200, 0, 0, 255));
            source.Apply();

            var shrunk = Track(FrameSheet.Shrink(source, new RectInt(2, 0, 2, 2), 2));

            Assert.AreEqual(1, shrunk.width);
            Assert.AreEqual(1, shrunk.height);
            Assert.AreEqual(100, shrunk.GetPixels32()[0].r);
        }

        [Test]
        public void Compose_FirstShotTopLeft_RowMajor()
        {
            var red = Solid(2, 2, new Color32(255, 0, 0, 255));
            var green = Solid(2, 2, new Color32(0, 255, 0, 255));
            var blue = Solid(2, 2, new Color32(0, 0, 255, 255));

            var sheet = Track(FrameSheet.Compose(new[] { red, green, blue }, 2));

            // 2 cột, 2 hàng, khe 4 px: 2*2 + 3*4 = 16 mỗi chiều. Hàng 0 ở dải y cao.
            Assert.AreEqual(16, sheet.width);
            Assert.AreEqual(16, sheet.height);
            Assert.AreEqual(255, ((Color32)sheet.GetPixel(4, 10)).r);
            Assert.AreEqual(255, ((Color32)sheet.GetPixel(10, 10)).g);
            Assert.AreEqual(255, ((Color32)sheet.GetPixel(4, 4)).b);
            Assert.AreEqual(40, ((Color32)sheet.GetPixel(10, 4)).r);
        }

        [Test]
        public void Dump_SpriteBoundsInRootSpace_AndInactiveMarked()
        {
            var root = Track(new GameObject("root"));
            var child = new GameObject("child");
            child.transform.SetParent(root.transform, false);
            child.transform.localPosition = new Vector3(1f, 0f, 0f);
            child.transform.localScale = new Vector3(2f, 2f, 1f);
            var texture = Solid(100, 100, new Color32(255, 255, 255, 255));
            child.AddComponent<SpriteRenderer>().sprite =
                Track(Sprite.Create(texture, new Rect(0, 0, 100, 100), new Vector2(0.5f, 0.5f), 100f));
            var hidden = new GameObject("hidden");
            hidden.transform.SetParent(root.transform, false);
            hidden.SetActive(false);

            var dump = PrefabDump.Dump(root);

            StringAssert.Contains("child on p=1,0,0 s=2,2,1", dump);
            StringAssert.Contains("root c=1,0 size=2,2", dump);
            StringAssert.Contains("hidden OFF", dump);
            StringAssert.DoesNotContain("hidden", PrefabDump.Dump(root, "child"));
        }

        [Test]
        public void SignalMeter_SummarizesEachChannelAgainstLead()
        {
            float lead = 1f, dim = 1f, late = 0f, still = 3f;
            var meter = new SignalMeter(("lead", () => lead), ("dim", () => dim), ("late", () => late), ("still", () => still));
            // Hai nhịp tam giác, mẫu mỗi 0.1 s; dim đi xuống cùng pha, late trễ đúng một mẫu (nửa biên độ).
            float[] wave = { 0.5f, 1f, 0.5f, 0f, 0.5f, 1f, 0.5f, 0f, 0f };
            for (var i = 0; i < wave.Length; i++)
            {
                lead = 1f + 0.2f * wave[i];
                dim = 1f - 0.5f * wave[i];
                late = i > 0 ? 10f * wave[i - 1] : 0f;
                Assert.AreEqual(wave[i] > 0f, meter.Sample(i * 0.1f));
            }

            var lines = meter.ToString().Split('\n');

            Assert.AreEqual("lead: nghỉ=1.000 đỉnh=1.200 nhịp=2 dài=0.60s", lines[0]);
            Assert.AreEqual("dim: nghỉ=1.000 đỉnh=0.500 nhịp=2 dài=0.60s lệch pha=0.000", lines[1]);
            Assert.AreEqual("late: nghỉ=0.000 đỉnh=10.000 nhịp=2 dài=0.60s lệch pha=0.500", lines[2]);
            Assert.AreEqual("đứng yên: still=3.000", lines[3]);
        }

        [Test]
        public void TextDump_ListsEnabledTextsByPath_AndSkips()
        {
            var root = Track(new GameObject("text_dump_root"));
            AddText(root, "b", "second");
            AddText(root, "a", "first");
            AddText(root, "debug", "skipped");
            AddText(root, "off", "inactive").gameObject.SetActive(false);
            AddText(root, "disabled", "disabled").enabled = false;

            var found = TextDump.Active("debug").FindAll(shown => shown.Path.StartsWith("text_dump_root"));

            Assert.AreEqual("text_dump_root/a=first, text_dump_root/b=second",
                string.Join(", ", found.ConvertAll(shown => shown.Path + "=" + shown.Text)));
        }

        [Test]
        public void WindowBench_InvalidArguments_Throw()
        {
            Assert.Throws<ArgumentNullException>(() => WindowBench.Measure(null));
            var win = ScriptableObject.CreateInstance<DummyBenchWindow>();
            try
            {
                Assert.Throws<ArgumentOutOfRangeException>(() => WindowBench.Measure(win, repaints: 0));
                Assert.Throws<ArgumentOutOfRangeException>(() => WindowBench.Measure(win, repaints: 5, warmup: -1));
                Assert.Throws<InvalidOperationException>(() => WindowBench.Measure(win, repaints: 5, warmup: 0));
            }
            finally
            {
                Object.DestroyImmediate(win);
            }
        }

        [Test]
        public void WindowBench_VisibleWindow_MeasuresWithValidControl()
        {
            var win = ScriptableObject.CreateInstance<DummyBenchWindow>();
            try
            {
                win.ShowUtility();
                WindowBenchResult result = WindowBench.Measure(win, repaints: 5, warmup: 1);

                Assert.AreEqual(5, result.Repaints);
                Assert.GreaterOrEqual(result.ControlBytes, 64);
                Assert.GreaterOrEqual(result.ControlAllocs, 1);
                Assert.GreaterOrEqual(result.BytesPerRepaint, 0d);
                Assert.GreaterOrEqual(result.MsPerRepaint, 0d);
                StringAssert.Contains("ctrl64B=", result.ToString());
            }
            finally
            {
                win.Close();
            }
        }

        [Test]
        public void WindowShot_PreservesExactSrgbColor()
        {
            var win = ScriptableObject.CreateInstance<DummyColorWindow>();
            string pngPath = Path.Combine(Path.GetTempPath(), $"horcrux_wshot_{Guid.NewGuid():N}.png");
            try
            {
                win.ShowUtility();
                win.position = new Rect(100, 100, 160, 160);
                win.Focus();

                WindowShot.Save(win, pngPath);
                byte[] bytes = File.ReadAllBytes(pngPath);
                var loaded = Track(new Texture2D(2, 2, TextureFormat.RGB24, false));
                Assert.IsTrue(loaded.LoadImage(bytes));

                Color32 pixel = loaded.GetPixel(loaded.width / 2, loaded.height / 2);
                Assert.That(pixel.r, Is.InRange(54, 58), $"Expected #383838 (56), got #{pixel.r:X2}{pixel.g:X2}{pixel.b:X2}");
                Assert.That(pixel.g, Is.InRange(54, 58), $"Expected #383838 (56), got #{pixel.r:X2}{pixel.g:X2}{pixel.b:X2}");
                Assert.That(pixel.b, Is.InRange(54, 58), $"Expected #383838 (56), got #{pixel.r:X2}{pixel.g:X2}{pixel.b:X2}");
            }
            finally
            {
                win.Close();
                if (File.Exists(pngPath)) File.Delete(pngPath);
            }
        }

        private static UniText AddText(GameObject parent, string name, string value)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent.transform, false);
            var text = go.AddComponent<UniText>();
            text.Text = value;
            return text;
        }

        private Texture2D Solid(int width, int height, Color32 color)
        {
            var texture = Track(new Texture2D(width, height, TextureFormat.RGBA32, false));
            var pixels = new Color32[width * height];
            Array.Fill(pixels, color);
            texture.SetPixels32(pixels);
            texture.Apply();
            return texture;
        }

        private T Track<T>(T o) where T : Object
        {
            created.Add(o);
            return o;
        }
    }
}
