using System;
using System.Threading;
using Horcrux.Editor.Probe;
using NUnit.Framework;
using Unity.Collections;
using Unity.Profiling;
using UnityEngine;

namespace Horcrux.Tests
{
    public sealed class CostMeterTests
    {
        private static readonly ProfilerMarker Marker = new("CostMeterTests.Inner");
        private static object kept;

#pragma warning disable CS0414 // read by reflection
        private class HolderBase
        {
            private NativeArray<int> inBase; // 4 KB
            protected void Fill() => inBase = new NativeArray<int>(1024, Allocator.Persistent);
            protected void Free() => inBase.Dispose();
        }

        private sealed class Holder : HolderBase, IDisposable
        {
            private NativeArray<Vector2> points; // 16 KB
            private NativeArray<int> neverCreated;
            private readonly float[] managed = new float[512]; // 2 KB
            private readonly string[] names = new string[4096];
            private readonly GraphicsBuffer[] buffers = { new(GraphicsBuffer.Target.Structured, 256, 32), null }; // 8 KB

            public Holder()
            {
                points = new NativeArray<Vector2>(2048, Allocator.Persistent);
                Fill();
            }

            public void Dispose()
            {
                points.Dispose();
                buffers[0].Dispose();
                Free();
            }
        }
#pragma warning restore CS0414

        [Test]
        public void Allocations_CountsOnlyWhatTheActionAllocates()
        {
            Assert.AreEqual(0, CostMeter.Allocations(() => Thread.SpinWait(1)));
            Assert.AreEqual(3, CostMeter.Allocations(() =>
            {
                for (int i = 0; i < 3; i++) kept = new byte[16];
            }));
        }

        [Test]
        public void HeldMemory_SumsNativeManagedAndGpu_IncludingBaseFields()
        {
            using var holder = new Holder();

            Assert.AreEqual("30 KB: points=16 buffers=8 inBase=4 managed=2", CostMeter.HeldMemory(holder));
        }

        [Test]
        public void Measure_SplitsMarkersFromTheWhole_AndNamesTheOneNeverHit()
        {
            var meter = new CostMeter("CostMeterTests.Inner", "CostMeterTests.Missing");
            for (int i = 0; i < 4; i++)
                meter.Measure(() =>
                {
                    using (Marker.Auto()) Thread.Sleep(5);
                    Thread.Sleep(5);
                });

            string text = meter.ToString();
            StringAssert.Contains("CostMeterTests.Missing không có mẫu", text);
            StringAssert.EndsWith("n=4", text);
            double whole = Number(text, "max=");
            double inner = Number(text, "CostMeterTests.Inner ");
            Assert.That(inner, Is.GreaterThanOrEqualTo(4.5).And.LessThan(whole - 4));
        }

        private static double Number(string text, string after)
        {
            int start = text.IndexOf(after, StringComparison.Ordinal) + after.Length;
            int end = start;
            while (end < text.Length && (char.IsDigit(text[end]) || text[end] == '.')) end++;
            return double.Parse(text.Substring(start, end - start), System.Globalization.CultureInfo.InvariantCulture);
        }
    }
}
