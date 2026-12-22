using Horcrux.Editor.UI;
using NUnit.Framework;
using UnityEditor;
using UnityEngine.UIElements;

namespace Horcrux.Tests
{
    public class HorcruxThemeTests
    {
        [Test]
        public void Apply_AttachesCoreStyleSheets_RootSkin_AndDefaultAmberAccent()
        {
            var root = new VisualElement();

            HorcruxTheme.Apply(root);

            Assert.GreaterOrEqual(root.styleSheets.count, 2, "Expected HorcruxTokens.uss and HorcruxComponents.uss to attach.");
            Assert.IsTrue(root.ClassListContains("hx-root"));
            Assert.AreEqual(EditorGUIUtility.isProSkin, root.ClassListContains("hx-dark"));
            Assert.AreEqual(!EditorGUIUtility.isProSkin, root.ClassListContains("hx-light"));
            Assert.IsTrue(root.ClassListContains("hx-accent-amber"));
        }

        [Test]
        public void SetAccent_SwitchesAccentClassExclusively()
        {
            var root = new VisualElement();
            HorcruxTheme.Apply(root, HorcruxAccent.Amber);

            HorcruxTheme.SetAccent(root, HorcruxAccent.Coral);

            Assert.IsFalse(root.ClassListContains("hx-accent-amber"));
            Assert.IsTrue(root.ClassListContains("hx-accent-coral"));
            Assert.IsFalse(root.ClassListContains("hx-accent-emerald"));
        }

        [Test]
        public void ApplySkin_TogglesDarkAndLightExclusively()
        {
            var root = new VisualElement();
            HorcruxTheme.ApplySkin(root, isDark: true);
            Assert.IsTrue(root.ClassListContains("hx-dark"));
            Assert.IsFalse(root.ClassListContains("hx-light"));

            HorcruxTheme.ApplySkin(root, isDark: false);
            Assert.IsFalse(root.ClassListContains("hx-dark"));
            Assert.IsTrue(root.ClassListContains("hx-light"));
        }

        [Test]
        public void LoadRelativeStyleSheet_FindsTokensStyleSheet()
        {
            StyleSheet sheet = HorcruxTheme.LoadRelativeStyleSheet("../../Editor/UI/Styles/HorcruxTokens.uss");
            Assert.IsNotNull(sheet);
        }

        [Test]
        public void CreatePillButton_DangerFlag_AddsDangerModifierClass()
        {
            Button btn = HorcruxControls.CreatePillButton("Delete All", null, danger: true);
            Assert.IsTrue(btn.ClassListContains("hx-pill-btn"));
            Assert.IsTrue(btn.ClassListContains("hx-pill-btn--danger"));
        }

        [Test]
        public void CreateSearchField_TogglesClearButton_AndInvokesCallback()
        {
            string observed = null;
            (VisualElement container, TextField field) = HorcruxControls.CreateSearchField(
                "Search...",
                v => observed = v);

            var host = UnityEngine.ScriptableObject.CreateInstance<EditorWindow>();
            try
            {
                host.rootVisualElement.Add(container);
                host.Show();

                Button clearBtn = container.Q<Button>(className: "hx-search__clear");
                Assert.IsNotNull(clearBtn);
                Assert.AreEqual(DisplayStyle.None, clearBtn.style.display.value);

                field.value = "abc";
                Assert.AreEqual("abc", observed);
                Assert.AreEqual(DisplayStyle.Flex, clearBtn.style.display.value);

                field.value = string.Empty;
                Assert.AreEqual(string.Empty, observed);
                Assert.AreEqual(DisplayStyle.None, clearBtn.style.display.value);
            }
            finally
            {
                host.Close();
            }
        }

        [Test]
        public void CreateNotice_And_CreateStatusBar_ApplyExpectedClasses()
        {
            Label warning = HorcruxControls.CreateNotice("Warn", warning: true);
            Assert.IsTrue(warning.ClassListContains("hx-notice"));
            Assert.IsTrue(warning.ClassListContains("hx-notice--warning"));

            (VisualElement bar, Label label) = HorcruxControls.CreateStatusBar("10 entries");
            Assert.IsTrue(bar.ClassListContains("hx-statusbar"));
            Assert.AreEqual("10 entries", label.text);
        }

        [Test]
        public void CreateNotice_Tones_SwitchExclusively()
        {
            Label notice = HorcruxControls.CreateNotice("Err", HorcruxNoticeTone.Error);
            Assert.IsTrue(notice.ClassListContains("hx-notice--error"));
            Assert.IsFalse(notice.ClassListContains("hx-notice--info"));

            HorcruxControls.SetNoticeTone(notice, HorcruxNoticeTone.Info);
            Assert.IsFalse(notice.ClassListContains("hx-notice--error"));
            Assert.IsTrue(notice.ClassListContains("hx-notice--info"));

            HorcruxControls.SetNoticeTone(notice, HorcruxNoticeTone.Success);
            Assert.IsFalse(notice.ClassListContains("hx-notice--info"));
            Assert.IsTrue(notice.ClassListContains("hx-notice--success"));
        }

        [Test]
        public void CreateSegmentedControl_SwitchesActiveSuccessAndDangerClasses()
        {
            var (root, buttons) = HorcruxControls.CreateSegmentedControl(new[] { "Approve", "Reject" }, -1, null);
            Assert.IsTrue(root.ClassListContains("hx-segmented"));
            Assert.AreEqual(2, buttons.Length);

            HorcruxControls.SetSegmentedState(buttons, 0, successIndex: 0, dangerIndex: 1);
            Assert.IsTrue(buttons[0].ClassListContains("hx-segmented__btn--success"));
            Assert.IsFalse(buttons[1].ClassListContains("hx-segmented__btn--danger"));

            HorcruxControls.SetSegmentedState(buttons, 1, successIndex: 0, dangerIndex: 1);
            Assert.IsFalse(buttons[0].ClassListContains("hx-segmented__btn--success"));
            Assert.IsTrue(buttons[1].ClassListContains("hx-segmented__btn--danger"));
        }

        [Test]
        public void CreateFoldoutCard_TogglesBodyVisibility_AndHostsTrailingElement()
        {
            var trailing = new VisualElement { name = "actions" };
            var (card, header, title, body, setExpanded) = HorcruxControls.CreateFoldoutCard("Section", expanded: false, trailing: trailing);
            Assert.IsTrue(card.ClassListContains("hx-card"));
            Assert.AreEqual("Section", title.text);
            Assert.AreEqual(DisplayStyle.None, body.style.display.value);
            Assert.AreSame(header.parent, trailing.parent, "header toggle and trailing actions share the foldout bar");
            Assert.IsTrue(header.parent.ClassListContains("hx-foldout__bar"));

            setExpanded(true);
            Assert.AreEqual(DisplayStyle.Flex, body.style.display.value);

            setExpanded(false);
            Assert.AreEqual(DisplayStyle.None, body.style.display.value);
        }

        [Test]
        public void CheckerboardTexture_IsCachedAndValid()
        {
            var a = HorcruxTheme.CheckerboardTexture;
            var b = HorcruxTheme.CheckerboardTexture;
            Assert.IsNotNull(a);
            Assert.AreEqual(a.GetInstanceID(), b.GetInstanceID());
            Assert.AreEqual(512, a.width);
            Assert.AreEqual(512, a.height);
        }
    }
}
