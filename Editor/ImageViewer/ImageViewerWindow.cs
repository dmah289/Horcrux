using System;
using System.Collections.Generic;
using System.IO;
using Horcrux.Editor.UI;
using UnityEditor;
using UnityEngine;
using UnityEngine.UIElements;

namespace Horcrux.Editor.ImageViewer
{
    /// <summary>
    /// Shows one PNG/JPG from any absolute path (also outside Assets/) at a size the user picks: fitted, wheel zoom around
    /// the cursor, drag to pan, 1:1. Optional boxes in image pixels (origin top-left) are drawn with their labels.
    /// Docs: docs/Editor/ImageViewer.md.
    /// </summary>
    public sealed class ImageViewerWindow : EditorWindow
    {
        static StyleSheet _sheet;

        [SerializeField] string path = "";
        [SerializeField] List<Rect> boxes = new List<Rect>();
        [SerializeField] List<string> labels = new List<string>();
        [SerializeField] float zoom = 1f;
        [SerializeField] Vector2 offset;
        [SerializeField] bool fitted = true;

        Texture2D texture;
        string error = "";
        bool dragging;
        int dragPointerId = -1;
        Vector2 lastPointerPos;
        [NonSerialized] bool uiBuilt; // field private sống qua domain reload, element nó nói tới thì không

        Label fileLabel;
        Label zoomBadge;
        Button fitBtn;
        Button oneToOneBtn;
        VisualElement noticeWrap;
        Label noticeLabel;
        VisualElement viewport;
        VisualElement imageEl;
        VisualElement overlayLayer;
        readonly List<VisualElement> boxEls = new List<VisualElement>();

        /// <summary>Opens (or reuses) the viewer on one image file; boxes are in image pixels, origin top-left.</summary>
        public static void Open(string imagePath, IReadOnlyList<Rect> boxes = null, IReadOnlyList<string> labels = null)
        {
            var window = GetWindow<ImageViewerWindow>("Image");
            window.path = imagePath ?? "";
            window.boxes = boxes == null ? new List<Rect>() : new List<Rect>(boxes);
            window.labels = labels == null ? new List<string>() : new List<string>(labels);
            window.fitted = true;
            window.Load();
            window.SyncView(refit: true);
        }

        void OnEnable()
        {
            minSize = new Vector2(280f, 220f);
            if (path.Length > 0) Load();
            if (uiBuilt) SyncView(refit: fitted);
        }

        void OnDisable() => Unload();

        void Unload()
        {
            if (texture != null) DestroyImmediate(texture);
            texture = null;
        }

        void CreateGUI()
        {
            VisualElement root = rootVisualElement;
            root.Clear();
            HorcruxTheme.Apply(root, HorcruxAccent.Amber);
            _sheet ??= HorcruxTheme.LoadRelativeStyleSheet("ImageViewer.uss");
            if (_sheet != null && !root.styleSheets.Contains(_sheet))
                root.styleSheets.Add(_sheet);

            var topBar = new VisualElement();
            topBar.AddToClassList("hx-topbar");
            topBar.AddToClassList("iv-topbar");

            fileLabel = new Label();
            fileLabel.AddToClassList("iv-file");
            topBar.Add(fileLabel);

            var actions = new VisualElement();
            actions.AddToClassList("iv-actions");

            zoomBadge = HorcruxControls.CreateBadge("100%");
            zoomBadge.AddToClassList("hx-badge--accent");
            actions.Add(zoomBadge);

            fitBtn = HorcruxControls.CreatePillButton("Vừa khung", OnFitClicked);
            actions.Add(fitBtn);

            oneToOneBtn = HorcruxControls.CreatePillButton("1:1", OnOneToOneClicked);
            actions.Add(oneToOneBtn);

            topBar.Add(actions);
            root.Add(topBar);

            noticeWrap = new VisualElement();
            noticeWrap.AddToClassList("iv-notice-wrap");
            noticeLabel = HorcruxControls.CreateNotice("Chưa có ảnh.", HorcruxNoticeTone.Info);
            noticeWrap.Add(noticeLabel);
            root.Add(noticeWrap);

            viewport = new VisualElement();
            viewport.AddToClassList("iv-viewport");

            imageEl = new VisualElement { pickingMode = PickingMode.Ignore };
            imageEl.AddToClassList("iv-image");
            viewport.Add(imageEl);

            overlayLayer = new VisualElement { pickingMode = PickingMode.Ignore };
            overlayLayer.style.position = Position.Absolute;
            overlayLayer.style.left = 0;
            overlayLayer.style.top = 0;
            overlayLayer.style.right = 0;
            overlayLayer.style.bottom = 0;
            viewport.Add(overlayLayer);

            viewport.RegisterCallback<GeometryChangedEvent>(OnViewportResized);
            viewport.RegisterCallback<WheelEvent>(OnWheel);
            viewport.RegisterCallback<PointerDownEvent>(OnPointerDown);
            viewport.RegisterCallback<PointerMoveEvent>(OnPointerMove);
            viewport.RegisterCallback<PointerUpEvent>(OnPointerUp);
            viewport.RegisterCallback<PointerCaptureOutEvent>(OnPointerCaptureOut);

            root.Add(viewport);

            uiBuilt = true;
            SyncView(refit: fitted);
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
            SetZoom(zoom);
        }

        void SetZoom(float value)
        {
            zoom = ImageViewMath.ClampZoom(value);
            if (texture != null) texture.filterMode = zoom >= 2f ? FilterMode.Point : FilterMode.Bilinear;
            if (zoomBadge != null) zoomBadge.text = $"{Mathf.RoundToInt(zoom * 100f)}%";
        }

