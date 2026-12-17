using System;
using System.Collections.Generic;
using Horcrux.Editor.Localization;
using NUnit.Framework;

namespace Horcrux.Tests
{
    /// <summary>Ô key được tìm thấy dù nằm ở lớp cha, trong danh sách hay trong object lồng nhau; ô chữ thường thì không bị đòi là key.</summary>
    public sealed class LocKeyAuditTests
    {
        private LocKeyAudit _audit;

        [SetUp]
        public void SetUp() => _audit = new LocKeyAudit(typeof(KeyAttribute), key => key.StartsWith("ok.", StringComparison.Ordinal));

        // Đối chứng đã chạy: không đọc lớp cha, hoặc không đọc object lồng nhau, thì đỏ.
        [Test]
        public void Check_ReadsEveryKeyField_AndOnlyThose()
        {
            _audit.Check(new Owner(), "owner");

            CollectionAssert.IsEmpty(_audit.Problems);
            Assert.AreEqual(6, _audit.CheckedCount, "title, inherited, hai phần tử tips, row của rows và single");
        }

        [Test]
        public void Check_NamesThePlaceOfEachBadKey()
        {
            var owner = new Owner { title = "lost", tips = new[] { "ok.tip", "" } };
            owner.rows[0].name = null;

            _audit.Check(owner, "owner");

            CollectionAssert.AreEquivalent(new[] { "owner.title: 'lost'", "owner.tips[1]: ''", "owner.rows[0].name: ''" }, _audit.Problems);
        }

        [Test]
        public void Check_NullNestedObject_IsSkipped()
        {
            _audit.Check(new Owner { single = null, rows = null }, "owner");

            CollectionAssert.IsEmpty(_audit.Problems);
            Assert.AreEqual(4, _audit.CheckedCount);
        }

        private sealed class KeyAttribute : Attribute { }

        [Serializable]
        private class Row
        {
            [Key] public string name = "ok.row";
            public string note = "plain text";
            public List<Row> children; // type chứa chính nó không được lặp vô hạn
        }

        private class Base
        {
            [Key] private string inherited = "ok.inherited";
        }

        private sealed class Owner : Base
        {
            [Key] public string title = "ok.title";
            [Key] public string[] tips = { "ok.tip", "ok.tip2" };
            public List<Row> rows = new() { new Row() };
            public Row single = new();
            public string id = "plain id";
        }
    }
}
