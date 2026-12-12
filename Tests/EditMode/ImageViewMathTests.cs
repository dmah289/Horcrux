using Horcrux.Editor.ImageViewer;
using NUnit.Framework;
using UnityEngine;

namespace Horcrux.Tests
{
    /// <summary>ImageViewer's zoom arithmetic (docs/Editor/ImageViewer.md): fit takes the tighter side, a wheel zoom keeps
    /// the image pixel under the cursor in place.</summary>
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
    }
}
