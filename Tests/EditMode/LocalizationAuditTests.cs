using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Horcrux.Editor.Localization;
using LightSide;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Horcrux.Tests
{
    /// <summary>
    /// Phép soát trên file chữ đã nhập: ký tự font không có, câu tràn khung. Nhãn thử không cần component key riêng: ô chữ của chính
    /// UniText mang <see cref="TextAreaAttribute"/>, nên chữ đang nằm trên nhãn là key.
    /// </summary>
    public sealed class LocalizationAuditTests
    {
        private const string Folder = "Assets/HorcruxLocalizationAuditTestTemp";
        private const string StackPath = Folder + "/Stack.asset";
        private const string FontPath = Folder + "/Font.asset";

        private string _source;

        [SetUp]
        public void SetUp()
        {
            _source = Array.Find(Font.GetPathsToOSFonts(), path => Path.GetFileName(path).Equals("arial.ttf", StringComparison.OrdinalIgnoreCase));
            if (_source == null)
                Assert.Ignore("máy không có arial.ttf");

            AssetDatabase.CreateFolder("Assets", Path.GetFileName(Folder));
            // Chỉ chữ thường: bản viết hoa là ca riêng của FindUndrawableTexts.
            LocalizationFonts.Save(FontPath, UniTextFontEditorUtility.Subset(File.ReadAllBytes(_source), "abcdefghijklmnopqrstuvwxyz ".Select(letter => (int)letter)));
            var stack = ScriptableObject.CreateInstance<UniTextFontStack>();
            stack.Families.Add(new FontFamily("Main", AssetDatabase.LoadAssetAtPath<UniTextFont>(FontPath)));
            AssetDatabase.CreateAsset(stack, StackPath);
        }

        [TearDown]
        public void TearDown() => AssetDatabase.DeleteAsset(Folder);

        [Test]
        public void FindUndrawableCharacterSets_NamesTheFontAndWhatItLacks()
        {
            var project = new Project(new LocalizationFont(FontPath, _source, new[] { "fr" }, "abcéé"),
                new LocalizationFont(Folder + "/None.asset", _source, new[] { "de" }, "a"));

            CollectionAssert.AreEqual(new[] { FontPath + ": é", "không có file font: " + Folder + "/None.asset" },
                LocalizationAudit.FindUndrawableCharacterSets(project));
            CollectionAssert.IsEmpty(LocalizationAudit.FindUndrawableCharacterSets(new Project(new LocalizationFont(FontPath, _source, new[] { "fr" }, "a\nb"))));
        }

        [Test]
        public void FindUndrawablePrices_ListsEachMissingSignOnce()
        {
            string missing = LocalizationAudit.FindUndrawablePrices(new Project()).Single();

            foreach (string sign in new[] { "$", "₫", "č", "ł" })
                Assert.AreEqual(1, missing.Split(new[] { sign }, StringSplitOptions.None).Length - 1, sign);
            StringAssert.DoesNotContain("a", missing.Substring(StackPath.Length));
        }

        [Test]
        public void FindUndrawableTexts_AlsoTriesUpperCase_AndSkipsTags()
        {
            WriteTexts("en", ("menu.go", "go"));
            WriteTexts("fr", ("menu.go", "<B>ab</B>"));

            CollectionAssert.AreEqual(new[] { "en · menu.go: GO", "fr · menu.go: AB" }, LocalizationAudit.FindUndrawableTexts(new Project()));
        }

        // Đối chứng đã chạy: bỏ FillScreen, hay bỏ Show, thì đỏ.
        [Test]
        public void LabelFit_SameKeyInTwoFrames_OnlyTheNarrowOneIsReported()
        {
            WriteTexts("en", ("menu.go", "mm"), ("mm", "mm"));
            WriteTexts("fr", ("menu.go", "mmmmmm"), ("mm", "mmmmmm"));
            SavePrefab("wide", root => AddLabel(root, "menu.go", 400));
            SavePrefab("narrow", root => AddLabel(root, "menu.go", 100));
            // Nhãn tắt đã ghi sẵn đúng câu gốc (ở đây key trùng câu): gán lại cùng câu là UniText không làm gì, không có dữ liệu để đo.
            SavePrefab("hidden", root => AddLabel(root, "mm", 80).gameObject.SetActive(false));
            SavePrefab("stretched", root =>
            {
                root.anchorMin = Vector2.zero;
                root.anchorMax = Vector2.one;
                root.sizeDelta = new Vector2(-960, 0); // còn 120 ở màn rộng 1080
                RectTransform label = AddLabel(root, "menu.go", 0);
                label.anchorMin = Vector2.zero;
                label.anchorMax = Vector2.one;
                label.sizeDelta = Vector2.zero;
            });
            string written = File.ReadAllText(Folder + "/narrow.prefab");

            var audit = new LabelFitAudit(new Project(), typeof(TextAreaAttribute), new Vector2(1080, 1920), 0.8f);
            audit.CheckPrefabs(Folder);

            Assert.AreEqual(4, audit.MeasuredCount);
            CollectionAssert.AreEquivalent(new[] { "hidden", "narrow", "stretched" }, audit.Problems.Select(problem => Path.GetFileNameWithoutExtension(problem.Split(' ')[0])));
            foreach (string problem in audit.Problems)
                StringAssert.IsMatch(@"› label · (menu\.go|mm) · fr: mmmmmm \| size \d\d%$", problem);
            Assert.AreEqual(written, File.ReadAllText(Folder + "/narrow.prefab"), "prefab không bị lưu");
        }

        [Test]
        public void LabelFit_SameResultOnSameLabel_IsReportedOnce()
        {
            WriteTexts("en", ("menu.go", "mm"));
            WriteTexts("fr", ("menu.go", "mmmmmm"));
            SavePrefab("first", root => AddLabel(root, "menu.go", 100));
            SavePrefab("second", root => AddLabel(root, "menu.go", 100));

            var audit = new LabelFitAudit(new Project(), typeof(TextAreaAttribute), new Vector2(1080, 1920), 0.8f);
            audit.CheckPrefabs(Folder);

            Assert.AreEqual(2, audit.MeasuredCount);
            Assert.AreEqual(1, audit.Problems.Count);
        }

        [Test]
        public void LabelFit_UnknownKey_IsNotCountedAsMeasured()
        {
            WriteTexts("en", ("menu.go", "mm"));
            SavePrefab("other", root => AddLabel(root, "menu.lost", 100));

            var audit = new LabelFitAudit(new Project(), typeof(TextAreaAttribute), new Vector2(1080, 1920), 0.8f);
            audit.CheckPrefabs(Folder);

            Assert.AreEqual(0, audit.MeasuredCount);
        }

        // Bản ghi của hai lượt Play: dòng không đo được, dòng ngoài bảng, nhãn chỉ có ở một lượt thì không so.
        [Test]
        public void CompareSizes_PairsTheSameLabelOfTheSameScreen()
        {
            string source = Folder + "/en.tsv", translated = Folder + "/fr.tsv";
            File.WriteAllLines(source, new[]
            {
                "home\tbảng\troot/list/name\tGo\t0/0\t1.000\t\t",
                "home\tbảng\troot/list/name\tStop\t0/1\t0.500\toverflow\t",
                "home\tngoài\troot/clock\t12h\t0/2\t1.000\t\t",
                "home\tbảng\tpack\tTitle\t\t\t\t",
            });
            File.WriteAllLines(translated, new[]
            {
                "home\tbảng\troot/list/name\tAllez\t0/0\t0.610\t\tč",
                "home\tbảng\troot/list/name\tArrêt\t0/1\t0.450\toverflow\t",
                "home\tngoài\troot/clock\t12h\t0/2\t0.100\t\t",
                "home\tbảng\tpack\tTitre\t\t\t\t",
                "shop\tbảng\troot/list/name\tAllez\t0/0\t0.100\t\t",
            });

            CollectionAssert.AreEqual(new[] { "home · root/list/name · Allez | size 61% | missing č" },
                LocalizationProbe.CompareSizes(source, translated, 0.8f, out int compared));
            Assert.AreEqual(2, compared);
        }

        private static void WriteTexts(string language, params (string Key, string Text)[] texts) =>
            File.WriteAllLines($"{Folder}/{language}.txt", texts.Select(text => text.Key + "\t" + text.Text));

        private static void SavePrefab(string name, Action<RectTransform> build)
        {
            var root = new GameObject(name, typeof(RectTransform));
            try
            {
                build((RectTransform)root.transform);
                PrefabUtility.SaveAsPrefabAsset(root, $"{Folder}/{name}.prefab");
            }
            finally
            {
                Object.DestroyImmediate(root);
            }
        }

        private static RectTransform AddLabel(RectTransform parent, string key, float width)
        {
            var label = new GameObject("label", typeof(RectTransform)).AddComponent<UniText>();
            label.transform.SetParent(parent, false);
            ((RectTransform)label.transform).sizeDelta = new Vector2(width, 60);
            var fields = new SerializedObject(label);
            fields.FindProperty("text").stringValue = key;
            fields.FindProperty("font").objectReferenceValue = AssetDatabase.LoadAssetAtPath<UniTextFont>(FontPath);
            fields.FindProperty("autoSize").boolValue = true;
            fields.FindProperty("minFontSize").floatValue = 10;
            fields.FindProperty("maxFontSize").floatValue = 40;
            fields.ApplyModifiedPropertiesWithoutUndo();
            return (RectTransform)label.transform;
        }

        private sealed class Project : ALocalizationImportProject
        {
            public Project(params LocalizationFont[] fonts) => Fonts = fonts;

            public override string FallbackCode => "en";
            public override IReadOnlyList<string> LanguageCodes { get; } = new[] { "en", "fr" };
            public override string SheetPath => Folder + "/sheet.csv";
            public override string TextFolder => Folder;
            public override string ConstantsPath => Folder + "/Keys.cs";
            public override string ConstantsNamespace => "Sample.Keys";
            public override string FontStackPath => StackPath;
            public override IReadOnlyList<LocalizationFont> Fonts { get; }

            public override bool TryRead(string written, out string text, out string problem)
            {
                text = written;
                problem = "";
                return true;
            }
        }
    }
}
