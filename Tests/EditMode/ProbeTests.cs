using System;
using System.Collections.Generic;
using System.IO;
using System.Threading;
using Cysharp.Threading.Tasks;
using Horcrux.Editor.Probe;
using LightSide;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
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

        private sealed class DummyTransitionWindow : EditorWindow
        {
            public VisualElement Box;

            private void CreateGUI()
            {
                rootVisualElement.style.flexGrow = 1f;
                Box = new VisualElement();
                Box.style.flexGrow = 1f;
                Box.style.backgroundColor = (Color)new Color32(46, 46, 46, 255); // #2E2E2E
                Box.style.transitionProperty = new List<StylePropertyName> { new("background-color") };
                Box.style.transitionDuration = new List<TimeValue> { new(0.5f, TimeUnit.Second) };
                rootVisualElement.Add(Box);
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
        public void SetField_MissingName_Throws() =>
            Assert.Throws<MissingFieldException>(() => PlayProbe.SetField(new Derived(), "nothing", 1));

        [TestCase(false)]
        [TestCase(true)]
        public void Run_RestoresFieldsWrittenBySetField(bool bodyThrows)
        {
            var target = new Derived();
            var inside = 0;
            var outPath = Path.Combine(Path.GetTempPath(), "probe-" + Guid.NewGuid().ToString("N") + ".txt");
            try
            {
                PlayProbe.Run(outPath, (_, _) =>
                {
                    PlayProbe.SetField(target, "secret", 1);
                    PlayProbe.SetField(target, "secret", 2);
                    inside = PlayProbe.Field<int>(target, "secret");
                    return bodyThrows ? throw new InvalidOperationException("stop") : UniTask.CompletedTask;
                });

                Assert.AreEqual(2, inside, "inside the run");
                Assert.AreEqual(7, PlayProbe.Field<int>(target, "secret"), "after the run");
                Assert.IsTrue(File.Exists(PlayProbe.DoneFlagPath(outPath)), "done flag");
            }
            finally
            {
                File.Delete(outPath);
                File.Delete(PlayProbe.DoneFlagPath(outPath));
            }
        }

        [Test]
        public void SecondsUntilAsync_AlreadyTrue_ReturnsZero() =>
            Assert.AreEqual(0f, PlayProbe.SecondsUntilAsync(() => true, 1f, CancellationToken.None).GetAwaiter().GetResult());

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
        public void SortTies_ReportsGroupsWithEqualOrder_NotSeparatedOnes()
        {
            var sprite = UnitSprite();
            var upper = AddGroup("upper", 0, sprite, new Vector3(0f, 0.8f, 0f));
            var lower = AddGroup("lower", 0, sprite, Vector3.zero);
            var renderers = new[] { upper.GetComponentInChildren<Renderer>(), lower.GetComponentInChildren<Renderer>() };

            var ties = SortTies.Find(renderers, 0.05f);
            Assert.AreEqual(1, ties.Count);
            CollectionAssert.AreEquivalent(new Component[] { upper, lower }, new[] { ties[0].A, ties[0].B });
            Assert.AreEqual(1f, ties[0].Overlap.x, 1e-3f);
            Assert.AreEqual(0.2f, ties[0].Overlap.y, 1e-3f);

            Assert.IsEmpty(SortTies.Find(renderers, 0.3f), "overlap below the threshold");
            upper.sortingOrder = -1;
            Assert.IsEmpty(SortTies.Find(renderers, 0.05f), "different order");
            upper.sortingOrder = 0;
            upper.transform.position += Vector3.forward;
            Assert.IsEmpty(SortTies.Find(renderers, 0.05f), "different depth at the root");
        }

        [Test]
        public void SortTies_InsideOneGroup_DepthDoesNotOrder()
        {
            var sprite = UnitSprite();
            var group = AddGroup("group", 0, sprite, Vector3.zero);
            var first = group.GetComponentInChildren<SpriteRenderer>();
            var second = AddSprite("second", sprite, group.transform, new Vector3(0.5f, 0f, -1f));

            var ties = SortTies.Find(new Renderer[] { first, second }, 0.05f);
            Assert.AreEqual(1, ties.Count, "depth does not order renderers inside a group");
            CollectionAssert.AreEquivalent(new Component[] { first, second }, new[] { ties[0].A, ties[0].B });

            second.sortingOrder = 1;
            Assert.IsEmpty(SortTies.Find(new Renderer[] { first, second }, 0.05f));
            second.sortingOrder = 0;
            second.color = Color.clear;
            Assert.IsEmpty(SortTies.Find(new Renderer[] { first, second }, 0.05f), "transparent sprite draws nothing");
        }

        private Sprite UnitSprite() =>
            Track(Sprite.Create(Solid(100, 100, new Color32(255, 255, 255, 255)), new Rect(0, 0, 100, 100), new Vector2(0.5f, 0.5f), 100f));

        private SortingGroup AddGroup(string name, int order, Sprite sprite, Vector3 position)
        {
            var group = Track(new GameObject(name)).AddComponent<SortingGroup>();
            group.sortingOrder = order;
            group.transform.position = position;
            AddSprite(name + "_sprite", sprite, group.transform, Vector3.zero);
            return group;
        }

        private static SpriteRenderer AddSprite(string name, Sprite sprite, Transform parent, Vector3 localPosition)
        {
            var renderer = new GameObject(name).AddComponent<SpriteRenderer>();
            renderer.transform.SetParent(parent, false);
            renderer.transform.localPosition = localPosition;
            renderer.sprite = sprite;
            return renderer;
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
        public void SignalMeter_Settle_ReadsLastMoveAndCountsBackwardFrames()
        {
            // Đi xuống 0 → -10, vọt tới -12 rồi về -10: hai frame về là đi ngược; đứng từ mẫu 0.4 s.
            var overshoot = new[] { (1f, 0f), (1.1f, -6f), (1.2f, -12f), (1.3f, -11f), (1.4f, -10f), (1.5f, -10f), (1.9f, -10f) };
            Assert.AreEqual("0.0 -> -10.0, yên sau 0.40s, frame đi ngược=2", SignalMeter.Settle(overshoot, 0.5f));

            // Lùi 0.3 dưới dung sai 0.5 thì không đếm.
            var jitter = new[] { (0f, 0f), (0.1f, 5f), (0.2f, 4.7f), (0.3f, 8f) };
            Assert.AreEqual("0.0 -> 8.0, yên sau 0.30s, frame đi ngược=0", SignalMeter.Settle(jitter, 0.5f));

            var still = new[] { (0f, 3f), (0.5f, 3f) };
            Assert.AreEqual("3.0 -> 3.0, yên sau 0.00s, frame đi ngược=0", SignalMeter.Settle(still, 0.5f));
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
        public void WindowProbe_Click_PicksTheOnlyShownButton()
        {
            var win = ScriptableObject.CreateInstance<DummyBenchWindow>();
            try
            {
                win.ShowUtility();
                var clicked = new List<string>();
                Button Add(string name, string text)
                {
                    var button = new Button(() => clicked.Add(name)) { text = text };
                    win.rootVisualElement.Add(button);
                    return button;
                }
                Add("save", "Save");
                Add("hidden", "Save old").style.display = DisplayStyle.None;
                Add("row", "").Add(new Label("Row 1"));
                Add("off", "Off").SetEnabled(false);
                Add("a", "Tab A");
                Add("b", "Tab B");
                win.rootVisualElement.Add(new Toggle("Pick"));
                Assert.AreEqual("Save\nRow 1\nOff\nTab A\nTab B\nPick", WindowProbe.Texts(win));

                WindowProbe.Click(win, "Save");
                WindowProbe.Click(win, "Row");

                Assert.AreEqual("save, row", string.Join(", ", clicked));
                Assert.Throws<InvalidOperationException>(() => WindowProbe.Click(win, "Tab"));
                Assert.Throws<InvalidOperationException>(() => WindowProbe.Click(win, "Off"));
                var missing = Assert.Throws<InvalidOperationException>(() => WindowProbe.Click(win, "None"));
                StringAssert.Contains("Save | Row 1 | Off | Tab A | Tab B", missing.Message);
                Assert.AreEqual(2, clicked.Count);
            }
            finally
            {
                win.Close();
            }
        }

        [Test]
        public void WindowProbe_CutTexts_FindsTheLinePushedOutOfAFixedRow()
        {
            var win = ScriptableObject.CreateInstance<DummyBenchWindow>();
            try
            {
                win.Show();
                win.position = new Rect(100, 100, 400, 300);
                VisualElement Row(string name, float titleHeight)
                {
                    var row = new VisualElement { style = { height = 30, flexShrink = 0, overflow = Overflow.Hidden } };
                    row.AddToClassList(name);
                    row.Add(new Label(name + " title") { style = { height = titleHeight, flexShrink = 0 } });
                    row.Add(new Label(name + " note") { style = { height = 14, flexShrink = 0 } });
                    return row;
                }
                win.rootVisualElement.Add(Row("fits", 14));
                win.rootVisualElement.Add(Row("pushed", 28));
                var scroll = new ScrollView { style = { height = 40, flexShrink = 0 } };
                scroll.Add(Row("scrolled-a", 14));
                scroll.Add(Row("scrolled-b", 14));
                win.rootVisualElement.Add(scroll);

                StringAssert.StartsWith("\"pushed note\"", WindowProbe.CutTexts(win));
                Assert.AreEqual(1, WindowProbe.CutTexts(win).TrimEnd('\n').Split('\n').Length);

                string layout = WindowProbe.Layout(win, "pushed");
                StringAssert.StartsWith("VisualElement .pushed 0,", layout);
                StringAssert.Contains("×14 \"pushed note\"", layout);
                StringAssert.DoesNotContain("fits", layout);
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

        [Test]
        public void WindowShot_SettlesTransitions_AndRestoresInlineStyle()
        {
            var win = ScriptableObject.CreateInstance<DummyTransitionWindow>();
            string pngSettled = Path.Combine(Path.GetTempPath(), $"horcrux_wshot_settle_{Guid.NewGuid():N}.png");
            string pngRaw = Path.Combine(Path.GetTempPath(), $"horcrux_wshot_raw_{Guid.NewGuid():N}.png");
            try
            {
                win.ShowUtility();
                win.position = new Rect(100, 100, 160, 160);
                win.Focus();

                // Initial paint at #2E2E2E (46) so CSS transition has a starting color.
                WindowShot.Save(win, pngRaw, settleTransitions: false);

                // Flip to #EAEAEA (234) and capture immediately with settleTransitions=false: stays near old color at t=0.
                win.Box.style.backgroundColor = (Color)new Color32(234, 234, 234, 255);
                WindowShot.Save(win, pngRaw, settleTransitions: false);
                var texRaw = Track(new Texture2D(2, 2, TextureFormat.RGB24, false));
                Assert.IsTrue(texRaw.LoadImage(File.ReadAllBytes(pngRaw)));
                Color32 rawPixel = texRaw.GetPixel(texRaw.width / 2, texRaw.height / 2);
                Assert.Less(rawPixel.r, 120, $"Counter-check failed: expected mid/start transition color without settle, got #{rawPixel.r:X2}{rawPixel.g:X2}{rawPixel.b:X2}");

                // Capture with default settleTransitions=true: snaps directly to #EAEAEA (234) and restores 0.5s duration.
                WindowShot.Save(win, pngSettled);
                var texSettled = Track(new Texture2D(2, 2, TextureFormat.RGB24, false));
                Assert.IsTrue(texSettled.LoadImage(File.ReadAllBytes(pngSettled)));
                Color32 settledPixel = texSettled.GetPixel(texSettled.width / 2, texSettled.height / 2);
                Assert.That(settledPixel.r, Is.InRange(230, 238), $"Expected settled #EAEAEA (234), got #{settledPixel.r:X2}{settledPixel.g:X2}{settledPixel.b:X2}");
                Assert.AreEqual(0.5f, win.Box.style.transitionDuration.value[0].value, 0.001f);
            }
            finally
            {
                win.Close();
                if (File.Exists(pngSettled)) File.Delete(pngSettled);
                if (File.Exists(pngRaw)) File.Delete(pngRaw);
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
