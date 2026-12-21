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
    }
}
