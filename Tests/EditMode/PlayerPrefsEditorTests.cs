using System.Collections.Generic;
using System.Text;
using Horcrux.Editor.PlayerPrefsEditor;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.UIElements;

namespace Horcrux.Tests
{
    public class PlayerPrefsEditorTests
    {
        private sealed class MockPlayerPrefsProvider : IPlayerPrefsProvider
        {
            private readonly List<PlayerPrefsPair> _backing = new();
            private readonly List<PlayerPrefsPair> _cached = new();
            private bool _dirty = true;

            public int SaveCallCount { get; private set; }
            public int ReloadReadCount { get; private set; }

            public MockPlayerPrefsProvider(params PlayerPrefsPair[] initial)
            {
                if (initial != null)
                    _backing.AddRange(initial);
            }

            public List<PlayerPrefsPair> PlayerPrefsPairs
            {
                get
                {
                    if (!_dirty) return _cached;
                    _dirty = false;
                    ReloadReadCount++;
                    _cached.Clear();
                    _cached.AddRange(_backing);
                    return _cached;
                }
            }

            public void MarkDirty() => _dirty = true;

            public void SetInt(string key, int value) => Upsert(key, value);

            public void SetFloat(string key, float value) => Upsert(key, value);

            public void SetString(string key, string value) => Upsert(key, value);

            public void DeleteKey(string key)
            {
                for (int i = _backing.Count - 1; i >= 0; i--)
                {
                    if (_backing[i].Key == key)
                        _backing.RemoveAt(i);
                }
            }

            public void Save() => SaveCallCount++;

            public object GetRaw(string key)
            {
                for (int i = 0; i < _backing.Count; i++)
                {
                    if (_backing[i].Key == key)
                        return _backing[i].Value;
                }
                return null;
            }

            private void Upsert(string key, object value)
            {
                for (int i = 0; i < _backing.Count; i++)
                {
                    if (_backing[i].Key == key)
                    {
                        _backing[i] = new PlayerPrefsPair { Key = key, Value = value };
                        return;
                    }
                }
                _backing.Add(new PlayerPrefsPair { Key = key, Value = value });
            }
        }

        // ──────────────── Model: Reload, Filter, Dirty, Persistence ────────────────

        [Test]
        public void Reload_BuildsTypedEntriesAndJsonFlags()
        {
            var mock = new MockPlayerPrefsProvider(
                new PlayerPrefsPair { Key = "level", Value = 12 },
                new PlayerPrefsPair { Key = "volume", Value = 0.75f },
                new PlayerPrefsPair { Key = "name", Value = "Hero" },
                new PlayerPrefsPair { Key = "save_blob", Value = "{\"hp\":100,\"items\":[1,2]}" });

            var model = new PlayerPrefsModel(mock);
            model.Reload();

            Assert.AreEqual(4, model.TotalCount);
            Assert.AreEqual(4, model.VisibleCount);

            Assert.AreEqual(PlayerPrefsValueType.Int, model.Entries[0].ValueType);
            Assert.AreEqual("12", model.Entries[0].ValueText);
            Assert.IsFalse(model.Entries[0].IsJson);

            Assert.AreEqual(PlayerPrefsValueType.Float, model.Entries[1].ValueType);
            Assert.AreEqual("0.75", model.Entries[1].ValueText);

            Assert.AreEqual(PlayerPrefsValueType.String, model.Entries[2].ValueType);
            Assert.IsFalse(model.Entries[2].IsJson);

            Assert.AreEqual(PlayerPrefsValueType.String, model.Entries[3].ValueType);
            Assert.IsTrue(model.Entries[3].IsJson);
        }

