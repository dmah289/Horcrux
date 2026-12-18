# Plan — `Localization`: chữ theo key, theo ngôn ngữ máy, đổi được lúc chạy

Bản tạm: category-jam `Assets/_CategoryJam/Scripts/Localization/Core/` (namespace Horcrux sẵn), ô chọn key `Assets/_CategoryJam/Editor/Localization/LocKey*.cs`.
**Phụ thuộc:** không — gõ lúc nào cũng được.
Kiểm: `bash "<horcrux>/Editor/CompileCheck/Tools~/verify.sh" --csproj com.horcrux.runtime.csproj,com.horcrux.editor.csproj,Horcrux.EditModeTests.csproj --tests Horcrux.EditModeTests`.

## Kịch bản

| Tình huống | Hệ làm gì | Người chơi hoặc caller thấy |
|---|---|---|
| mở game, máy đặt ngôn ngữ đã phát hành | đọc file tiếng dự phòng và file của ngôn ngữ đó ngay ở `Awake` | màn đầu tiên đã đúng ngôn ngữ |
| máy đặt ngôn ngữ không hỗ trợ, hoặc có nhưng chưa phát hành | dùng ngôn ngữ dự phòng | chữ tiếng dự phòng |
| một câu chưa dịch | lấy câu của tiếng dự phòng, `LogWarning` tên key | câu tiếng dự phòng, không ô trống |
| key không có ở đâu cả | trả chính key, `LogError` | tên key hiện trên màn: lỗi lộ ra lúc test |
| key `null` (config dự phòng dựng bằng code, chưa đặt key) | như key không có ở đâu cả, `Get` trả chuỗi rỗng | nhãn trống, màn vẫn mở |
| caller hỏi bằng `TryGet` key không có ở đâu cả | trả `false`, không log | caller hiện chữ của nó: nội dung mới thêm vẫn có tên trước khi được dịch |
| câu có `{0}`, caller đưa đủ tham số | `string.Format` | câu đã điền |
| bản dịch viết hỏng `{0` | trả câu chưa điền, `LogError` | câu còn dấu ngoặc, game không ném |
| `SetLanguageAsync` mã có trong danh sách, kể cả chưa phát hành | đọc file, đổi ngôn ngữ, báo `LanguageChanged` | nhãn gắn `LocalizedText` đổi ngay |
| `SetLanguageAsync` mã lạ | giữ ngôn ngữ hiện tại, `LogError` | không đổi |
| một dòng trong file viết hỏng | bỏ dòng đó, `LogError` số dòng, đọc tiếp các dòng sau | câu đó lùi về tiếng dự phòng |
| thiếu config, hoặc ngôn ngữ dự phòng không có trong danh sách | `LogError` một lần lúc boot | mọi chữ hiện tên key |

## Flow

```
en.txt, vi.txt …  (key ⇥ chữ)
      │ TextAsset
      ▼
LocalizationConfig ── Find(code) · FindForDevice(SystemLanguage)      Abstractions/…/LocalizationConfig.cs
      │
      ▼
LocalizationService ── LocalizationTable.Parse ─► bảng hiện tại + bảng dự phòng
      │                                            Implementations/…/LocalizationService.cs
      │                                            Abstractions/…/LocalizationTable.cs
      ├─ Get(key) · Get(key, args) ◄── code: tiêu đề, câu có số
      ├─ TryGet(key) ◄── code: nội dung có sẵn tên gốc
      ├─ Get(key) ◄── LocalizedText.TryResolve ◄── UniText lúc dựng lại chữ
      │                                            Implementations/…/LocalizedText.cs
      └─ LanguageChanged ──► LocalizedText.Refresh ──► UniText.SetDirty(Text)
                    ▲
SetLanguageAsync(code) ◄── cheat, màn cài đặt
```

## GĐ1 — xong thì một file chữ đọc được thành bảng, dòng hỏng báo đúng số dòng

```
+ LocalizationTable.Parse(content, problems) ─► TryGet(key) · Keys
```

File mới `Runtime/Abstractions/Foundations/Localization/LocalizationTable.cs`:

```csharp
using System.Collections.Generic;
using System.Text;

namespace Horcrux.Runtime.Abstractions.Localization
{
    /// <summary>
    /// Texts of one language, read from a file with one "key, tab, text" per line. In the text, \n is a line break
    /// and \\ a backslash.
    /// </summary>
    public sealed class LocalizationTable
    {
        public static readonly LocalizationTable Empty = new();

        private readonly Dictionary<string, string> _texts = new();

        private LocalizationTable()
        {
        }

        public IReadOnlyCollection<string> Keys => _texts.Keys;

        // Dictionary throws on null, and a config built in code leaves its key fields null.
        public bool TryGet(string key, out string text)
        {
            text = null;
            return key != null && _texts.TryGetValue(key, out text);
        }

        /// <summary>
        /// Keeps every readable line and adds one message per unreadable one to problems. A key with an empty text is
        /// left out, so it counts as not translated yet.
        /// </summary>
        public static LocalizationTable Parse(string content, List<string> problems)
        {
            var table = new LocalizationTable();
            var buffer = new StringBuilder();
            string[] lines = content.Split('\n');

            for (int i = 0; i < lines.Length; i++)
            {
                string line = lines[i].TrimEnd('\r');
                if (line.Length == 0)
                    continue;

                int tab = line.IndexOf('\t');
                if (tab <= 0)
                {
                    problems.Add($"line {i + 1}: expected a key, a tab, then the text");
                    continue;
                }

                string key = line.Substring(0, tab);
                if (!TryUnescape(line, tab + 1, buffer, out string text))
                {
                    problems.Add($"line {i + 1}: '{key}' has a backslash not followed by n or another backslash");
                    continue;
                }

                if (text.Length == 0)
                    continue;

                if (!table._texts.TryAdd(key, text))
                    problems.Add($"line {i + 1}: '{key}' is already defined above; the first text is kept");
            }

            return table;
        }

        private static bool TryUnescape(string line, int start, StringBuilder buffer, out string text)
        {
            text = null;
            buffer.Clear();

            for (int i = start; i < line.Length; i++)
            {
                if (line[i] != '\\')
                {
                    buffer.Append(line[i]);
                    continue;
                }

                i++;
                char escaped = i < line.Length ? line[i] : '\0';
                switch (escaped)
                {
                    case 'n': buffer.Append('\n'); break;
                    case '\\': buffer.Append('\\'); break;
                    default: return false;
                }
            }

            text = buffer.ToString();
            return true;
        }
    }
}
```

| Input (`⇥` là ký tự tab) | Kỳ vọng |
|---|---|
| `a.b⇥One` · dòng trống · `c.d⇥Two words`, xuống dòng kiểu Windows | hai key, không problem, chữ không dính `\r` |
| `key⇥two\nlines` | hai dòng |
| `key⇥Klima-\nanlage` | `Klima-`, xuống dòng, `anlage` |
| `key⇥not a break: \\n` | chữ `\n` nguyên văn, không xuống dòng |
| `good⇥First` · một dòng hỏng · `last⇥Last` | còn `good`, `last`; đúng một problem mở đầu `line 2:` |
| dòng hỏng là: không có tab · không có key · `\t` · `\-` · kết bằng `\` · lặp lại `good` | mỗi loại một problem như trên; `good` giữ câu đầu |
| `todo⇥` | không problem, `TryGet` trả `false` |
| bảng có key, `TryGet(null)` | `false`, không ném |

## GĐ2 — xong thì code lấy được chữ theo ngôn ngữ máy và đổi ngôn ngữ lúc chạy

```
+ LocalizationConfig ─► LocalizationService.Awake ─► LocalizationTable.Parse
+ code ──Get(key), Get(key, args)──► LocalizationService
+ cheat ──SetLanguageAsync(code)──► LocalizationService ──LanguageChanged──► người nghe
```

File mới `Runtime/Abstractions/Foundations/Localization/ILocalizationService.cs`:

```csharp
using System;
using System.Threading;
using Cysharp.Threading.Tasks;

namespace Horcrux.Runtime.Abstractions.Localization
{
    /// <summary>
    /// Text of the current language by key. Never returns null: a missing translation gives the fallback language's text,
    /// an unknown key gives the key itself, a null key an empty text.
    /// </summary>
    public interface ILocalizationService : IService<ILocalizationService>
    {
        string CurrentLanguage { get; }

