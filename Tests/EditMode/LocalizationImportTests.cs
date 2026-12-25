using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using Horcrux.Editor.Localization;
using LightSide;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace Horcrux.Tests
{
    /// <summary>
    /// The translation importer from a CSV on disk to the files it writes. Each rejected or warned sheet differs from a clean
    /// one by a single change.
    /// </summary>
    public sealed class LocalizationImportTests
    {
        private const string Clean =
            "key,en,context,fr,de\n" +
            "menu.play.title,Play,,Jouer,Spielen\n" +
            "shop.price.label,Buy {0} <b>now</b>,,Acheter {0} <b>vite</b>,Kaufe {0} <b>jetzt</b>\n" +
            "item.1,Chair,a seat,Chaise,Stuhl\n" +
            "item.2,Table,,Table,Tisch\n";

        private const string FontFolder = "Assets/HorcruxLocalizationFontTemp";
        private const string MainFontPath = FontFolder + "/Main.asset";
        private const string StackPath = FontFolder + "/Stack.asset";
        private const string LanguageFontPath = FontFolder + "/Cyrillic.asset";

        private string _root;
        private Project _project;

        [SetUp]
        public void SetUp()
        {
            _root = Path.Combine(Path.GetTempPath(), "LocalizationImportTests_" + Guid.NewGuid().ToString("N")).Replace('\\', '/');
            Directory.CreateDirectory(_root);
            _project = new Project(_root);
        }

        [TearDown]
        public void TearDown()
        {
            Directory.Delete(_root, true);
            AssetDatabase.DeleteAsset(FontFolder);
        }

        #region Import

        [Test]
        public void CleanSheet_HasNoFinding_AndWritesSortedFilesAndConstants()
        {
            LocalizationImportPlan plan = Import(Clean);

            Assert.That(plan.Issues.All, Is.Empty);
            Assert.That(Written(), Is.EquivalentTo(new[] { "Code/TextKeys.cs", "Texts/de.txt", "Texts/en.txt", "Texts/fr.txt" }));
            Assert.That(Text("fr"), Is.EqualTo(
                "item.1\tChaise\nitem.2\tTable\nmenu.play.title\tJouer\nshop.price.label\tAcheter {0} <b>vite</b>\n"));
            Assert.That(File.ReadAllText(_project.ConstantsPath), Does.Contain("namespace Sample.Keys"));
            Assert.That(File.ReadAllText(_project.ConstantsPath), Does.Contain(
                "    public static class TextKeys\n    {\n" +
                "        public const string MenuPlayTitle = \"menu.play.title\";\n" +
                "        public const string ShopPriceLabel = \"shop.price.label\";\n    }\n"));
            Assert.That(File.ReadAllBytes(_project.TextFolder + "/en.txt")[0], Is.EqualTo((byte)'i'), "no byte order mark");
        }

        [Test]
        public void LineBreaks_AreWrittenEscaped()
        {
            Import(Clean.Replace("Stuhl", "\"Holz,\r\nSt-\nuhl\""));

            Assert.That(Text("de"), Does.Contain(@"item.1" + "\t" + @"Holz,\nSt-\nuhl" + "\n"));
        }

        [Test]
        public void SameSheetAgain_ChangesNothing_EvenWithWindowsLineEndsOnDisk()
        {
            Import(Clean);
            foreach (string path in Directory.GetFiles(_root, "*.*", SearchOption.AllDirectories).Where(path => !path.EndsWith(".csv")))
                File.WriteAllText(path, File.ReadAllText(path).Replace("\n", "\r\n"));

            Assert.That(Check(Clean).Files, Is.Empty);
        }

        [Test]
        public void MovingRowsAndColumns_ChangesNothing()
        {
            Import(Clean);
            string[] rows = Clean.TrimEnd('\n').Split('\n').Select(row =>
            {
                string[] cells = row.Split(',');
                return string.Join(",", cells[4], cells[2], cells[0], cells[3], cells[1]);
            }).ToArray();

            Assert.That(Check(string.Join("\n", rows.Take(1).Concat(rows.Skip(1).Reverse()))).Files, Is.Empty);
        }

        #endregion

        #region Blocking

        [TestCase(",", ";", "phân cách bằng dấu phẩy")]
        [TestCase("Jouer", "\"Jouer", "CSV hỏng dấu ngoặc kép")]
        [TestCase("Jouer", "\"Jouer\"x", "CSV hỏng dấu ngoặc kép")]
        [TestCase("key,en", "name,en", "thiếu cột \"key\"")]
        [TestCase("key,en", "key,english", "thiếu cột \"en\"")]
        [TestCase("fr,de", "fr,FR", "cột \"fr\" có 2 lần")]
        [TestCase("item.2,", "item.1,", "dòng 5 · item.1: key đã có ở dòng 4")]
        [TestCase("item.2,", ",", "dòng 5: có chữ mà ô key trống")]
        [TestCase("item.2,", "Item 2,", "dòng 5 · Item 2: key phải có dạng")]
        [TestCase("item.2,", "item.2 ,", "key phải có dạng")]
        [TestCase("Play,", ",", "dòng 2 · menu.play.title · en: câu gốc trống")]
        [TestCase("Tisch", "Tisch,more", "ngoài các cột")]
        [TestCase("Tisch", "Ti\tsch", "ký tự tab")]
        [TestCase("Tisch", @"Ti\tsch", "dòng 5 · item.2 · de: game không đọc được câu này: unknown escape")]
        [TestCase("Acheter {0}", "Acheter", "dòng 3 · shop.price.label · fr: tham số (không có) khác câu gốc {0}")]
        [TestCase("Acheter {0}", "Acheter {1}", "tham số {1} khác câu gốc {0}")]
        [TestCase("Acheter {0}", "Acheter {0} {", "dấu { } viết hỏng")]
        [TestCase("Buy {0}", "Buy {0} {", "shop.price.label · en: dấu { } viết hỏng")]
        [TestCase("<b>vite</b>", "vite", "thẻ (không có) khác câu gốc </b> <b>")]
        [TestCase("<b>vite</b>", "<b>vite<b>", "thẻ <b> <b> khác câu gốc")]
        [TestCase("item.2,", "menu.play_title,", "hằng số MenuPlayTitle trùng với menu.play.title")]
        [TestCase("item.2,", "text.keys,", "hằng số TextKeys trùng với tên class")]
        [TestCase("Tisch", "STUHL", "\"STUHL\" trùng với item.1 ở dòng 4")]
        [TestCase("Tisch", @"St-\nuhl", "trùng với item.1")]
        [TestCase("Tisch", "St\u2060uhl", "trùng với item.1")]
        public void BrokenSheet_IsBlocked_AndNoFileChanges(string from, string to, string expected)
        {
            Assert.That(Clean, Does.Contain(from));
            AssertBlocked(Encoding.UTF8.GetBytes(Clean.Replace(from, to)), expected);
        }

        [TestCase("", "không có dòng nào")]
        [TestCase("key,en\n", "không có dòng nào dùng được")]
        public void SheetWithoutRows_IsBlocked(string csv, string expected) => AssertBlocked(Encoding.UTF8.GetBytes(csv), expected);

        [Test]
        public void OtherEncoding_IsBlocked() =>
            AssertBlocked(Encoding.GetEncoding("iso-8859-1").GetBytes(Clean.Replace("Tisch", "Tür")), "không phải UTF-8");

        [Test]
        public void MissingFile_IsBlocked()
        {
            LocalizationImportPlan plan = LocalizationImport.CheckFile(_root + "/nope.csv", _project);

            Assert.That(Messages(plan, LocalizationSeverity.Blocking), Has.Some.Contains("không mở được file"));
            Assert.That(plan.Files, Is.Empty);
        }

        [Test]
        public void FindingOfTheProject_IsBlocked()
        {
            _project.OwnFinding = "does not fit its frame";
            AssertBlocked(Encoding.UTF8.GetBytes(Clean), "does not fit its frame");
        }

        #endregion

        #region Warnings

        [TestCase("Tisch", " Tisch", "dòng 5 · item.2 · de: thừa khoảng trắng")]
        [TestCase("Tisch", "Stühl", "\"Stühl\" chỉ khác \"Stuhl\" (item.1, dòng 4)")]
        [TestCase("Tisch", "", "de: chưa dịch 1/4 câu: item.2")]
        [TestCase("Table,,", "Desk,,", "item.2 · en: bảng ghi \"Desk\", game đang dùng \"Table\"")]
        [TestCase("item.2,", "item.9,", "bảng thiếu 1 dòng game cần, bấm \"Thêm dòng còn thiếu\": item.2")]
        [TestCase("fr,de", "fr,it", "it: ngôn ngữ chưa khai trong game")]
        [TestCase("fr,de", "fr,it", "de: bảng không có cột này")]
        [TestCase("context", "Old notes", "cột thứ 3 \"Old notes\" không phải key, context hay mã ngôn ngữ")]
        public void OddSheet_IsWarnedAbout_ButStillImports(string from, string to, string expected)
        {
            Assert.That(Clean, Does.Contain(from));
            AssertWarned(Clean.Replace(from, to), expected);
        }

        [TestCase(0x200B, "U+200B", Description = "zero width space")]
        [TestCase(0x00AD, "U+00AD", Description = "soft hyphen")]
        public void InvisibleCharacter_IsWarnedAbout(int symbol, string name) =>
            AssertWarned(Clean.Replace("Tisch", "Ti" + (char)symbol + "sch"), "có ký tự không nhìn thấy " + name);

        // Ký tự duy nhất cấm xuống dòng ở chữ không có dấu cách, nên người dịch gõ nó có chủ ý.
        [Test]
        public void WordJoiner_IsNotWarnedAbout()
        {
            LocalizationImportPlan plan = Check(Clean.Replace("Tisch", "Ti\u2060sch"));
            Assert.That(plan.Issues.All.Select(issue => issue.ToString()), Has.None.Contains("U+2060"));
        }

        [Test]
        public void UnknownLanguageWithoutTexts_WritesNoFile()
        {
            string csv = string.Join("\n", Clean.TrimEnd('\n').Split('\n').Select((row, i) => row + (i == 0 ? ",it" : ",")));
            AssertWarned(csv, "it: chưa dịch câu nào, không ghi file");

            Assert.That(File.Exists(_project.TextFolder + "/it.txt"), Is.False);
        }

        [Test]
        public void TextsTheSheetNoLongerHas_AreWarnedAbout()
        {
            Import(Clean);
            AssertWarned(Clean.Replace("item.2,Table,,Table,Tisch\n", ""), "1 key đang có trong game mà bảng không có, nhập là mất: item.2");

            Import(Clean);
            AssertWarned(Clean.Replace("Tisch", ""), "de: 1 câu đã dịch trong game mà ô trong bảng trống, nhập là mất: item.2");
        }

        [Test]
        public void ContextCanOfferAnotherArgument_ButTheAmountStaysTheSame()
        {
            string offered = Clean.Replace("<b>now</b>,,", "<b>now</b>,use {1} for a capital letter,");

            Assert.That(Check(offered.Replace("Kaufe {0}", "Kaufe {1}")).Issues.All, Is.Empty);
            AssertBlocked(Encoding.UTF8.GetBytes(offered.Replace("Kaufe {0}", "Kaufe {0} {1}")), "tham số {0} {1} khác câu gốc {0}, context cho thêm {1}");
            AssertBlocked(Encoding.UTF8.GetBytes(offered.Replace("Kaufe {0}", "Kaufe {2}")), "tham số {2} khác câu gốc {0}");
        }

        [Test]
        public void OutdatedTranslation_IsRemembered_UntilItChanges()
        {
            const string expected = "item.1 · fr: câu gốc đã đổi từ \"Chair\" sang \"Armchair\" mà bản dịch \"Chaise\" chưa đổi";
            string changed = Clean.Replace("Chair", "Armchair");
            Import(Clean);

            Assert.That(Messages(Import(changed), LocalizationSeverity.Warning), Has.Some.Contains(expected));
            Assert.That(File.ReadAllText(_project.TextFolder + "/stale.tsv"), Is.EqualTo("de\titem.1\tChair\nfr\titem.1\tChair\n"));
            Assert.That(Messages(Import(changed), LocalizationSeverity.Warning), Has.Some.Contains(expected), "still there on the next import");

            Import(changed.Replace("Chaise", "Fauteuil"));
            Assert.That(File.ReadAllText(_project.TextFolder + "/stale.tsv"), Is.EqualTo("de\titem.1\tChair\n"), "a new translation clears it");

            Import(Clean.Replace("Chaise", "Fauteuil"));
            Assert.That(File.ReadAllText(_project.TextFolder + "/stale.tsv"), Is.EqualTo("fr\titem.1\tArmchair\n"),
                "the old text is back: it clears de, and leaves fr translated from the text that went away");
        }

        // Only a hyphen right before a break may vanish: any other hyphen or space makes another word.
        [TestCase("\"Arm-\nchair\"", "Armchair", false)]
        [TestCase("\"Arm\nchair\"", "Arm chair", false)]
        [TestCase("Arm chair", "Armchair", true)]
        [TestCase("Arm-chair", "Armchair", true)]
        public void FallbackText_ThatOnlyBreaksElsewhere_LeavesTranslationsCurrent(string before, string after, bool isOutdated)
        {
            Import(Clean.Replace("Chair", before));

            Assert.That(Import(Clean.Replace("Chair", after)).Issues.All.Any(issue => issue.isOutdatedTranslation), Is.EqualTo(isOutdated));
            Assert.That(File.Exists(_project.TextFolder + "/stale.tsv"), Is.EqualTo(isOutdated));
        }

        // Confirmed before the import, the game still holds the old fallback text; confirmed after it, the new one.
        [TestCase(false)]
        [TestCase(true)]
        public void ConfirmedTranslation_IsNotWarnedAbout_UntilTheFallbackTextChangesAgain(bool isImportedFirst)
        {
            const string warning = "item.1 · fr: câu gốc đã đổi";
            string changed = Clean.Replace("Chair", "Armchair");
            Import(Clean);
            LocalizationImportPlan plan = isImportedFirst ? Import(changed) : Check(changed);
            Assert.That(plan.Issues.All.Where(issue => issue.isOutdatedTranslation).Select(issue => issue.language), Is.EquivalentTo(new[] { "fr", "de" }));

            LocalizationImport.ConfirmTranslation(plan.Sheet, _project, "fr", "item.1");

            for (int pass = 0; pass < 2; pass++)
            {
                List<string> warnings = Messages(Import(changed), LocalizationSeverity.Warning);
                Assert.That(warnings, Has.None.Contains(warning));
                Assert.That(warnings, Has.Some.Contains("item.1 · de: câu gốc đã đổi"), "only the confirmed one is settled");
            }

            Assert.That(Messages(Check(Clean.Replace("Chair", "Stool")), LocalizationSeverity.Warning),
                Has.Some.Contains(warning + " từ \"Armchair\" sang \"Stool\""));
        }

        [Test]
        public void ConfirmedKeys_AreSettledInEveryLanguage_AndOnlyThem()
        {
            string changed = Clean.Replace("Chair", "Armchair").Replace("item.2,Table", "item.2,Desk");
            Import(Clean);
            LocalizationImportPlan plan = Import(changed);

            Assert.That(LocalizationImport.ConfirmTranslations(plan, _project, "item.1", "menu.play.title"), Is.EqualTo(2));

            Assert.That(Import(changed).Issues.All.Where(issue => issue.isOutdatedTranslation).Select(issue => issue.key + " " + issue.language),
                Is.EquivalentTo(new[] { "item.2 fr", "item.2 de" }));
        }

        [TestCase(true)]
        [TestCase(false)]
        public void LastOutdatedTranslation_Settled_LeavesNoEmptyFile(bool isConfirmed)
        {
            string changed = Clean.Replace("Chair", "Armchair");
            Import(Clean);
            LocalizationImportPlan plan = Import(changed);
            Assert.That(File.Exists(_project.TextFolder + "/stale.tsv"), Is.True);

            if (isConfirmed)
                LocalizationImport.ConfirmTranslations(plan, _project, "item.1");
            else
                Import(changed.Replace("Chaise", "Fauteuil").Replace("Stuhl", "Sessel"));

            Assert.That(File.Exists(_project.TextFolder + "/stale.tsv"), Is.False);
        }

        #endregion

        #region Changes

        [Test]
        public void EveryCellAboutToChange_IsListed_OldTextFirst()
        {
            Import(Clean);
            string csv = Clean.Replace("Stuhl", "Sessel").Replace("Jouer", "").Replace("item.2,Table,,Table,Tisch\n", "item.3,Lamp,,Lampe,\n");

            Assert.That(Check(csv).Changes.Select(change => change.ToString()), Is.EquivalentTo(new[]
            {
                "item.1 · de: \"Stuhl\" → \"Sessel\"",
                "menu.play.title · fr: \"Jouer\" → (trống)",
                "item.2 · en: \"Table\" → (trống)", "item.2 · fr: \"Table\" → (trống)", "item.2 · de: \"Tisch\" → (trống)",
                "item.3 · en: (trống) → \"Lamp\"", "item.3 · fr: (trống) → \"Lampe\"",
            }));

            Import(csv);
            Assert.That(Check(csv).Changes, Is.Empty);
        }

        // Downloaded before the last edits here: what was written since would go back to the old text, or be lost.
        [Test]
        public void OlderDownload_ListsWhatItTakesBack_EvenEditsNotImportedYet_AndBecomesTheOriginal()
        {
            Import(Clean.Replace("Stuhl", "Sessel"));
            string edited = Clean.Replace("Stuhl", "Sessel").Replace("Jouer", "Lancer").Replace("a seat", "a seat with arms");
            File.WriteAllText(_project.SheetPath, edited);
            string download = _root + "/download.csv";
            File.WriteAllText(download, Clean.Replace("\n", "\r\n"));

            LocalizationImportPlan plan = LocalizationImport.CheckFile(download, _project);

            Assert.That(plan.Changes.Select(change => change.ToString()), Is.EquivalentTo(new[]
            {
                "item.1 · de: \"Sessel\" → \"Stuhl\"",
                "menu.play.title · fr: \"Lancer\" → \"Jouer\"",
                "item.1 · context: \"a seat with arms\" → \"a seat\"",
            }));
            Assert.That(File.ReadAllText(_project.SheetPath), Is.EqualTo(edited), "nothing is written before the import");

            LocalizationImport.Write(plan);
            Assert.That(File.ReadAllText(_project.SheetPath), Is.EqualTo(Clean));
            Assert.That(LocalizationImport.CheckFile(download, _project).ChangedPaths, Is.Empty);
        }

        #endregion

        #region Missing rows

        [Test]
        public void MissingRows_FollowTheColumnsOfTheSheet_AndKeepWhatIsTranslated()
        {
            Import(Clean.Replace("Tisch", "\"Tisch, groß\""));
            const string partial = "key,de,context,en\nshop.price.label,Kaufe {0} <b>jetzt</b>,,Buy {0} <b>now</b>";
            File.WriteAllText(_project.SheetPath, partial);

            Assert.That(LocalizationImport.TryAddMissingRows(_project, out int amount), Is.True);

            Assert.That(amount, Is.EqualTo(3));
            Assert.That(File.ReadAllText(_project.SheetPath), Is.EqualTo(
                partial + "\nitem.1,Stuhl,a seat,Chair\nitem.2,\"Tisch, groß\",,Table\nmenu.play.title,Spielen,,Play\n"));
            Assert.That(LocalizationImport.TryAddMissingRows(_project, out amount), Is.True);
            Assert.That(amount, Is.Zero);
        }

        [Test]
        public void MissingRows_WithoutASheet_CreateIt()
        {
            Assert.That(LocalizationImport.TryAddMissingRows(_project, out int amount), Is.True);

            Assert.That(amount, Is.EqualTo(2));
            Assert.That(File.ReadAllText(_project.SheetPath), Is.EqualTo("key,en,context,fr,de\nitem.1,Chair,a seat,,\nitem.2,Table,,,\n"));
        }

        [Test]
        public void MissingRows_LeaveAnUnreadableSheetAsItIs()
        {
            File.WriteAllText(_project.SheetPath, "name,en\nitem.1,Chair\n");

            Assert.That(LocalizationImport.TryAddMissingRows(_project, out _), Is.False);
            Assert.That(File.ReadAllText(_project.SheetPath), Is.EqualTo("name,en\nitem.1,Chair\n"));
        }

        #endregion

        #region Fonts

        // The main font holds ASCII only, so every other character has to come from the font cut for French.
        [Test]
        public void Import_CreatesTheFontOfALanguage_ThenCutsItAgainWhenTextsChange()
        {
            AddFonts("€");
            Assert.That(Messages(Import(Clean.Replace("Chaise", "Стул")), LocalizationSeverity.Warning), Has.Some.Contains("chưa nằm trong Fallback Stack"));
            AssertFontHolds("СТУЛтул€", "Жжa");

            string guid = AssetDatabase.AssetPathToGUID(LanguageFontPath);
            LinkLanguageFont();
            Assert.That(Check(Clean.Replace("Chaise", "Стул")).ChangedPaths, Is.Empty);

            Assert.That(Import(Clean.Replace("Chaise", "Жук")).Issues.All, Is.Empty);
            AssertFontHolds("ЖУКук€", "СТЛтл");
            Assert.That(AssetDatabase.AssetPathToGUID(LanguageFontPath), Is.EqualTo(guid));
        }

        [Test]
        public void TextsWithinTheCharactersOfAFont_LeaveItAsItIs_ARarerOneIsAdded()
        {
            AddFonts(LocalizationCharacterSets.Russian);
            Import(Clean.Replace("Chaise", "Стул"));
            AssertFontHolds("AЁёЩщ", "є");

            string texts = _project.TextFolder + "/fr.txt";
            Assert.That(Check(Clean.Replace("Chaise", "Жук")).ChangedPaths, Is.EqualTo(new[] { texts }));
            Assert.That(Check(Clean.Replace("Chaise", "Моє")).ChangedPaths, Is.EquivalentTo(new[] { texts, LanguageFontPath }));

            Import(Clean.Replace("Chaise", "Моє"));
            AssertFontHolds("ЄєЁёЩщ", "");
        }

        // A scene in the player shows a few texts: its font stays tiny, and stands in a stack of its own.
        [Test]
        public void FontOfSomeTexts_HoldsOnlyThose_AndIsNotAskedForInTheFallbackStack()
        {
            AddFonts();
            LocalizationFont whole = _project.LanguageFonts[0];
            _project.LanguageFonts = new[] { new LocalizationFont(LanguageFontPath, whole.SourcePath, whole.Languages, keys: new[] { "item.1" }) };

            string csv = Clean.Replace("Chaise", "Стул");
            Assert.That(Import(csv).Issues.All, Is.Empty);
            AssertFontHolds("СТУЛтул", "Жж");

            string other = csv.Replace("Table,Tisch", "Жук,Tisch");
            Assert.That(other, Is.Not.EqualTo(csv));
            Assert.That(Messages(Check(other), LocalizationSeverity.Blocking), Has.Some.Contains("item.2 · fr: font của game không có: Жук"));
        }

        [TestCase(LocalizationCharacterSets.Russian, 'Ѐ', 'ӿ', 66, "Ёё", "є", TestName = "{m}(Russian letters)")]
        [TestCase(LocalizationCharacterSets.Korean, '가', '힣', 2350, "가힝", "뷁", TestName = "{m}(Korean syllables)")]
        [TestCase(LocalizationCharacterSets.Japanese, '一', '鿿', 2966, "亜腕仝", "鬱", TestName = "{m}(Japanese level 1 kanji, and the mark 仝)")]
        [TestCase(LocalizationCharacterSets.Japanese, 'ぁ', 'ゖ', 86, "んゔ", "", TestName = "{m}(Japanese hiragana)")]
        [TestCase(LocalizationCharacterSets.Japanese, 'ァ', 'ヺ', 90, "ンヴ", "", TestName = "{m}(Japanese katakana)")]
        public void CharacterSet_HoldsWhatItsStandardLists(string set, char first, char last, int amount, string held, string left)
        {
            Assert.That(set.Where(symbol => symbol >= first && symbol <= last).Distinct().Count(), Is.EqualTo(amount));
            Assert.That(held.Where(symbol => !set.Contains(symbol)), Is.Empty);
            Assert.That(left.Where(symbol => set.Contains(symbol)), Is.Empty);
        }

        [TestCase("Tisch", "Стол", "dòng 5 · item.2 · de: font của game không có: Стол", Description = "only the French font has it")]
        [TestCase("Chaise", "Ch\uE123ise", "dòng 4 · item.1 · fr: font của game không có: \uE123", Description = "no font has it")]
        public void CharacterTheLanguageCannotDraw_IsBlocked_AndNoFontChanges(string from, string to, string expected)
        {
            AddFonts();
            string csv = Clean.Replace("Table,Tisch", "Стол,Tisch");
            Assert.That(Messages(Check(csv), LocalizationSeverity.Blocking), Is.Empty);

            LocalizationImportPlan plan = Check(csv.Replace(from, to));

            Assert.That(Messages(plan, LocalizationSeverity.Blocking), Is.EqualTo(new[] { expected }));
            Assert.That(plan.ChangedPaths, Is.Empty);
        }

        [Test]
        public void ProjectChecks_MeasureWithCharactersNotImportedYet()
        {
            AddFonts();
            Check(Clean.Replace("Chaise", "Стул"));

            Assert.That(_project.StackCouldDraw, Is.True);
        }

        [Test]
        public void MissingCompleteFont_IsBlocked_OnlyWhenItsLanguageHasTexts()
        {
            AddFonts();
            _project.LanguageFonts = new[] { new LocalizationFont(LanguageFontPath, _root + "/nope.ttf", new[] { "fr" }) };

            Assert.That(Messages(Check(Clean), LocalizationSeverity.Blocking), Has.Some.Contains("không mở được file font đầy đủ"));
            Assert.That(Messages(Check("key,en,de\nmenu.play.title,Play,Spielen\n"), LocalizationSeverity.Blocking), Is.Empty);
        }

        [Test]
        public void FontOfNoLanguage_HoldsItsCharactersOnly()
        {
            AddFonts();
            _project.LanguageFonts = new[] { new LocalizationFont(LanguageFontPath, _project.LanguageFonts[0].SourcePath, Array.Empty<string>(), "€£") };

            LocalizationImport.Write(Check(Clean));

            AssertFontHolds("€£", "Cc");
        }

        [Test]
        public void CharacterTheSourceFontLacks_IsWarned()
        {
            AddFonts("€\uE123");

            string[] warnings = Check(Clean).Issues.All.Select(issue => issue.message).Where(message => message.Contains("ký tự đã khai")).ToArray();

            Assert.AreEqual(1, warnings.Length);
            StringAssert.Contains("\uE123", warnings[0]);
            StringAssert.DoesNotContain("€", warnings[0]);
        }

        private void AddFonts(string characters = "")
        {
            string source = Array.Find(Font.GetPathsToOSFonts(), path => Path.GetFileName(path).Equals("arial.ttf", StringComparison.OrdinalIgnoreCase));
            if (source == null)
                Assert.Ignore("no arial.ttf on this machine");

            AssetDatabase.CreateFolder("Assets", Path.GetFileName(FontFolder));
            LocalizationFonts.Save(MainFontPath, UniTextFontEditorUtility.Subset(File.ReadAllBytes(source), Enumerable.Range(' ', '~' - ' ' + 1)));
            var stack = ScriptableObject.CreateInstance<UniTextFontStack>();
            stack.Families.Add(new FontFamily("Main", AssetDatabase.LoadAssetAtPath<UniTextFont>(MainFontPath)));
            AssetDatabase.CreateAsset(stack, StackPath);

            _project.StackPath = StackPath;
            _project.LanguageFonts = new[] { new LocalizationFont(LanguageFontPath, source, new[] { "fr" }, characters) };
        }

        private static void LinkLanguageFont()
        {
            var fallback = ScriptableObject.CreateInstance<UniTextFontStack>();
            fallback.Families.Add(new FontFamily("Cyrillic", AssetDatabase.LoadAssetAtPath<UniTextFont>(LanguageFontPath)));
            AssetDatabase.CreateAsset(fallback, FontFolder + "/Fallback.asset");
            AssetDatabase.LoadAssetAtPath<UniTextFontStack>(StackPath).FallbackStack = fallback;
        }

        // Read again from disk: data left out of the asset would only show up in the next session.
        private static void AssertFontHolds(string held, string left)
        {
            foreach (UnityEngine.Object part in AssetDatabase.LoadAllAssetsAtPath(LanguageFontPath))
                Resources.UnloadAsset(part);
            UniTextFont font = UniTextFont.CreateFontAsset(AssetDatabase.LoadAssetAtPath<UniTextFont>(LanguageFontPath).CopyFontData());

            Assert.That(held.Where(symbol => font.GetGlyphIndexForUnicode(symbol) == 0), Is.Empty);
            Assert.That(left.Where(symbol => font.GetGlyphIndexForUnicode(symbol) != 0), Is.Empty);
        }

        #endregion

        private LocalizationImportPlan Check(string csv) => Check(Encoding.UTF8.GetBytes(csv));

        private LocalizationImportPlan Check(byte[] csv)
        {
            File.WriteAllBytes(_project.SheetPath, csv);
            return LocalizationImport.CheckFile(_project.SheetPath, _project);
        }

        private LocalizationImportPlan Import(string csv)
        {
            LocalizationImportPlan plan = Check(csv);
            Assert.That(Messages(plan, LocalizationSeverity.Blocking), Is.Empty);
            LocalizationImport.Write(plan);
            return plan;
        }

        // Once with no files yet and once over an earlier import: neither may create or change a file.
        private void AssertBlocked(byte[] csv, string expected)
        {
            for (int pass = 0; pass < 2; pass++)
            {
                Dictionary<string, string> before = Snapshot();
                LocalizationImportPlan plan = Check(csv);

                Assert.That(Messages(plan, LocalizationSeverity.Blocking), Has.Some.Contains(expected));
                Assert.That(plan.Files, Is.Empty);
                Assert.Throws<InvalidOperationException>(() => LocalizationImport.Write(plan));
                Assert.That(Snapshot(), Is.EquivalentTo(before));

                string finding = _project.OwnFinding;
                _project.OwnFinding = null;
                Import(Clean);
                _project.OwnFinding = finding;
            }
        }

        private void AssertWarned(string csv, string expected) =>
            Assert.That(Messages(Import(csv), LocalizationSeverity.Warning), Has.Some.Contains(expected));

        private static List<string> Messages(LocalizationImportPlan plan, LocalizationSeverity severity) =>
            plan.Issues.All.Where(issue => issue.severity == severity).Select(issue => issue.ToString()).ToList();

        private string Text(string language) => File.ReadAllText(_project.TextFolder + "/" + language + ".txt");

        private List<string> Written() => Snapshot().Keys.ToList();

        private Dictionary<string, string> Snapshot() => Directory.GetFiles(_root, "*.*", SearchOption.AllDirectories)
            .Select(path => path.Replace('\\', '/').Substring(_root.Length + 1))
            .Where(path => !path.EndsWith(".csv"))
            .ToDictionary(path => path, path => File.ReadAllText(_root + "/" + path));

        private sealed class Project : ALocalizationImportProject
        {
            private readonly string _root;

            public Project(string root) => _root = root;

            public string OwnFinding { get; set; }
            public string StackPath { get; set; }
            public LocalizationFont[] LanguageFonts { get; set; } = Array.Empty<LocalizationFont>();
            public bool StackCouldDraw { get; private set; }

            public override string FallbackCode => "en";
            public override IReadOnlyList<string> LanguageCodes { get; } = new[] { "en", "fr", "de" };
            public override string SheetPath => _root + "/sheet.csv";
            public override string TextFolder => _root + "/Texts";
            public override string ConstantsPath => _root + "/Code/TextKeys.cs";
            public override string ConstantsNamespace => "Sample.Keys";

            public override IReadOnlyList<LocalizationExpectedText> ExpectedTexts { get; } = new[]
            {
                new LocalizationExpectedText("item.1", "Chair", "a seat"),
                new LocalizationExpectedText("item.2", "Table", ""),
            };

            public override string FontStackPath => StackPath;
            public override IReadOnlyList<LocalizationFont> Fonts => LanguageFonts;

            public override bool HasConstant(string key) => !IsItem(key);

            public override bool TryRead(string written, out string text, out string problem)
            {
                text = written.Replace(@"\n", "\n");
                problem = text.Contains(@"\") ? "unknown escape" : "";
                return problem.Length == 0;
            }

            public override void Check(LocalizationSheet sheet, UniTextFontStack fonts, LocalizationIssues issues)
            {
                StackCouldDraw = fonts != null && fonts.FallbackStack.Families.Any(family => family.primary.GetGlyphIndexForUnicode('С') != 0);
                LocalizationSheetChecks.CheckDistinct(sheet, IsItem, issues);
                if (OwnFinding != null)
                    issues.Block(OwnFinding);
            }

            private static bool IsItem(string key) => key.StartsWith("item.", StringComparison.Ordinal);
        }
    }
}