        [Test]
        public void SetSearch_FiltersByKeyValueAndType_CaseInsensitive()
        {
            var mock = new MockPlayerPrefsProvider(
                new PlayerPrefsPair { Key = "SoundVolume", Value = 0.5f },
                new PlayerPrefsPair { Key = "HighScore", Value = 999 },
                new PlayerPrefsPair { Key = "PlayerTag", Value = "AlphaWolf" });

            var model = new PlayerPrefsModel(mock);
            model.Reload();

            Assert.IsTrue(model.SetSearch("score"));
            Assert.AreEqual(1, model.VisibleCount);
            Assert.AreEqual("HighScore", model.Entries[model.FilteredIndices[0]].Key);

            Assert.IsTrue(model.SetSearch("alpha"));
            Assert.AreEqual(1, model.VisibleCount);
            Assert.AreEqual("PlayerTag", model.Entries[model.FilteredIndices[0]].Key);

            Assert.IsTrue(model.SetSearch("FLOAT"));
            Assert.AreEqual(1, model.VisibleCount);
            Assert.AreEqual("SoundVolume", model.Entries[model.FilteredIndices[0]].Key);

            Assert.IsFalse(model.SetSearch("FLOAT"));

            Assert.IsTrue(model.SetSearch(string.Empty));
            Assert.AreEqual(3, model.VisibleCount);
        }

        [Test]
        public void SetEdit_TracksDirty_AndClearsWhenRestoredToOriginal()
        {
            var mock = new MockPlayerPrefsProvider(
                new PlayerPrefsPair { Key = "coins", Value = 50 });

            var model = new PlayerPrefsModel(mock);
            model.Reload();

            Assert.IsTrue(model.SetEdit("coins", "100"));
            Assert.AreEqual(1, model.ModifiedCount);
            Assert.AreEqual("100", model.GetDisplayValue(0, out bool dirty));
            Assert.IsTrue(dirty);

            Assert.IsFalse(model.SetEdit("coins", "50"));
            Assert.AreEqual(0, model.ModifiedCount);
            Assert.AreEqual("50", model.GetDisplayValue(0, out dirty));
            Assert.IsFalse(dirty);
        }

        [Test]
        public void TrySave_ValidValues_WritesViaMockProviderAndReloads()
        {
            var mock = new MockPlayerPrefsProvider(
                new PlayerPrefsPair { Key = "i", Value = 1 },
                new PlayerPrefsPair { Key = "f", Value = 1.25f },
                new PlayerPrefsPair { Key = "s", Value = "old" });

            var model = new PlayerPrefsModel(mock);
            model.Reload();

            model.SetEdit("i", "42");
            Assert.IsTrue(model.TrySave("i", out string err));
            Assert.IsNull(err);
            Assert.AreEqual(42, mock.GetRaw("i"));

            model.SetEdit("f", "3.5");
            Assert.IsTrue(model.TrySave("f", out err));
            Assert.IsNull(err);
            Assert.AreEqual(3.5f, (float)mock.GetRaw("f"), 0.0001f);

            model.SetEdit("s", "new");
            Assert.IsTrue(model.TrySave("s", out err));
            Assert.IsNull(err);
            Assert.AreEqual("new", mock.GetRaw("s"));

            Assert.AreEqual(3, mock.SaveCallCount);
            Assert.AreEqual(0, model.ModifiedCount);
        }

        [Test]
        public void TrySave_InvalidParse_ReturnsError_DoesNotWrite_AndKeepsDirty()
        {
            var mock = new MockPlayerPrefsProvider(
                new PlayerPrefsPair { Key = "lives", Value = 5 },
                new PlayerPrefsPair { Key = "ratio", Value = 0.5f });

            var model = new PlayerPrefsModel(mock);
            model.Reload();

            model.SetEdit("lives", "not_an_int");
            Assert.IsFalse(model.TrySave("lives", out string intErr));
            Assert.IsNotEmpty(intErr);
            Assert.AreEqual(5, mock.GetRaw("lives"));
            Assert.IsTrue(model.IsDirty("lives"));

            model.SetEdit("ratio", "abc");
            Assert.IsFalse(model.TrySave("ratio", out string floatErr));
            Assert.IsNotEmpty(floatErr);
            Assert.AreEqual(0.5f, (float)mock.GetRaw("ratio"), 0.0001f);
            Assert.IsTrue(model.IsDirty("ratio"));
            Assert.AreEqual(0, mock.SaveCallCount);
        }