        /// <summary>Raised after the language changed; text read before it is stale.</summary>
        event Action LanguageChanged;

        string Get(string key);

        /// <summary>False when no table has the key, without a log: for content that has its own name until it is translated.</summary>
        bool TryGet(string key, out string text);

        /// <summary>Fills {0}, {1}… A text with broken placeholders comes back unfilled, with an error log.</summary>
        string Get(string key, params object[] args);

        /// <summary>The only door that changes the language. Nothing is saved: whoever owns the player's choice saves it.</summary>
        UniTask SetLanguageAsync(string languageCode, CancellationToken ct);
    }
}
```

File mới `Runtime/Implementations/Foundations/Localization/LocalizationService.cs`:

```csharp
using System;
using System.Collections.Generic;
using System.Threading;
using Cysharp.Threading.Tasks;
using Horcrux.Runtime.Abstractions.Localization;
using Horcrux.Runtime.Utilities;
using Sisus.Init;
using UnityEngine;

namespace Horcrux.Runtime.Implementations.Localization
{
    /// <summary>Starts in the device language as soon as it wakes, so the first screen is already translated.</summary>
    [Service(typeof(ILocalizationService), FindFromScene = true)]
    public sealed class LocalizationService : MonoBehaviour, ILocalizationService
    {
        [Splitter("References")]
        [SerializeField] private LocalizationConfig config;

        private LocalizationTable _fallback = LocalizationTable.Empty;
        private LocalizationTable _current = LocalizationTable.Empty;

        #region Properties

        public string CurrentLanguage { get; private set; } = string.Empty;

        public event Action LanguageChanged;

        #endregion

        #region Unity Callbacks

        private void Awake()
        {
            LanguageEntry fallback = config != null ? config.Find(config.FallbackCode) : null;
            if (fallback == null)
            {
                Debug.LogError("[Localization]: no config, or its fallback language is not in the list; every text shows its key", this);
                return;
            }

            _fallback = LoadTable(fallback);
            Apply(config.FindForDevice(Application.systemLanguage));
        }

        #endregion

        #region API

        public string Get(string key)
        {
            if (TryGet(key, out string text))
                return text;

            Debug.LogError($"[Localization]: unknown key '{key}'", this);
            return key ?? string.Empty;
        }

        public bool TryGet(string key, out string text)
        {
            if (_current.TryGet(key, out text))
                return true;

            if (!_fallback.TryGet(key, out text))
                return false;

            Debug.LogWarning($"[Localization]: '{key}' is not translated to '{CurrentLanguage}'", this);
            return true;
        }

        public string Get(string key, params object[] args)
        {
            string text = Get(key);
            try
            {
                return string.Format(text, args);
            }
            catch (FormatException)
            {
                Debug.LogError($"[Localization]: '{key}' in '{CurrentLanguage}' does not fit {args.Length} argument(s): {text}", this);
                return text;
            }
        }

        public UniTask SetLanguageAsync(string languageCode, CancellationToken ct)
        {
            ct.ThrowIfCancellationRequested();

            LanguageEntry language = config != null ? config.Find(languageCode) : null;
            if (language == null)
                Debug.LogError($"[Localization]: no language '{languageCode}'; staying in '{CurrentLanguage}'", this);
            else
                Apply(language);

            return UniTask.CompletedTask;
        }

        #endregion

        #region Class Methods

        private void Apply(LanguageEntry language)
        {
            _current = language.Code == config.FallbackCode ? _fallback : LoadTable(language);
            CurrentLanguage = language.Code;
            LanguageChanged?.Invoke();
        }

        private LocalizationTable LoadTable(LanguageEntry language)
        {
            if (language.TextFile == null)
            {
                Debug.LogError($"[Localization]: '{language.Code}' has no text file", this);
                return LocalizationTable.Empty;
            }

            var problems = new List<string>();
            LocalizationTable table = LocalizationTable.Parse(language.TextFile.text, problems);
            foreach (string problem in problems)
                Debug.LogError($"[Localization]: {language.TextFile.name}, {problem}", this);

            return table;
        }

