using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Editor.ImageViewer
{
    /// <summary>
    /// Shows one PNG/JPG from any absolute path (also outside Assets/) at a size the user picks: fitted, wheel zoom around
    /// the cursor, drag to pan, 1:1. Optional boxes in image pixels (origin top-left) are drawn with their labels.
    /// Docs: docs/Editor/ImageViewer.md.
    /// </summary>
    public sealed class ImageViewerWindow : EditorWindow
    {
        const float ToolbarHeight = 21f;
        static readonly Color Background = new Color(0.16f, 0.16f, 0.16f);
        static readonly Color BoxColour = new Color(1f, 0.8f, 0.15f);
        static readonly Color LabelBack = new Color(0f, 0f, 0f, 0.6f);
        static readonly GUILayoutOption[] ButtonWidth = { GUILayout.Width(72) };

        [SerializeField] string path = "";
        [SerializeField] List<Rect> boxes = new List<Rect>();
        [SerializeField] List<string> labels = new List<string>();
        [SerializeField] float zoom = 1f;
        [SerializeField] Vector2 offset;
        [SerializeField] bool fitted = true;

        Texture2D texture;
        string error = "", fileText = "", zoomText = "";
        Vector2 lastViewSize;
        GUIStyle labelStyle;
        readonly List<float> labelWidths = new List<float>();

        /// <summary>Opens (or reuses) the viewer on one image file; boxes are in image pixels, origin top-left.</summary>
        public static void Open(string imagePath, IReadOnlyList<Rect> boxes = null, IReadOnlyList<string> labels = null)
        {
            var window = GetWindow<ImageViewerWindow>("Image");
            window.path = imagePath ?? "";
            window.boxes = boxes == null ? new List<Rect>() : new List<Rect>(boxes);
            window.labels = labels == null ? new List<string>() : new List<string>(labels);
            window.fitted = true;
            window.labelWidths.Clear();
            window.lastViewSize = Vector2.zero;
            window.Load();
            window.Repaint();
        }

        void OnEnable()
        {
            if (path.Length > 0) Load();
        }

        void OnDisable() => Unload();

        void Unload()
        {
            if (texture != null) DestroyImmediate(texture);
            texture = null;
        }

        void Load()
        {
            Unload();
            error = "";
            if (!File.Exists(path))
            {
                error = $"Không có file: {path}";
                return;
            }
            texture = new Texture2D(2, 2) { hideFlags = HideFlags.HideAndDontSave };
            if (!texture.LoadImage(File.ReadAllBytes(path)))
            {
                Unload();
                error = $"Không đọc được ảnh: {path}";
                return;
            }
            titleContent = new GUIContent(Path.GetFileName(path));
            fileText = $"{Path.GetFileName(path)}   {texture.width}×{texture.height} px";
            SetZoom(zoom);
        }

        void SetZoom(float value)
        {
            zoom = ImageViewMath.ClampZoom(value);
            zoomText = $"{Mathf.RoundToInt(zoom * 100f)}%";
            if (texture != null) texture.filterMode = zoom >= 2f ? FilterMode.Point : FilterMode.Bilinear;
        }

        void OnGUI()
        {
            if (labelStyle == null)
            {
                labelStyle = new GUIStyle(EditorStyles.whiteMiniLabel) { padding = new RectOffset(2, 2, 0, 0) };
                labelWidths.Clear();
            }
            if (labelWidths.Count != labels.Count) MeasureLabels();
            var view = new Rect(0, ToolbarHeight, position.width, Mathf.Max(1f, position.height - ToolbarHeight));
            if (texture != null && fitted && view.size != lastViewSize) Fit(view.size);
            lastViewSize = view.size;
            DrawToolbar(view.size);
            if (texture == null)
            {
                EditorGUILayout.HelpBox(error.Length > 0 ? error : "Chưa có ảnh.", MessageType.Info);
                return;
            }
            HandleInput(view);
            if (Event.current.type != EventType.Repaint) return;
            EditorGUI.DrawRect(view, Background);
            GUI.BeginClip(view);
            var image = new Rect(offset.x, offset.y, texture.width * zoom, texture.height * zoom);
            GUI.DrawTexture(image, texture, ScaleMode.StretchToFill);
            for (int i = 0; i < boxes.Count; i++) DrawBox(boxes[i], i < labels.Count ? labels[i] : "", i);
            GUI.EndClip();
        }

        // Labels change only on Open, so their widths are measured once instead of on every repaint.
        void MeasureLabels()
        {
            labelWidths.Clear();
            foreach (var label in labels) labelWidths.Add(labelStyle.CalcSize(new GUIContent(label)).x);
        }

        void DrawToolbar(Vector2 viewSize)
        {
            using (new EditorGUILayout.HorizontalScope(EditorStyles.toolbar))
            {
                GUILayout.Label(fileText, EditorStyles.toolbarButton);
                GUILayout.FlexibleSpace();
                GUILayout.Label(zoomText, EditorStyles.toolbarButton);
                using (new EditorGUI.DisabledScope(texture == null))
                {
                    if (GUILayout.Button("Vừa khung", EditorStyles.toolbarButton, ButtonWidth))
                    {
                        fitted = true;
                        Fit(viewSize);
                    }
                    if (GUILayout.Button("1:1", EditorStyles.toolbarButton, ButtonWidth))
                    {
                        fitted = false;
                        ZoomAround(viewSize * 0.5f, 1f);
                    }
                }
            }
        }

        void Fit(Vector2 viewSize)
        {
            SetZoom(ImageViewMath.FitZoom(new Vector2(texture.width, texture.height), viewSize));
            offset = (viewSize - new Vector2(texture.width, texture.height) * zoom) * 0.5f;
        }

        void ZoomAround(Vector2 pointInView, float newZoom)
        {
            float before = zoom;
            SetZoom(newZoom);
            offset = ImageViewMath.OffsetKeepingPoint(offset, before, zoom, pointInView);
        }

        // A pan only follows a drag that began with a MouseDown inside the view.
        bool dragging;

        void HandleInput(Rect view)
        {
            var e = Event.current;
            if (e.type == EventType.MouseUp) dragging = false;
            if (!view.Contains(e.mousePosition) && e.type != EventType.MouseDrag) return;
            var local = e.mousePosition - view.position;
            switch (e.type)
            {
                case EventType.ScrollWheel:
                    fitted = false;
                    ZoomAround(local, zoom * (e.delta.y > 0 ? 1f / 1.15f : 1.15f));
                    e.Use();
                    break;
                case EventType.MouseDown when e.button == 0 || e.button == 2:
                    dragging = true;
                    break;
                case EventType.MouseDrag when dragging && (e.button == 0 || e.button == 2):
                    fitted = false;
                    offset += e.delta;
                    e.Use();
                    break;
                case EventType.Repaint:
                    EditorGUIUtility.AddCursorRect(view, MouseCursor.Pan);
                    break;
            }
        }

        void DrawBox(Rect box, string label, int index)
        {
            var r = new Rect(offset.x + box.x * zoom, offset.y + box.y * zoom, box.width * zoom, box.height * zoom);
            EditorGUI.DrawRect(new Rect(r.x, r.y, r.width, 2), BoxColour);
            EditorGUI.DrawRect(new Rect(r.x, r.yMax - 2, r.width, 2), BoxColour);
            EditorGUI.DrawRect(new Rect(r.x, r.y, 2, r.height), BoxColour);
            EditorGUI.DrawRect(new Rect(r.xMax - 2, r.y, 2, r.height), BoxColour);
            if (label.Length == 0) return;
            var labelRect = new Rect(r.x + 2, r.y + 2, labelWidths[index], 14f);
            EditorGUI.DrawRect(labelRect, LabelBack);
            GUI.Label(labelRect, label, labelStyle);
        }
    }

    /// <summary>The viewer's zoom arithmetic, kept apart so it can be tested without a window.</summary>
    public static class ImageViewMath
    {
        public const float MinZoom = 0.02f, MaxZoom = 32f;

        public static float ClampZoom(float zoom) => Mathf.Clamp(zoom, MinZoom, MaxZoom);

        /// <summary>The largest zoom at which the whole image fits the view.</summary>
        public static float FitZoom(Vector2 imageSize, Vector2 viewSize) =>
            imageSize.x <= 0 || imageSize.y <= 0 ? 1f : ClampZoom(Mathf.Min(viewSize.x / imageSize.x, viewSize.y / imageSize.y));

        /// <summary>The image offset after a zoom change that keeps the image pixel under <paramref name="point"/> in place.</summary>
        public static Vector2 OffsetKeepingPoint(Vector2 offset, float oldZoom, float newZoom, Vector2 point) =>
            point - (point - offset) / oldZoom * newZoom;
    }
}