        [Test]
        public void SaveAll_PersistsValidEntriesInSingleSave_AndRetainsInvalidAsDirty()
        {
            var mock = new MockPlayerPrefsProvider(
                new PlayerPrefsPair { Key = "a", Value = 1 },
                new PlayerPrefsPair { Key = "b", Value = 2 },
                new PlayerPrefsPair { Key = "c", Value = "hello" });

            var model = new PlayerPrefsModel(mock);
            model.Reload();

            model.SetEdit("a", "10");
            model.SetEdit("b", "bad");
            model.SetEdit("c", "world");

            var errors = new List<string>();
            int saved = model.SaveAll(errors);

            Assert.AreEqual(2, saved);
            Assert.AreEqual(1, errors.Count);
            Assert.AreEqual(1, mock.SaveCallCount);
            Assert.AreEqual(10, mock.GetRaw("a"));
            Assert.AreEqual(2, mock.GetRaw("b"));
            Assert.AreEqual("world", mock.GetRaw("c"));
            Assert.AreEqual(1, model.ModifiedCount);
            Assert.IsTrue(model.IsDirty("b"));
        }

        [Test]
        public void DeleteAndDeleteAll_OperateThroughProvider_IncludingHiddenFilteredEntries()
        {
            var mock = new MockPlayerPrefsProvider(
                new PlayerPrefsPair { Key = "alpha", Value = 1 },
                new PlayerPrefsPair { Key = "beta", Value = 2 },
                new PlayerPrefsPair { Key = "gamma", Value = 3 });

            var model = new PlayerPrefsModel(mock);
            model.Reload();
            model.SetEdit("alpha", "99");

            Assert.IsTrue(model.Delete("alpha"));
            Assert.AreEqual(2, model.TotalCount);
            Assert.AreEqual(0, model.ModifiedCount);
            Assert.IsNull(mock.GetRaw("alpha"));

            // Filter so only 1 entry is visible; DeleteAll must still delete ALL remaining entries.
            model.SetSearch("beta");
            Assert.AreEqual(1, model.VisibleCount);

            int deleted = model.DeleteAll();
            Assert.AreEqual(2, deleted);
            Assert.AreEqual(0, model.TotalCount);
            Assert.IsNull(mock.GetRaw("beta"));
            Assert.IsNull(mock.GetRaw("gamma"));
        }

        [Test]
        public void Reload_PurgesDeletedDirtyKeys_AndPreservesSurvivingDirtyKeys()
        {
            var mock = new MockPlayerPrefsProvider(
                new PlayerPrefsPair { Key = "keep", Value = "v1" },
                new PlayerPrefsPair { Key = "gone", Value = "v2" });

            var model = new PlayerPrefsModel(mock);
            model.Reload();
            model.SetEdit("keep", "edited_keep");
            model.SetEdit("gone", "edited_gone");

            mock.DeleteKey("gone");
            model.Reload(markDirty: true);

            Assert.AreEqual(1, model.ModifiedCount);
            Assert.IsTrue(model.IsDirty("keep"));
            Assert.IsFalse(model.IsDirty("gone"));
        }

        // ──────────────── WindowsPlayerPrefsProvider UTF-8 Helper ────────────────

        [Test]
        public void DecodeNullTerminatedUtf8_StripsTrailingNulls_AndPreservesUnicode()
        {
            byte[] withNulls = Encoding.UTF8.GetBytes("Xin chào\0\0");
            Assert.AreEqual("Xin chào", WindowsPlayerPrefsProvider.DecodeNullTerminatedUtf8(withNulls));

            byte[] noNulls = Encoding.UTF8.GetBytes("plain");
            Assert.AreEqual("plain", WindowsPlayerPrefsProvider.DecodeNullTerminatedUtf8(noNulls));

            Assert.AreEqual(string.Empty, WindowsPlayerPrefsProvider.DecodeNullTerminatedUtf8(new byte[] { 0, 0 }));
            Assert.AreEqual(string.Empty, WindowsPlayerPrefsProvider.DecodeNullTerminatedUtf8(null));
        }