        #endregion
    }
}
```

File mới `Runtime/Abstractions/Foundations/Localization/LocalizationConfig.cs`:

```csharp
using System;
using System.Collections.Generic;
using UnityEngine;

namespace Horcrux.Runtime.Abstractions.Localization
{
    [Serializable]
    public sealed class LanguageEntry
    {
        [Tooltip("Standard language code: en, vi, zh-Hans.")]
        [SerializeField] private string code;

        [Tooltip("Device languages this entry serves.")]
        [SerializeField] private SystemLanguage[] systemLanguages = Array.Empty<SystemLanguage>();

        [Tooltip("One text per line: key, tab, text.")]
        [SerializeField] private TextAsset textFile;

        [Tooltip("Off: players on this device language see the fallback language; a cheat can still pick it.")]
        [SerializeField] private bool isReleased;

        public string Code => code;
        public IReadOnlyList<SystemLanguage> SystemLanguages => systemLanguages;
        public TextAsset TextFile => textFile;
        public bool IsReleased => isReleased;
    }

    /// <summary>The languages a game ships: which device languages each one serves, where its texts are, whether players see it.</summary>
    [CreateAssetMenu(fileName = "LocalizationConfig", menuName = "Horcrux/Localization Config")]
    public sealed class LocalizationConfig : ScriptableObject
    {
        [Tooltip("Shown for unsupported device languages and untranslated texts. Must be in the list below.")]
        [SerializeField] private string fallbackCode = "en";

        [SerializeField] private List<LanguageEntry> languages = new();

        public string FallbackCode => fallbackCode;
        public IReadOnlyList<LanguageEntry> Languages => languages;

        /// <summary>Null when no language has this code.</summary>
        public LanguageEntry Find(string languageCode)
        {
            foreach (LanguageEntry language in languages)
            {
                if (language.Code == languageCode)
                    return language;
            }

            return null;
        }

