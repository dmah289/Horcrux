using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace Horcrux.Editor.Probe
{
    /// <summary>
    /// Cặp vật 2D chồng lên nhau mà thứ tự vẽ không cố định: cùng layer, cùng order ở chỗ hai nhánh SortingGroup tách nhau.
    /// Lỗi loại này lúc có lúc không, nhìn một lượt chạy không thấy.
    /// </summary>
    public static class SortTies
    {
        private const float SameDepth = 0.0001f;
        private static readonly Regex InstanceSuffix = new(@"(\(Clone\)|\s*\(\d+\))+$");

        /// <summary>A, B là SortingGroup hay Renderer ở chỗ hai nhánh tách nhau: đặt order khác nhau cho chúng là hết hoà.</summary>
        public readonly struct Tie
        {
            public readonly Component A;
            public readonly Component B;
            /// <summary>Phần chồng lớn nhất giữa một renderer của A và một của B, đơn vị world, gồm viền trong suốt.</summary>
            public readonly Vector2 Overlap;

            public Tie(Component a, Component b, Vector2 overlap)
            {
                A = a;
                B = b;
                Overlap = overlap;
            }
        }

        private readonly struct Key
        {
            public readonly Component Owner;
            public readonly int Layer;
            public readonly int Order;

            public Key(Component owner, int layer, int order)
            {
                Owner = owner;
                Layer = layer;
                Order = order;
            }
        }

        #region API

        /// <summary>
        /// Mỗi cặp A–B một phần tử, chồng nhiều đứng trước. Chỉ xét phần chồng rộng và cao hơn minOverlap (đơn vị world); camera
        /// nhìn dọc trục z.
        /// </summary>
        public static List<Tie> Find(IEnumerable<Renderer> renderers, float minOverlap)
        {
            var drawn = renderers.Where(IsDrawn).ToList();
            var chains = drawn.Select(ChainOf).ToList();
            var bounds = drawn.Select(r => r.bounds).ToList();
            var widest = new Dictionary<(Component, Component), Vector2>();

            for (var i = 0; i < drawn.Count; i++)
            for (var j = i + 1; j < drawn.Count; j++)
            {
                var overlap = Overlap(bounds[i], bounds[j]);
                if (overlap.x <= minOverlap || overlap.y <= minOverlap || !TrySplit(chains[i], chains[j], out var a, out var b))
                    continue;
                // cùng một cặp gặp theo hai chiều vẫn là một khoá
                var pair = a.GetInstanceID() < b.GetInstanceID() ? (a, b) : (b, a);
                if (!widest.TryGetValue(pair, out var known) || overlap.x * overlap.y > known.x * known.y)
                    widest[pair] = overlap;
            }

            return widest.Select(p => new Tie(p.Key.Item1, p.Key.Item2, p.Value))
                .OrderByDescending(t => t.Overlap.x * t.Overlap.y).ToList();
        }

        /// <summary>Mọi renderer đang bật trong các scene đã nạp, gộp theo tên hai bên, một dòng mỗi loại cặp.</summary>
        public static string Report(float minOverlap = 0.05f)
        {
            var ties = Find(Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None), minOverlap);
            var sb = new StringBuilder().Append("hoà thứ tự vẽ: ").Append(ties.Count).AppendLine(" cặp");
            foreach (var kind in ties.GroupBy(KindOf))
            {
                var worst = kind.First();
                sb.Append("  ").Append(kind.Key).Append(" ×").Append(kind.Count())
                    .Append(" · chồng tới ").Append(worst.Overlap.x.ToString("F2")).Append('×').Append(worst.Overlap.y.ToString("F2"))
                    .Append(" · vd ").Append(PathOf(worst.A.transform)).Append(" ~ ").AppendLine(PathOf(worst.B.transform));
            }
            return sb.ToString();
        }

        #endregion

        #region Class Methods

        private static bool IsDrawn(Renderer renderer)
        {
            if (!renderer.enabled || !renderer.gameObject.activeInHierarchy || renderer.forceRenderingOff || renderer is SpriteMask)
                return false;
            if (renderer is ParticleSystemRenderer)
                return renderer.GetComponent<ParticleSystem>().particleCount > 0;
            return renderer is not SpriteRenderer sprite || (sprite.sprite != null && sprite.color.a > 0f);
        }

        // từ group ngoài cùng vào tới chính renderer
        private static List<Key> ChainOf(Renderer renderer)
        {
            var chain = new List<Key> { new(renderer, renderer.sortingLayerID, renderer.sortingOrder) };
            foreach (var group in renderer.GetComponentsInParent<SortingGroup>())
            {
                if (!group.enabled)
                    continue;
                chain.Add(new Key(group, group.sortingLayerID, group.sortingOrder));
                if (group.sortAtRoot)
                    break;
            }
            chain.Reverse();
            return chain;
        }

        private static bool TrySplit(List<Key> first, List<Key> second, out Component a, out Component b)
        {
            var depth = 0;
            while (first[depth].Owner == second[depth].Owner)
                depth++;
            Key x = first[depth], y = second[depth];
            a = x.Owner;
            b = y.Owner;
            if (x.Layer != y.Layer || x.Order != y.Order)
                return false;
            if (a is Renderer ra && b is Renderer rb && QueueOf(ra) != QueueOf(rb))
                return false;
            // trong một group khoảng cách tới camera không quyết được thứ tự; ngoài cùng thì có
            return depth > 0 || Mathf.Abs(a.transform.position.z - b.transform.position.z) < SameDepth;
        }

        private static int QueueOf(Renderer renderer) => renderer.sharedMaterial != null ? renderer.sharedMaterial.renderQueue : 0;

        private static Vector2 Overlap(Bounds a, Bounds b) => new(
            Mathf.Min(a.max.x, b.max.x) - Mathf.Max(a.min.x, b.min.x),
            Mathf.Min(a.max.y, b.max.y) - Mathf.Max(a.min.y, b.min.y));

        private static string KindOf(Tie tie)
        {
            var names = new[] { NameOf(tie.A), NameOf(tie.B) };
            System.Array.Sort(names, System.StringComparer.Ordinal);
            var (layer, order) = tie.A is SortingGroup g ? (g.sortingLayerID, g.sortingOrder) : (((Renderer)tie.A).sortingLayerID, ((Renderer)tie.A).sortingOrder);
            return $"{SortingLayer.IDToName(layer)} {order}: {names[0]} ~ {names[1]}";
        }

        private static string NameOf(Component component) => InstanceSuffix.Replace(component.name, string.Empty);

        private static string PathOf(Transform node) => node.parent == null ? node.name : PathOf(node.parent) + "/" + node.name;

        #endregion
    }
}