        // ──────────────── JsonEditWindow Validation & Formatting ────────────────

        [Test]
        public void IsJsonLike_AcceptsValidStructures_WithSurroundingWhitespace()
        {
            Assert.IsTrue(JsonEditWindow.IsJsonLike("{}"));
            Assert.IsTrue(JsonEditWindow.IsJsonLike("[]"));
            Assert.IsTrue(JsonEditWindow.IsJsonLike("  { \"a\": [1, \"escaped \\\" ]}\", {\"b\": true}] } \n"));
        }

        [Test]
        public void IsJsonLike_RejectsMalformedMismatchedTrailingOrUnterminated()
        {
            Assert.IsFalse(JsonEditWindow.IsJsonLike(null));
            Assert.IsFalse(JsonEditWindow.IsJsonLike(""));
            Assert.IsFalse(JsonEditWindow.IsJsonLike("plain text"));
            Assert.IsFalse(JsonEditWindow.IsJsonLike("{]"));
            Assert.IsFalse(JsonEditWindow.IsJsonLike("[}"));
            Assert.IsFalse(JsonEditWindow.IsJsonLike("{\"a\":1"));
            Assert.IsFalse(JsonEditWindow.IsJsonLike("{} trailing"));
            Assert.IsFalse(JsonEditWindow.IsJsonLike("{\"a\":\"unterminated}"));
            Assert.IsFalse(JsonEditWindow.IsJsonLike("{\"a\":\"\\"));
        }

        [Test]
        public void IndentAndMinify_RoundTripPreservesContentAndEmptyPairs()
        {
            const string compact = "{\"emptyObj\":{},\"emptyArr\":[],\"text\":\"a: b, [c] \\\"q\\\"\",\"nested\":[1,{\"x\":true}]}";
            string indented = JsonEditWindow.IndentJson(compact);

            Assert.IsTrue(indented.Contains("\n    \"emptyObj\": {}"));
            Assert.IsTrue(indented.Contains("\n    \"emptyArr\": []"));
            Assert.IsTrue(JsonEditWindow.IsJsonLike(indented));
            Assert.AreEqual(compact, JsonEditWindow.MinifyJson(indented));
        }

        [Test]
        public void IndentJson_HandlesMalformedExcessClosingBracketsWithoutThrowing()
        {
            Assert.DoesNotThrow(() => JsonEditWindow.IndentJson("}}}"));
        }

        // ──────────────── UI Toolkit Window Integration (Mock Provider Only) ────────────────

        [Test]
        public void PlayerPrefsEditor_WithMockProvider_BuildsSkyThemedUiAndFiltersSafely()
        {
            var mock = new MockPlayerPrefsProvider(
                new PlayerPrefsPair { Key = "mock_int", Value = 7 },
                new PlayerPrefsPair { Key = "mock_json", Value = "{\"ok\":true}" });

            var window = ScriptableObject.CreateInstance<PlayerPrefsEditor>();
            try
            {
                window.SetProvider(mock);
                window.Show();

                Assert.IsTrue(window.rootVisualElement.ClassListContains("hx-root"));
                Assert.IsTrue(window.rootVisualElement.ClassListContains("hx-accent-sky"));
                Assert.AreEqual(2, window.Model.TotalCount);
                Assert.AreEqual(2, window.Model.VisibleCount);

                window.SetSearchFilter("json");
                Assert.AreEqual(1, window.Model.VisibleCount);
                Assert.AreEqual("mock_json", window.Model.Entries[window.Model.FilteredIndices[0]].Key);
            }
            finally
            {
                window.Close();
            }
        }
    }
}
