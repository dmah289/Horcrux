using System;
using System.Collections.Generic;

namespace Horcrux.Editor.Localization
{
    /// <summary>A key the project knows it needs, with what a translator must see next to it.</summary>
    public readonly struct LocalizationExpectedText
    {
        public string Key { get; }

        /// <summary>Text in the fallback language, as the game has it.</summary>
        public string Fallback { get; }

        public string Context { get; }

        public LocalizationExpectedText(string key, string fallback, string context)
        {
            Key = key;
            Fallback = fallback;
            Context = context;
        }
    }

    /// <summary>What the importer cannot know by itself: where files go, which languages exist, and checks on project content.</summary>
    public abstract class ALocalizationImportProject
    {
        public abstract string FallbackCode { get; }

        /// <summary>Codes the game reads, fallback included.</summary>
        public abstract IReadOnlyList<string> LanguageCodes { get; }

        /// <summary>Folder of the text files; one "code.txt" per language.</summary>
        public abstract string TextFolder { get; }

        /// <summary>Path of the generated constants; the file name is the class name.</summary>
        public abstract string ConstantsPath { get; }

        public abstract string ConstantsNamespace { get; }

        /// <summary>
        /// Reads one text exactly as the game will read it from the file. False with the reason when the game would reject it.
        /// </summary>
        public abstract bool TryRead(string written, out string text, out string problem);

        /// <summary>False for keys that code builds at runtime, where a constant would never be used.</summary>
        public virtual bool HasConstant(string key) => true;

        /// <summary>Keys owned by game content rather than typed in the sheet.</summary>
        public virtual IReadOnlyList<LocalizationExpectedText> ExpectedTexts => Array.Empty<LocalizationExpectedText>();

        /// <summary>Checks that need project content: names, fonts, text frames. Runs only on a readable sheet.</summary>
        public virtual void Check(LocalizationSheet sheet, LocalizationIssues issues)
        {
        }
    }
}
