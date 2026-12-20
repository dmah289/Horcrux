using System;
using System.Collections.Generic;

namespace Horcrux.Editor.Localization
{
    public enum LocalizationSeverity
    {
        Warning,
        Blocking,
    }

    /// <summary>One finding about a translation sheet. Serializable so an open window keeps its list over a domain reload.</summary>
    [Serializable]
    public sealed class LocalizationIssue
    {
        public LocalizationSeverity severity;

        /// <summary>Line in the CSV; 0 when the finding is about a whole column or the project.</summary>
        public int line;

        /// <summary>Empty when the finding is not about one key.</summary>
        public string key = "";

        /// <summary>Language code; empty when the finding is not about one language.</summary>
        public string language = "";

        public string message = "";

        /// <summary>
        /// The fallback text changed after this translation was made. <see cref="LocalizationImport.ConfirmTranslation"/>
        /// settles it when the translation is still right.
        /// </summary>
        public bool isOutdatedTranslation;

        public override string ToString()
        {
            var parts = new List<string>();
            if (line > 0) parts.Add("dòng " + line);
            if (key.Length > 0) parts.Add(key);
            if (language.Length > 0) parts.Add(language);
            return parts.Count == 0 ? message : string.Join(" · ", parts) + ": " + message;
        }
    }

    /// <summary>Findings of one check, in the order they were found.</summary>
    public sealed class LocalizationIssues
    {
        private readonly List<LocalizationIssue> _all = new();

        public IReadOnlyList<LocalizationIssue> All => _all;

        public bool HasBlocking => _all.Exists(issue => issue.severity == LocalizationSeverity.Blocking);

        public void Block(string message, int line = 0, string key = "", string language = "") =>
            Add(LocalizationSeverity.Blocking, message, line, key, language);

        public void Warn(string message, int line = 0, string key = "", string language = "") =>
            Add(LocalizationSeverity.Warning, message, line, key, language);

        public void WarnOutdated(string message, int line, string key, string language)
        {
            Warn(message, line, key, language);
            _all[^1].isOutdatedTranslation = true;
        }

        public void Add(LocalizationSeverity severity, string message, int line = 0, string key = "", string language = "") =>
            _all.Add(new LocalizationIssue { severity = severity, line = line, key = key, language = language, message = message });
    }
}
