using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace Horcrux.Editor.UI
{
    public enum HorcruxNoticeTone
    {
        Neutral,
        Info,
        Warning,
        Error,
        Success
    }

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
            string tooltip = null,
            bool danger = false)
        {
            var btn = new Button(onClick) { tooltip = tooltip ?? string.Empty };
            btn.AddToClassList("hx-pill-btn");
            if (primary) btn.AddToClassList("hx-pill-btn--primary");
            if (danger) btn.AddToClassList("hx-pill-btn--danger");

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

        public static (VisualElement Container, TextField Field) CreateSearchField(
            string placeholder,
            Action<string> onValueChanged)
        {
            var container = new VisualElement();
            container.AddToClassList("hx-search");

            Texture2D searchIcon = HorcruxTheme.LoadIcon("d_Search Icon");
            if (searchIcon != null)
            {
                var icon = new VisualElement { pickingMode = PickingMode.Ignore };
                icon.AddToClassList("hx-search__icon");
                icon.style.backgroundImage = new StyleBackground(searchIcon);
                container.Add(icon);
            }

            var field = new TextField { value = string.Empty };
            field.AddToClassList("hx-search__field");
            if (!string.IsNullOrEmpty(placeholder))
                field.textEdition.placeholder = placeholder;
            container.Add(field);

            var clearBtn = new Button(() =>
            {
                field.value = string.Empty;
                field.Focus();
            })
            {
                text = "✕",
                tooltip = "Clear search"
            };
            clearBtn.AddToClassList("hx-search__clear");
            clearBtn.style.display = DisplayStyle.None;
            container.Add(clearBtn);

            field.RegisterCallback<FocusInEvent>(_ => container.AddToClassList("hx-search--focused"));
            field.RegisterCallback<FocusOutEvent>(_ => container.RemoveFromClassList("hx-search--focused"));
            field.RegisterValueChangedCallback(evt =>
            {
                clearBtn.style.display = string.IsNullOrEmpty(evt.newValue) ? DisplayStyle.None : DisplayStyle.Flex;
                onValueChanged?.Invoke(evt.newValue);
            });

            return (container, field);
        }

        public static Label CreateNotice(string text, bool warning = false) =>
            CreateNotice(text, warning ? HorcruxNoticeTone.Warning : HorcruxNoticeTone.Neutral);

        public static Label CreateNotice(string text, HorcruxNoticeTone tone)
        {
            var notice = new Label(text ?? string.Empty);
            notice.AddToClassList("hx-notice");
            SetNoticeTone(notice, tone);
            return notice;
        }

        public static void SetNoticeTone(Label notice, HorcruxNoticeTone tone)
        {
            if (notice == null) return;
            notice.EnableInClassList("hx-notice--info", tone == HorcruxNoticeTone.Info);
            notice.EnableInClassList("hx-notice--warning", tone == HorcruxNoticeTone.Warning);
            notice.EnableInClassList("hx-notice--error", tone == HorcruxNoticeTone.Error);
            notice.EnableInClassList("hx-notice--success", tone == HorcruxNoticeTone.Success);
        }

        public static TextField CreateTextField(string initialValue, Action<string> onChanged, string placeholder = null)
        {
            var field = new TextField { value = initialValue ?? string.Empty };
            field.AddToClassList("hx-field");
            if (!string.IsNullOrEmpty(placeholder))
                field.textEdition.placeholder = placeholder;
            if (onChanged != null)
                field.RegisterValueChangedCallback(evt => onChanged(evt.newValue));
            return field;
        }

        public static TextField CreateMultilineField(string initialValue, Action<string> onChanged, string placeholder = null, bool delayed = false)
        {
            var field = new TextField
            {
                value = initialValue ?? string.Empty,
                multiline = true,
                isDelayed = delayed
            };
            field.AddToClassList("hx-textarea");
            if (!string.IsNullOrEmpty(placeholder))
                field.textEdition.placeholder = placeholder;
            if (onChanged != null)
                field.RegisterValueChangedCallback(evt => onChanged(evt.newValue));
            return field;
        }

        public static Label CreateSectionTitle(string text)
        {
            var label = new Label(text ?? string.Empty);
            label.AddToClassList("hx-section-title");
            return label;
        }

        public static Label CreateFieldLabel(string text, string tooltip = null)
        {
            var label = new Label(text ?? string.Empty) { tooltip = tooltip ?? string.Empty };
            label.AddToClassList("hx-field-label");
            return label;
        }

        public static (VisualElement Root, Button[] Buttons) CreateSegmentedControl(
            string[] labels,
            int initialIndex,
            Action<int> onSelected)
        {
            var root = new VisualElement();
            root.AddToClassList("hx-segmented");
            int count = labels?.Length ?? 0;
            var buttons = new Button[count];
            for (int i = 0; i < count; i++)
            {
                int index = i;
                var btn = new Button(() => onSelected?.Invoke(index)) { text = labels[i] ?? string.Empty };
                btn.AddToClassList("hx-segmented__btn");
                buttons[i] = btn;
                root.Add(btn);
            }
            SetSegmentedState(buttons, initialIndex);
            return (root, buttons);
        }

        public static void SetSegmentedState(Button[] buttons, int activeIndex, int successIndex = -1, int dangerIndex = -1)
        {
            if (buttons == null) return;
            for (int i = 0; i < buttons.Length; i++)
            {
                bool active = i == activeIndex;
                buttons[i].EnableInClassList("hx-segmented__btn--active", active && i != successIndex && i != dangerIndex);
                buttons[i].EnableInClassList("hx-segmented__btn--success", active && i == successIndex);
                buttons[i].EnableInClassList("hx-segmented__btn--danger", active && i == dangerIndex);
            }
        }

        public static (VisualElement Card, VisualElement Header, Label Title, VisualElement Body, Action<bool> SetExpanded) CreateFoldoutCard(
            string title,
            bool expanded,
            Action<bool> onToggled = null,
            VisualElement trailing = null)
        {
            var card = new VisualElement();
            card.AddToClassList("hx-card");

            var bar = new VisualElement();
            bar.AddToClassList("hx-foldout__bar");

            var header = new VisualElement();
            header.AddToClassList("hx-foldout__header");

            var chevron = new Label(expanded ? "▾" : "▸") { pickingMode = PickingMode.Ignore };
            chevron.AddToClassList("hx-foldout__chevron");
            chevron.EnableInClassList("hx-foldout__chevron--open", expanded);
            header.Add(chevron);

            var titleLabel = new Label(title ?? string.Empty) { pickingMode = PickingMode.Ignore };
            titleLabel.AddToClassList("hx-foldout__title");
            header.Add(titleLabel);

            bar.Add(header);
            if (trailing != null) bar.Add(trailing);

            var body = new VisualElement();
            body.AddToClassList("hx-foldout__body");
            body.style.display = expanded ? DisplayStyle.Flex : DisplayStyle.None;

            bool isOpen = expanded;
            void Apply(bool open)
            {
                isOpen = open;
                chevron.text = open ? "▾" : "▸";
                chevron.EnableInClassList("hx-foldout__chevron--open", open);
                body.style.display = open ? DisplayStyle.Flex : DisplayStyle.None;
            }

            header.RegisterCallback<ClickEvent>(_ =>
            {
                Apply(!isOpen);
                onToggled?.Invoke(isOpen);
            });

            card.Add(bar);
            card.Add(body);
            return (card, header, titleLabel, body, Apply);
        }

        public static (VisualElement Bar, Label Label) CreateStatusBar(string initialText = "")
        {
            var bar = new VisualElement();
            bar.AddToClassList("hx-statusbar");

            var label = new Label(initialText ?? string.Empty) { pickingMode = PickingMode.Ignore };
            label.AddToClassList("hx-statusbar__label");
            bar.Add(label);

            return (bar, label);
        }
    }
}
