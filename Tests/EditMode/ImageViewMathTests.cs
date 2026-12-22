using System;
using System.IO;
using Horcrux.Editor.ImageViewer;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;

namespace Horcrux.Tests
{
    /// <summary>ImageViewer's zoom arithmetic and UI Toolkit rendering (docs/Editor/ImageViewer.md): fit takes the tighter side,
    /// a wheel zoom keeps the image pixel under the cursor in place, and opening a PNG renders the Horcrux themed view and boxes.</summary>
    public sealed class ImageViewMathTests
    {
        [Test]
        public void Fit_TakesTheTighterSide()
        {
            Assert.AreEqual(0.5f, ImageViewMath.FitZoom(new Vector2(2000, 500), new Vector2(1000, 1000)), 1e-5f);
            Assert.AreEqual(4f, ImageViewMath.FitZoom(new Vector2(100, 200), new Vector2(1000, 800)), 1e-5f,
                "a small image is enlarged to fill the view");
        }

        [Test]
        public void ZoomAroundThePoint_KeepsTheImagePixelUnderIt()
        {
            var offset = new Vector2(30, -40);
            var cursor = new Vector2(310, 220);
            const float before = 0.75f, after = 3f;
            var pixel = (cursor - offset) / before;
            var moved = ImageViewMath.OffsetKeepingPoint(offset, before, after, cursor);
            var pixelAfter = (cursor - moved) / after;
            Assert.AreEqual(pixel.x, pixelAfter.x, 1e-3f);
            Assert.AreEqual(pixel.y, pixelAfter.y, 1e-3f);
            Assert.AreNotEqual(offset, moved, "the offset has to change for the pixel to stay");
        }

        [Test]
        public void Open_WithTempPngAndBoxes_BuildsThemedUIToolkitView()
        {
            string tempDir = Path.Combine(Path.GetTempPath(), "hx-imgview-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(tempDir);
            string pngPath = Path.Combine(tempDir, "sample.png");
            var tex = new Texture2D(32, 16, TextureFormat.RGBA32, false);
            File.WriteAllBytes(pngPath, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);

            ImageViewerWindow win = null;
            try
            {
                ImageViewerWindow.Open(pngPath,
                    new[] { new Rect(2, 2, 10, 8), new Rect(14, 4, 12, 8) },
                    new[] { "first", "second" });
                win = EditorWindow.GetWindow<ImageViewerWindow>();

                Assert.IsTrue(win.rootVisualElement.ClassListContains("hx-root"));
                Assert.IsTrue(win.rootVisualElement.ClassListContains("hx-accent-amber"));
                Assert.AreEqual(2, win.rootVisualElement.Query<VisualElement>(className: "iv-box").ToList().Count);
                StringAssert.Contains("32×16 px", win.rootVisualElement.Q<Label>(className: "iv-file").text);
            }
            finally
            {
                if (win != null) win.Close();
                if (Directory.Exists(tempDir)) Directory.Delete(tempDir, true);
            }
        }
    }
}
