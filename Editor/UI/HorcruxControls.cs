using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace Horcrux.Editor.UI
{
    /// <summary>
    /// Factories for standardized Horcrux Editor UI Toolkit primitives styled by <c>HorcruxComponents.uss</c>.
    /// </summary>
    public static class HorcruxControls
    {
        public static Button CreatePillButton(
            string text,
            Action onClick,
            bool primary = false,
            string iconName = null,
            string tooltip = null)
        {
            var btn = new Button(onClick) { tooltip = tooltip ?? string.Empty };
            btn.AddToClassList("hx-pill-btn");
            if (primary) btn.AddToClassList("hx-pill-btn--primary");

            Texture2D iconTex = HorcruxTheme.LoadIcon(iconName);
            if (iconTex != null)
            {
                var icon = new VisualElement { pickingMode = PickingMode.Ignore };
                icon.AddToClassList("hx-pill-btn__icon");
                icon.style.backgroundImage = new StyleBackground(iconTex);
                btn.Add(icon);
            }

            var label = new Label(text) { pickingMode = PickingMode.Ignore };
            label.AddToClassList("hx-pill-btn__label");
            btn.Add(label);
            return btn;
        }

        public static (Button Button, Label Label) CreateDropdownPill(
            string text,
            Action onClick,
            string tooltip = null)
        {
            var btn = new Button(onClick) { tooltip = tooltip ?? string.Empty };
            btn.AddToClassList("hx-pill-btn");

            var label = new Label(text) { pickingMode = PickingMode.Ignore };
            label.AddToClassList("hx-pill-btn__label");
            btn.Add(label);

            var caret = new Label("▾") { pickingMode = PickingMode.Ignore };
            caret.AddToClassList("hx-pill-btn__caret");
            btn.Add(caret);

            return (btn, label);
        }

        public static Button CreateIconButton(
            string iconName,
            string glyphFallback,
            string tooltip,
            Action onClick,
            bool danger = false)
        {
            var btn = new Button(onClick) { tooltip = tooltip ?? string.Empty };
            btn.AddToClassList("hx-icon-btn");
            if (danger) btn.AddToClassList("hx-icon-btn--danger");

            Texture2D iconTex = HorcruxTheme.LoadIcon(iconName);
            if (iconTex != null)
            {
                var img = new VisualElement { pickingMode = PickingMode.Ignore };
                img.AddToClassList("hx-icon-btn__img");
                img.style.backgroundImage = new StyleBackground(iconTex);
                btn.Add(img);
            }
            else
            {
                btn.text = glyphFallback ?? string.Empty;
            }

            return btn;
        }

        public static Label CreateBadge(string text)
        {
            var badge = new Label(text) { pickingMode = PickingMode.Ignore };
            badge.AddToClassList("hx-badge");
            return badge;
        }

        public static Label CreateEmptyHint(string text)
        {
            var hint = new Label(text) { pickingMode = PickingMode.Ignore };
            hint.AddToClassList("hx-empty-hint");
            return hint;
        }

        public static TextField CreateDelayedTextField(string initialValue, Action<string> onCommit)
        {
            var field = new TextField
            {
                value = initialValue ?? string.Empty,
                isDelayed = true
            };
            field.AddToClassList("hx-field");
            if (onCommit != null)
                field.RegisterValueChangedCallback(evt => onCommit(evt.newValue));
            return field;
        }
    }
}