        void SyncView(bool refit)
        {
            if (!uiBuilt) return;
            bool hasImage = texture != null;
            fileLabel.text = hasImage ? $"{Path.GetFileName(path)}   {texture.width}×{texture.height} px" : "";
            zoomBadge.style.display = hasImage ? DisplayStyle.Flex : DisplayStyle.None;
            fitBtn.SetEnabled(hasImage);
            oneToOneBtn.SetEnabled(hasImage);

            noticeWrap.style.display = hasImage ? DisplayStyle.None : DisplayStyle.Flex;
            viewport.style.display = hasImage ? DisplayStyle.Flex : DisplayStyle.None;
            if (!hasImage)
            {
                noticeLabel.text = error.Length > 0 ? error : "Chưa có ảnh.";
                HorcruxControls.SetNoticeTone(noticeLabel, error.Length > 0 ? HorcruxNoticeTone.Error : HorcruxNoticeTone.Info);
                imageEl.style.backgroundImage = StyleKeyword.None;
                return;
            }

            imageEl.style.backgroundImage = new StyleBackground(texture);
            RebuildBoxElements();

            Vector2 viewSize = ViewportSize();
            if (refit && viewSize.x > 1f && viewSize.y > 1f) Fit(viewSize);
            else ApplyTransform();
        }

        void RebuildBoxElements()
        {
            overlayLayer.Clear();
            boxEls.Clear();
            for (int i = 0; i < boxes.Count; i++)
            {
                var boxEl = new VisualElement { pickingMode = PickingMode.Ignore };
                boxEl.AddToClassList("iv-box");
                string labelText = i < labels.Count ? labels[i] : "";
                if (!string.IsNullOrEmpty(labelText))
                {
                    var lbl = new Label(labelText) { pickingMode = PickingMode.Ignore };
                    lbl.AddToClassList("iv-box__label");
                    boxEl.Add(lbl);
                }
                overlayLayer.Add(boxEl);
                boxEls.Add(boxEl);
            }
        }

        Vector2 ViewportSize()
        {
            Rect r = viewport.contentRect;
            if (r.width > 1f && r.height > 1f) return r.size;
            return new Vector2(Mathf.Max(1f, position.width), Mathf.Max(1f, position.height - 40f));
        }

        void Fit(Vector2 viewSize)
        {
            if (texture == null) return;
            SetZoom(ImageViewMath.FitZoom(new Vector2(texture.width, texture.height), viewSize));
            offset = (viewSize - new Vector2(texture.width, texture.height) * zoom) * 0.5f;
            ApplyTransform();
        }

        void ZoomAround(Vector2 pointInView, float newZoom)
        {
            if (texture == null) return;
            float before = zoom;
            SetZoom(newZoom);
            offset = ImageViewMath.OffsetKeepingPoint(offset, before, zoom, pointInView);
            ApplyTransform();
        }

        void ApplyTransform()
        {
            if (texture == null || imageEl == null) return;
            imageEl.style.left = offset.x;
            imageEl.style.top = offset.y;
            imageEl.style.width = texture.width * zoom;
            imageEl.style.height = texture.height * zoom;

            for (int i = 0; i < boxEls.Count && i < boxes.Count; i++)
            {
                Rect b = boxes[i];
                VisualElement el = boxEls[i];
                el.style.left = offset.x + b.x * zoom;
                el.style.top = offset.y + b.y * zoom;
                el.style.width = b.width * zoom;
                el.style.height = b.height * zoom;
            }
        }

        void OnFitClicked()
        {
            if (texture == null) return;
            fitted = true;
            Fit(ViewportSize());
        }

        void OnOneToOneClicked()
        {
            if (texture == null) return;
            fitted = false;
            ZoomAround(ViewportSize() * 0.5f, 1f);
        }

        void OnViewportResized(GeometryChangedEvent evt)
        {
            if (texture != null && fitted && evt.newRect.width > 1f && evt.newRect.height > 1f)
                Fit(evt.newRect.size);
        }

        void OnWheel(WheelEvent evt)
        {
            if (texture == null) return;
            fitted = false;
            ZoomAround(evt.localMousePosition, zoom * (evt.delta.y > 0 ? 1f / 1.15f : 1.15f));
            evt.StopPropagation();
        }

        void OnPointerDown(PointerDownEvent evt)
        {
            if (texture == null || (evt.button != 0 && evt.button != 2)) return;
            dragging = true;
            dragPointerId = evt.pointerId;
            lastPointerPos = evt.localPosition;
            viewport.CapturePointer(dragPointerId);
            evt.StopPropagation();
        }

        void OnPointerMove(PointerMoveEvent evt)
        {
            if (!dragging || evt.pointerId != dragPointerId || texture == null) return;
            Vector2 pos = evt.localPosition;
            Vector2 delta = pos - lastPointerPos;
            lastPointerPos = pos;
            fitted = false;
            offset += delta;
            ApplyTransform();
            evt.StopPropagation();
        }

        void OnPointerUp(PointerUpEvent evt)
        {
            if (!dragging || evt.pointerId != dragPointerId) return;
            dragging = false;
            viewport.ReleasePointer(dragPointerId);
            dragPointerId = -1;
            evt.StopPropagation();
        }

        void OnPointerCaptureOut(PointerCaptureOutEvent evt)
        {
            dragging = false;
            dragPointerId = -1;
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