        /// <summary>The released language serving this device language, otherwise the fallback one.</summary>
        public LanguageEntry FindForDevice(SystemLanguage deviceLanguage)
        {
            foreach (LanguageEntry language in languages)
            {
                if (!language.IsReleased)
                    continue;

                foreach (SystemLanguage served in language.SystemLanguages)
                {
                    if (served == deviceLanguage)
                        return language;
                }
            }

            return Find(fallbackCode);
        }
    }
}
```

**Editor setup**

1. Mỗi ngôn ngữ một file `.txt` UTF-8, mỗi dòng `key`, một tab, câu chữ.
2. Create › Horcrux › Localization Config. Mỗi ngôn ngữ một dòng trong Languages: Code, System Languages, Text File, Is Released. Fallback Code là một Code trong danh sách, dòng đó bật Is Released.
3. Scene đầu tiên, dưới object sống suốt phiên: thêm object con, Add `Localization Service`, kéo config vào ô Config.

| Input (danh sách: `en` phát hành · `vi` phát hành · `de` chưa · `zh-Hans` phục vụ Chinese, ChineseSimplified) | Kỳ vọng |
|---|---|
| máy `Vietnamese` · `Chinese` · `ChineseSimplified` | `vi` · `zh-Hans` · `zh-Hans` |
| máy `German` · `Portuguese` | `en` · `en` |
| đang nghe `LanguageChanged`, gọi `SetLanguageAsync("vi")` | trong callback, `Get` đã trả câu tiếng Việt |
| `SetLanguageAsync("de")` | đổi được dù chưa phát hành |
| `SetLanguageAsync("xx")` khi đang `vi` | vẫn `vi`, một `LogError` |
| key chỉ có ở `en`, đang `vi` | câu tiếng Anh, một `LogWarning` |
| key lạ | chính key, một `LogError` |
| key `null`, có hay không có tham số | chuỗi rỗng, một `LogError`, không ném |
| `Score {0} of {1}` với 3, 9 | `Score 3 of 9` |
| bản dịch `Điểm {0` với 3, 9 | `Điểm {0`, một `LogError`, không ném |

## GĐ3 — xong thì nhãn trên prefab tự hiện đúng ngôn ngữ, chọn key từ danh sách trong Inspector

```
+ UniText ──TryResolve──► LocalizedText ──Get(key)──► LocalizationService
+ LanguageChanged ──► LocalizedText.Refresh ──► UniText.SetDirty(Text)
+ [LocKey] string ──► LocKeyDrawer (Editor, agent viết) ──► danh sách key của ngôn ngữ dự phòng
```

File mới `Runtime/Implementations/Foundations/Localization/LocalizedText.cs`:

```csharp
using System;
using Horcrux.Runtime.Abstractions.Localization;
using Horcrux.Runtime.Utilities;
using LightSide;
using Sisus.Init;
using UnityEngine;

namespace Horcrux.Runtime.Implementations.Localization
{
    /// <summary>
    /// Shows the text of a key on a UniText and follows language changes. It wins over text set from code, so one label
    /// has either this component or code, never both.
    /// </summary>
    public sealed class LocalizedText : MonoBehaviour<ILocalizationService>, IUniTextResolver
    {
        [Splitter("References")]
        [SerializeField] private UniTextBase text;

        [Splitter("Configs")]
        [LocKey]
        [SerializeField] private string key;

        #region Unity Callbacks

        protected override void OnAwake()
        {
            if (text == null || string.IsNullOrEmpty(key))
            {
                Debug.LogError("[Localization]: LocalizedText needs both a text and a key", this);
                return;
            }

            text.TextResolver = this;
            _localization.LanguageChanged += Refresh;
        }

        private void OnDestroy()
        {
            // Still null when the service was never found.
            if (_localization != null)
                _localization.LanguageChanged -= Refresh;
        }

        protected override void OnReset() => text = GetComponent<UniTextBase>();

        #endregion

        #region API

        public bool TryResolve(ReadOnlyMemory<char> source, out ReadOnlyMemory<char> result)
        {
            result = _localization.Get(key).AsMemory();
            return true;
        }

        #endregion

        #region Class Methods

        private void Refresh() => text.SetDirty(UniTextDirty.Text);

        #endregion

        #region DI

        private ILocalizationService _localization;

        protected override void Init(ILocalizationService localization) => _localization = localization;

        #endregion
    }
}
```

File mới `Runtime/Abstractions/Foundations/Localization/LocKeyAttribute.cs`:

```csharp
using System;
using UnityEngine;

namespace Horcrux.Runtime.Abstractions.Localization
{
    /// <summary>Draws a string field as a searchable list of localization keys, with the fallback text underneath.</summary>
    [AttributeUsage(AttributeTargets.Field)]
    public sealed class LocKeyAttribute : PropertyAttribute
    {
    }
}
```

**Editor setup**

1. Trên object có UniText, Add `Localized Text`; ô Text tự trỏ UniText cùng object.
2. Bấm ô Key, gõ vài chữ của key hoặc của câu để tìm, chọn.
3. Giữ nguyên câu tiếng dự phòng đã gõ sẵn trong UniText: prefab xem trong Editor vẫn có chữ.

| Thao tác trong Play | Kỳ vọng |
|---|---|
| mở màn có nhãn | câu của ngôn ngữ hiện tại |
| `SetLanguageAsync` khi nhãn đang hiện | nhãn đổi ngay |
| `SetLanguageAsync` khi nhãn đang tắt | lần bật sau hiện câu mới |
| ô Key trống | `LogError` lúc Awake, nhãn giữ câu gõ sẵn |

## Chuyển dự án (agent)

| Chỗ | Đổi |
|---|---|
| Unity, trước dòng `.meta` | đóng Prefab Mode, đóng Unity (sửa `.meta` khi Editor mở thì Unity ghi đè) |
| `.meta` của `LocalizationConfig.cs`, `LocalizationService.cs`, `LocalizedText.cs` ở Horcrux | `guid:` ← GUID trong `.meta` bản tạm cùng tên — config, `Launcher.unity` và các prefab trỏ script theo GUID |
| `Assets/_CategoryJam/Scripts/Localization/Core/` + `.meta` | xoá, cùng lần với dòng `.meta` trên |
| `Assets/_CategoryJam/Editor/Localization/` (`LocKeyCatalog.cs`, `LocKeyDrawer.cs`, `LocKeyDropdown.cs`) | dời kèm `.meta` sang `Assets/Horcrux/Editor/Localization/`, cạnh công cụ nhập; namespace giữ nguyên. Các file khác trong thư mục (lớp nối công cụ nhập) và `Scripts/Localization/LocKeys.cs` ở lại dự án |
| `Tests/EditMode/LocalizationTests.cs` | `LocalizationTableTests`, `LocalizationServiceTests` (gồm ca của `LocalizedText`, `LocalizationProbe`) dời sang `Assets/Horcrux/Tests/EditMode/`; `LocalizationConfigAssetTests` ở lại vì đọc bảng chữ thật của dự án |
| `Tests/EditMode/Horcrux.EditModeTests.asmdef` của Horcrux | thêm tham chiếu `InitArgs` nếu chưa có: `LocalizedText` kế thừa `MonoBehaviour<>` của nó, thiếu thì CS0012 |
| `LocalizationConfigAssetTests` | phần soát không gọi tên dự án dời thành một hàm nhận `LocalizationConfig` ở `LocalizationAudit` của Horcrux; test ở dự án chỉ còn nạp asset và gọi hàm |
| `Tests/EditMode/CategoryDisplayNameTests.cs` | gọi `LocalizationServiceTests.Boot`, `SetLanguage` của lớp vừa dời: thay bằng một `ILocalizationService` giả vài dòng trong file này |
| `docs/Runtime/Localization/Localization.md`, `.html` | bỏ câu, nhãn "Phần chạy chờ gõ"; gõ lệch Plan thì sửa theo code thật. Mục *Kiểm thử* trỏ các lớp test vừa dời. Trang của dự án ở lại, đổi dòng `Code:` và bỏ câu "Bản tạm Horcrux" |
| code dự án | không đổi dòng `using` nào |
| kiểm | `verify.sh` bộ đủ của dự án xanh · `Launcher.unity` › `localization_service` còn ô Config · `popup_footer.prefab` còn hai `Localized Text` đủ ô · Console không "Missing script" |
| đổi ngôn ngữ trong Play | chạy `docs/tools/localization_probe/switch.cs` của dự án (lệnh, bảng đọc kết quả ở `README.md` cạnh nó) trước và sau khi chuyển: hai file ra giống nhau |
| chữ ở mọi màn | chạy `docs/tools/localization_probe/texts.cs` với `VARS="LANG=en"` trước và sau khi chuyển: `texts_en.tsv` chỉ khác đồng hồ. `LocalizationProbe` (`Editor/Localization/`) đọc `_fallback`, `_current`, `_texts`, `LanguageChanged` bằng tên: gõ khác tên thì ca `LocalizationProbe_MarksEveryText_BeforeListenersHear` đỏ, sửa ở đó |
| Plan này | xoá cùng `.meta`; sửa con trỏ trong `Structure.md` |
| chơi thử | bảng Kịch bản, qua cheat đổi ngôn ngữ |

## Không làm · Mở rộng sau

| | Phương án | Vì sao |
|---|---|---|
| bỏ | nạp file chữ bằng Addressables hay `Resources` | mười ngôn ngữ ước khoảng 100 KB; nạp bất đồng bộ làm màn đầu tiên hiện sai ngôn ngữ một nhịp |
| bỏ | tra chữ theo vị trí trong mảng | chèn một câu vào giữa làm lệch mọi câu sau |
| bỏ | gán `UniText.Text` từ component | ghi đè chữ đã author và làm prefab bẩn; resolver chỉ đổi chữ hiển thị |
| bỏ | service tự lưu ngôn ngữ người chơi chọn | chưa có màn chọn; ai sở hữu lựa chọn thì lưu, rồi gọi `SetLanguageAsync` |
| bỏ | câu chưa dịch thì ném | một câu sót không được chặn màn hình của người chơi |
| sau | nạp font riêng từng ngôn ngữ lúc chạy | font cắt còn bộ chữ phổ thông (`docs/Editor/LocalizationImport.md` › Font cắt) nằm sẵn trong build. Số đo bộ nhớ, cỡ build đòi thì tách: `SetLanguageAsync` đã bất đồng bộ, chờ font xong rồi mới báo `LanguageChanged` |
| sau | quy tắc số nhiều | khi có câu mà danh từ đổi theo số: thêm key đuôi `.one`, `.other` |
