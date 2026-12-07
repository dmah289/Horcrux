"""Dựng trang tri thức của một dự án hay dòng game trong `GameKnowledge~`: viết lại mục lục trong `Description.md` và
sinh `Description.html` từ `Description.md`, các file vai trò, `Questions.md`. Model không viết HTML — mỗi phiên học
chạy lại lệnh này, không tốn token. Khuôn khối, tên vai trò, icon: `GameKnowledge~/README.md`. Cách dùng:
`docs/Editor/KnowledgeHtml.md`.

    python -X utf8 -I knowledge_html.py build [<thư mục dự án hoặc dòng> ...]   # bỏ trống = mọi dự án và dòng

Mã thoát 1 khi có khối sai khuôn (dòng nhãn, vai trò lạ trong `Ràng buộc từ`); trang vẫn dựng để developer xem.
"""
import html
import pathlib
import re
import sys

HORCRUX = pathlib.Path(__file__).resolve().parent.parent.parent
KB = HORCRUX / "GameKnowledge~"
# Gốc dự án chứa Horcrux (thư mục gần nhất phía trên có ProjectSettings/ProjectSettings.asset); tài liệu module dự án
# tính từ đây. Không chỉ xét thư mục ProjectSettings/: package UI hay tạo Assets/ProjectSettings/ cho asset cài đặt riêng.
PROJECT = next((p for p in HORCRUX.parents if (p / "ProjectSettings" / "ProjectSettings.asset").is_file()),
               HORCRUX.parent.parent)
TOC_MARK = "<!-- knowledge_html.py dựng mục này từ file vai trò; không sửa tay -->"
KINDS = ("thêm mới", "thay đổi")
SOURCES = ("developer nói", "bộ phận xác nhận", "suy luận, chưa xác nhận")
LABEL = re.compile(r"^`(\d{4}-\d{2})` · gặp (\d+) · (" + "|".join(KINDS) + r") · nguồn: (" +
                   "|".join(map(re.escape, SOURCES)) + r")( · giả thuyết từ một dự án)?$")
Q_LABEL = re.compile(r"^`(\d{4}-\d{2}-\d{2})` · hỏi: (.+?) · khối chờ: (.+)$")
FIELD = re.compile(r"\*\*([^*]+?):\*\*")
REF = re.compile(r"^`([^`]+)`(?: › (.+))?$")  # một vế của trường nối: `tên` › mục, hay `đường dẫn`


def rel(p):
    """Đường dẫn để báo: tính từ kho; thư mục ngoài kho (fixture thử script trong thư mục tạm) thì giữ nguyên."""
    p = p.resolve()
    return p.relative_to(KB).as_posix() if p.is_relative_to(KB) else p.as_posix()


def refs(text):
    """Các vế `tên` › mục của một trường nối, cách nhau bằng ` · `."""
    return [(m.group(1), (m.group(2) or "").strip()) for part in text.split(" · ") if (m := REF.match(part.strip()))]


def check_dev(name, section, general):
    """Lỗi nếu `Hiện thực` trỏ skill, rule, mục hay tài liệu không có. Trỏ một chiều: kho → Horcrux, dự án."""
    if "/" in name:
        if (HORCRUX / name).exists():
            return None
        if general:
            return f"trỏ tài liệu ngoài Horcrux `{name}` (khối General không gọi dự án)"
        return None if (PROJECT / name).exists() else f"trỏ tài liệu không có `{name}`"
    files = [HORCRUX / "Agent" / k / name / f for k in ("Skills", "Rules") for f in ("SKILL.md", "RULE.md", "reference.md")]
    files = [f for f in files if f.exists()]
    if not files:
        return f"trỏ skill, rule không có `{name}`"
    if section and not any(re.search(rf"(?m)^#+ {re.escape(section)}\s*$", f.read_text(encoding="utf-8")) for f in files):
        return f"trỏ mục không có `{name}` › {section}"
    return None


def roles():
    """{tên vai trò: icon} theo thứ tự ở bảng `## Vai trò` của README — một nơi định nghĩa."""
    text = (KB / "README.md").read_text(encoding="utf-8")
    block = re.split(r"^## ", text.split("## Vai trò", 1)[1], maxsplit=1, flags=re.M)[0]
    return {name: icon or "circle" for name, icon in
            re.findall(r"^\| `([A-Za-z0-9]+)` \|.*?(?:\| `([a-z0-9-]+)` )?\|$", block, re.M)}


def split_blocks(text):
    """(tiêu đề, các dòng) của mỗi khối `### `."""
    out = []
    for chunk in re.split(r"(?m)^(?=### )", text.replace("\r\n", "\n"))[1:]:
        lines = chunk.rstrip("\n").split("\n")
        out.append((lines[0][4:].strip(), lines[1:]))
    return out


def role_files(root, role):
    """`<VaiTrò>.md`, hoặc `<VaiTrò>/*.md` khi file đã tách theo chủ đề."""
    single = root / f"{role}.md"
    return [single] if single.exists() else sorted((root / role).glob("*.md"))


def parse_block(title, lines, where, errors):
    label = lines[0] if lines else ""
    m = LABEL.match(label)
    if not m:
        errors.append(f"{where}: khối \"{title}\" sai dòng nhãn: {label[:80]}")
    body = " ".join(l.strip() for l in lines[1:] if l.strip())
    parts = FIELD.split(body)
    fields = {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}
    return {"title": title, "month": m.group(1) if m else "", "seen": m.group(2) if m else "?",
            "kind": m.group(3) if m else "", "source": m.group(4) if m else "", "hypo": bool(m and m.group(5)),
            "fields": fields}


def load(root, known):
    errors = []
    by_role = {}
    for role in known:
        blocks = []
        for f in role_files(root, role):
            topic = f.stem if f.parent.name == role else None
            for title, lines in split_blocks(f.read_text(encoding="utf-8")):
                b = parse_block(title, lines, rel(f), errors)
                b["file"], b["topic"] = f, topic
                blocks.append(b)
        if blocks:
            by_role[role] = blocks
    for f in root.glob("*.md"):
        if f.stem not in known and f.name != "Questions.md":
            errors.append(f"{rel(f)}: không phải tên vai trò trong README")
    titles = {role: {b["title"] for b in blocks} for role, blocks in by_role.items()}
    general = root.resolve().parent.name == "General"
    for role, blocks in by_role.items():
        for b in blocks:
            where = f"{role}: khối \"{b['title']}\""
            for field in ("Ràng buộc từ", "Liên quan"):
                for other, title in refs(b["fields"].get(field, "")):
                    if other not in known:
                        errors.append(f"{where} {field.lower()} vai trò lạ `{other}`")
                    elif title not in titles.get(other, ()):
                        errors.append(f"{where} {field.lower()} khối không có `{other}` › {title}")
            for name, section in refs(b["fields"].get("Hiện thực", "")):
                if err := check_dev(name, section, general):
                    errors.append(f"{where} hiện thực {err}")
    questions = []
    qf = root / "Questions.md"
    if qf.exists():
        for title, lines in split_blocks(qf.read_text(encoding="utf-8")):
            m = Q_LABEL.match(lines[0]) if lines else None
            if not m:
                errors.append(f"Questions.md: câu \"{title}\" sai dòng nhãn")
            questions.append({"title": title, "date": m.group(1) if m else "", "who": m.group(2) if m else "",
                              "wait": m.group(3) if m else "", "text": " ".join(l.strip() for l in lines[1:] if l.strip())})
    return by_role, questions, errors


# ---------- mục lục ----------


def write_toc(desc, root, by_role):
    lines = [TOC_MARK]
    if not by_role:
        lines.append("Chưa có khối nào.")
    for role, blocks in by_role.items():
        rel = role_files(root, role)[0].relative_to(root).as_posix() if blocks[0]["topic"] is None else f"{role}/"
        lines.append(f"- [`{role}`](../{rel}) · {len(blocks)} khối")
        lines += [f"  - {(b['topic'] + ' › ') if b['topic'] else ''}{b['title']}" for b in blocks]
    text = desc.read_text(encoding="utf-8")
    head, sep, tail = text.partition("## Mục lục")
    if not sep:
        head, tail = text.rstrip("\n") + "\n\n", ""
    rest = re.split(r"(?m)^## ", tail, maxsplit=1)
    after = ("\n## " + rest[1]) if len(rest) > 1 else ""
    new = head + "## Mục lục\n\n" + "\n".join(lines) + "\n" + after
    if new != text:
        desc.write_text(new, encoding="utf-8", newline="\n")


# ---------- HTML ----------
# Font, icon, sơ đồ nạp từ CDN, ghim phiên bản; nội dung nằm sẵn trong HTML nên mất mạng hay tắt script vẫn đọc đủ
# (luật `.html` ở `Agent/Rules/docs/reference.md`). Trang không ghi ngày dựng: dựng lại khi kho không đổi thì không ra diff.

LUCIDE = "https://cdn.jsdelivr.net/npm/lucide@0.468.0/dist/umd/lucide.min.js"
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.esm.min.mjs"
FONTS = ("https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800"
         "&family=JetBrains+Mono:wght@400;600&display=swap")


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    return re.sub(r"(?<!\w)\*([^*]+)\*(?!\w)", r"<i>\1</i>", s)


def md_html(text):
    """Đủ cho phần Tổng quan: tiêu đề, đoạn, gạch đầu dòng, chữ trong dòng."""
    out, para, items = [], [], []

    def flush():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>"); para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>"); items.clear()

    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("<!--"):
            flush()
        elif s.startswith("#"):
            flush()
            level = min(len(s) - len(s.lstrip("#")) + 1, 4)
            out.append(f"<h{level}>{inline(s.lstrip('#').strip())}</h{level}>")
        elif s.startswith("- "):
            if para:
                flush()
            items.append(s[2:])
        elif items and line.startswith("  "):
            items[-1] += " " + s
        else:
            para.append(s)
    flush()
    return "\n".join(out)


SOURCE_CLASS = {"developer nói": "dev", "bộ phận xác nhận": "team", "suy luận, chưa xác nhận": "guess"}
FIELD_ORDER = ("Tình huống", "Quyết định", "Vì", "Ràng buộc từ", "Áp khi", "Trước → Sau", "Vì sao đổi", "Liên quan",
               "Hiện thực", "Tham khảo", "Từ")

CSS = """
:root{--bg:#f7f7fb;--surface:#fff;--surface-2:#f0f1f8;--line:#e2e4ef;--text:#1b1d2a;--muted:#5d6177;
--accent:#5b5bf0;--accent-2:#0ea5a4;--add:#16a34a;--change:#d97706;--dev:#2563eb;--team:#0891b2;--guess:#dc2626;
--hypo:#6b7280;--code-bg:#f3f4fa;--shadow:0 1px 2px rgba(20,20,50,.05),0 8px 24px rgba(20,20,50,.06);
--font:'Be Vietnam Pro',system-ui,-apple-system,'Segoe UI',sans-serif;--mono:'JetBrains Mono',ui-monospace,Consolas,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#0f1117;--surface:#171a23;--surface-2:#1e2230;--line:#2a2f40;
--text:#e7e9f3;--muted:#9aa0b8;--accent:#8b8bff;--accent-2:#2dd4bf;--add:#4ade80;--change:#fbbf24;--dev:#60a5fa;
--team:#22d3ee;--guess:#f87171;--hypo:#9ca3af;--code-bg:#1b1f2b;
--shadow:0 1px 2px rgba(0,0,0,.3),0 8px 24px rgba(0,0,0,.25)}}
*{box-sizing:border-box}html{scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.65 var(--font)}
code{font-family:var(--mono);font-size:.86em;background:var(--code-bg);padding:.1em .4em;border-radius:6px}
.layout{display:grid;grid-template-columns:230px minmax(0,1fr);max-width:1200px;margin:0 auto;gap:36px;padding:0 24px}
nav.toc{position:sticky;top:0;align-self:start;max-height:100vh;overflow:auto;padding:28px 0}
nav.toc .brand{font-weight:800;margin-bottom:14px}
nav.toc a{display:flex;gap:8px;align-items:center;padding:6px 10px;border-radius:8px;color:var(--muted);
text-decoration:none;font-size:.9rem;border-left:2px solid transparent}
nav.toc a:hover{background:var(--surface-2);color:var(--text)}
nav.toc a.on{color:var(--accent);border-left-color:var(--accent);background:var(--surface-2);font-weight:600}
nav.toc .n{margin-left:auto;font:600 .75rem var(--mono)}
nav.toc svg{width:16px;height:16px}
main{padding:28px 0 72px;min-width:0}
header.hero{background:linear-gradient(135deg,var(--accent),var(--accent-2));color:#fff;border-radius:20px;
padding:32px 34px;box-shadow:var(--shadow)}
header.hero h1{margin:0;font-size:2rem;letter-spacing:-.02em}
header.hero .line{opacity:.9;margin-top:4px}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:22px}
.stat{background:rgba(255,255,255,.15);border:1px solid rgba(255,255,255,.3);border-radius:12px;padding:10px 14px}
.stat b{display:block;font-size:1.5rem;line-height:1.2}.stat span{font-size:.82rem;opacity:.92}
section{margin-top:44px;scroll-margin-top:16px}
h2{display:flex;gap:10px;align-items:center;font-size:1.35rem;margin:0 0 14px}
h2 .ico{width:34px;height:34px;border-radius:10px;display:grid;place-items:center;background:var(--surface-2);color:var(--accent)}
h2 .ico svg{width:18px;height:18px}h2 .count{font:600 .8rem var(--mono);color:var(--muted)}
.card{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:18px 20px;box-shadow:var(--shadow)}
.overview p:first-child{margin-top:0}.overview :last-child{margin-bottom:0}
.filters{display:none;gap:8px;flex-wrap:wrap;align-items:center;margin-top:28px;position:sticky;top:0;z-index:2;
background:var(--bg);padding:10px 0}
.js .filters{display:flex}
.filters input{flex:1 1 220px;font:inherit;color:inherit;background:var(--surface);border:1px solid var(--line);
border-radius:10px;padding:8px 12px}
.chip{font:inherit;font-size:.82rem;cursor:pointer;border:1px solid var(--line);background:var(--surface);color:var(--muted);
border-radius:999px;padding:5px 12px}
.chip.on{background:var(--accent);border-color:var(--accent);color:#fff}
.blocks{display:grid;gap:14px}
.block{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--add);border-radius:12px;
padding:16px 20px;box-shadow:var(--shadow)}
.block.change{border-left-color:var(--change)}
.block h3{margin:0 0 6px;font-size:1.02rem}
.meta{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:.8rem;color:var(--muted);margin-bottom:10px}
.tag{display:inline-block;padding:1px 9px;border-radius:999px;font-weight:600;font-size:.74rem;color:#fff}
.add{background:var(--add)}.change-t{background:var(--change)}.dev{background:var(--dev)}.team{background:var(--team)}
.guess{background:var(--guess)}.hypo{background:var(--hypo)}
.block.guess-src{border-style:dashed dashed dashed solid}
dl{margin:0;display:grid;grid-template-columns:max-content minmax(0,1fr);gap:6px 14px;font-size:.93rem}
dt{font-weight:600;color:var(--muted)}dd{margin:0}
.diagram{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:18px;box-shadow:var(--shadow);
overflow-x:auto;margin-bottom:14px}
pre.mermaid{margin:0;font:.8rem var(--mono);color:var(--muted);white-space:pre}
pre.mermaid[data-processed]{display:flex;justify-content:center}
.table-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:14px;background:var(--surface);box-shadow:var(--shadow)}
table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{text-align:left;padding:10px 14px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:var(--surface-2);font-weight:600}tr:last-child td{border-bottom:0}
td.d{white-space:nowrap}.empty{color:var(--muted)}.hidden{display:none!important}
@media (max-width:940px){.layout{grid-template-columns:1fr;gap:0}nav.toc{position:static;max-height:none;padding-bottom:0}
.stats{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:560px){dl{grid-template-columns:1fr}dt{margin-top:6px}header.hero{padding:24px 20px}}
@media print{nav.toc,.filters{display:none!important}.layout{display:block}
header.hero{background:none;color:var(--text);border:1px solid var(--line)}.stat{border-color:var(--line)}
.block,.card,.diagram,.table-wrap{box-shadow:none;break-inside:avoid}}
"""

SCRIPT = """
if (window.lucide) lucide.createIcons();
(function(){
  // Lọc chạy theo sự kiện gõ, bấm; không có vòng lặp nền.
  const q = document.getElementById('q'), blocks = [...document.querySelectorAll('.block')];
  if (!q) return;
  const on = {kind: '', source: ''};
  function apply(){
    const t = q.value.trim().toLowerCase();
    blocks.forEach(b => b.classList.toggle('hidden',
      (on.kind && b.dataset.kind !== on.kind) || (on.source && b.dataset.source !== on.source) ||
      (t && !b.textContent.toLowerCase().includes(t))));
    document.querySelectorAll('section.role').forEach(s =>
      s.classList.toggle('hidden', !s.querySelector('.block:not(.hidden)')));
  }
  q.addEventListener('input', apply);
  document.querySelectorAll('.chip').forEach(c => c.addEventListener('click', () => {
    const k = c.dataset.k, v = c.dataset.v;
    on[k] = on[k] === v ? '' : v;
    document.querySelectorAll('.chip[data-k="' + k + '"]').forEach(x => x.classList.toggle('on', on[k] === x.dataset.v));
    apply();
  }));
})();
(function(){
  if (!('IntersectionObserver' in window)) return;
  const links = {};
  document.querySelectorAll('nav.toc a[href^="#"]').forEach(a => links[a.getAttribute('href').slice(1)] = a);
  const spy = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    Object.values(links).forEach(a => a.classList.remove('on'));
    if (links[e.target.id]) links[e.target.id].classList.add('on');
  }), {rootMargin: '-25% 0px -70% 0px'});
  document.querySelectorAll('main section[id]').forEach(s => spy.observe(s));
})();
"""

MERMAID_INIT = """
import mermaid from '%s';
// Mermaid không đọc var() — đọc bảng màu một lần.
const css = getComputedStyle(document.documentElement), v = n => css.getPropertyValue(n).trim();
mermaid.initialize({startOnLoad: false, theme: 'base', fontFamily: v('--font'), themeVariables: {
  fontFamily: v('--font'), fontSize: '14px', primaryColor: v('--surface-2'), primaryTextColor: v('--text'),
  primaryBorderColor: v('--accent'), lineColor: v('--muted'), edgeLabelBackground: v('--surface'),
  background: v('--surface')}, flowchart: {curve: 'basis'}});
await mermaid.run({querySelector: 'pre.mermaid'});
"""


def block_html(b):
    kind_cls = "add" if b["kind"] == "thêm mới" else "change-t"
    src_cls = SOURCE_CLASS.get(b["source"], "guess")
    tags = (f'<span class="tag {kind_cls}">{b["kind"] or "?"}</span>'
            f'<span class="tag {src_cls}">{html.escape(b["source"] or "?")}</span>'
            + ('<span class="tag hypo">giả thuyết từ một dự án</span>' if b["hypo"] else ""))
    topic = f" · {html.escape(b['topic'])}" if b["topic"] else ""
    rows = "".join(f"<dt>{k}</dt><dd>{inline(b['fields'][k])}</dd>" for k in FIELD_ORDER if b["fields"].get(k))
    rows += "".join(f"<dt>{inline(k)}</dt><dd>{inline(v)}</dd>" for k, v in b["fields"].items() if k not in FIELD_ORDER)
    cls = "block" + (" change" if b["kind"] == "thay đổi" else "") + (" guess-src" if src_cls == "guess" else "")
    return (f'<article class="{cls}" data-kind="{html.escape(b["kind"])}" data-source="{html.escape(b["source"])}">'
            f'<h3>{inline(b["title"])}</h3><div class="meta">{tags}<span>{b["month"]} · gặp {b["seen"]}{topic}</span></div>'
            f"<dl>{rows}</dl></article>")


def mermaid_label(s, limit=42):
    s = s if len(s) <= limit else s[:limit - 1] + "…"
    return html.escape(s.replace('"', "'"), quote=False)


def page(root, by_role, questions, icons):
    desc = (root / "Description" / "Description.md").read_text(encoding="utf-8")
    title = next((l[2:].strip() for l in desc.splitlines() if l.startswith("# ")), root.name)
    overview = desc.split("## Mục lục")[0]
    line = next((l.strip() for l in overview.splitlines() if l.startswith("Dòng:")), "")
    overview = "\n".join(l for l in overview.splitlines()
                         if not l.startswith(("# ", "Dòng:")) and l.strip() != "## Tổng quan")
    all_blocks = [b for bs in by_role.values() for b in bs]
    cross = [(role, b["title"], o, t) for role, bs in by_role.items() for b in bs
             for o, t in refs(b["fields"].get("Ràng buộc từ", ""))]
    related = [(role, b["title"], o, t) for role, bs in by_role.items() for b in bs
               for o, t in refs(b["fields"].get("Liên quan", ""))]
    dev = [(role, b["title"], b["fields"]["Hiện thực"]) for role, bs in by_role.items() for b in bs
           if b["fields"].get("Hiện thực")]

    nav = ['<a href="#tong-quan"><i data-lucide="book-open"></i>Tổng quan</a>']
    nav += [f'<a href="#{r}"><i data-lucide="{icons.get(r, "circle")}"></i>{r}<span class="n">{len(bs)}</span></a>'
            for r, bs in by_role.items()]
    nav.append('<a href="#links"><i data-lucide="git-compare-arrows"></i>Liên hệ giữa vai trò'
               f'<span class="n">{len(cross) + len(related)}</span></a>')
    nav.append('<a href="#dev"><i data-lucide="code-xml"></i>Phía developer'
               f'<span class="n">{len(dev)}</span></a>')
    if questions:
        nav.append(f'<a href="#questions"><i data-lucide="message-circle-question"></i>Câu hỏi chờ'
                   f'<span class="n">{len(questions)}</span></a>')

    guess = sum(b["source"] == "suy luận, chưa xác nhận" for b in all_blocks)
    stats = [(len(by_role), "vai trò có khối"), (len(all_blocks), "khối tri thức"),
             (guess, "khối chưa xác nhận"), (len(questions), "câu hỏi chờ")]
    parts = [f'<header class="hero"><h1>{html.escape(title)}</h1>'
             + (f'<div class="line">{inline(line)}</div>' if line else "")
             + '<div class="stats">' + "".join(f"<div class=\"stat\"><b>{n}</b><span>{t}</span></div>" for n, t in stats)
             + "</div></header>",
             f'<section id="tong-quan"><h2><span class="ico"><i data-lucide="book-open"></i></span>Tổng quan</h2>'
             f'<div class="card overview">{md_html(overview)}</div></section>']

    if all_blocks:
        chips = "".join(f'<button class="chip" data-k="kind" data-v="{k}">{k}</button>' for k in KINDS)
        chips += "".join(f'<button class="chip" data-k="source" data-v="{s}">{s}</button>' for s in SOURCES)
        parts.append(f'<div class="filters"><input id="q" type="search" placeholder="Tìm trong khối…">{chips}</div>')
    for role, blocks in by_role.items():
        parts.append(f'<section class="role" id="{role}"><h2><span class="ico"><i data-lucide="{icons.get(role, "circle")}">'
                     f'</i></span>{role}<span class="count">{len(blocks)} khối</span></h2>'
                     '<div class="blocks">' + "".join(block_html(b) for b in blocks) + "</div></section>")
    if not by_role:
        parts.append('<section><p class="empty">Chưa có khối tri thức nào.</p></section>')

    parts.append('<section id="links"><h2><span class="ico"><i data-lucide="git-compare-arrows"></i></span>'
                 'Liên hệ giữa vai trò</h2>')
    if cross or related:
        # Nét liền: vai trò ra quyết định ép vai trò kia. Nét chấm: cùng quyết định, không ép.
        edges = [f'  {o} -- "{mermaid_label(t)}" --> {r}' for r, bt, o, t in cross]
        edges += [f'  {r} -. "{mermaid_label(bt)}" .- {o}' for r, bt, o, t in related]
        parts.append('<div class="diagram"><pre class="mermaid">flowchart LR\n' + "\n".join(edges) + "\n</pre></div>")
        parts.append('<div class="table-wrap"><table><tr><th>Loại</th><th>Vai trò</th><th>Khối</th><th>Nối tới</th>'
                     "<th>Khối</th></tr>" + "".join(
                         f"<tr><td>ràng buộc</td><td>{o}</td><td>{inline(t)}</td><td>{r}</td><td>{inline(bt)}</td></tr>"
                         for r, bt, o, t in cross) + "".join(
                         f"<tr><td>liên quan</td><td>{r}</td><td>{inline(bt)}</td><td>{o}</td><td>{inline(t)}</td></tr>"
                         for r, bt, o, t in related) + "</table></div>")
    else:
        parts.append('<p class="empty">Chưa có.</p>')
    parts.append("</section>")
    parts.append('<section id="dev"><h2><span class="ico"><i data-lucide="code-xml"></i></span>Phía developer</h2>')
    if dev:
        parts.append('<div class="table-wrap"><table><tr><th>Vai trò</th><th>Khối</th>'
                     "<th>Tri thức developer dựng, đo điều này</th></tr>" + "".join(
                         f"<tr><td>{r}</td><td>{inline(t)}</td><td>{inline(d)}</td></tr>" for r, t, d in dev)
                     + "</table></div>")
    else:
        parts.append('<p class="empty">Chưa có khối nào trỏ sang tri thức developer.</p>')
    parts.append("</section>")
    if questions:
        parts.append('<section id="questions"><h2><span class="ico"><i data-lucide="message-circle-question"></i></span>'
                     'Câu hỏi đang chờ</h2><div class="table-wrap"><table><tr><th>Câu hỏi</th><th>Hỏi</th>'
                     "<th>Khối chờ</th><th>Ngày</th></tr>" + "".join(
                         f"<tr><td><b>{inline(q['title'])}</b><br>{inline(q['text'])}</td><td>{inline(q['who'])}</td>"
                         f"<td>{inline(q['wait'])}</td><td class=\"d\">{q['date']}</td></tr>" for q in questions)
                     + "</table></div></section>")

    head = (f'<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title>'
            "<script>document.documentElement.classList.add('js')</script>"
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            f'<link rel="stylesheet" href="{html.escape(FONTS)}"><style>{CSS}</style></head><body>\n')
    body = (f'<div class="layout"><nav class="toc" aria-label="Mục lục"><div class="brand">{html.escape(title)}</div>'
            + "".join(nav) + "</nav><main>\n" + "\n".join(parts) + "\n</main></div>\n")
    tail = f'<script src="{LUCIDE}"></script><script>{SCRIPT}</script>'
    if cross or related:
        tail += f'<script type="module">{MERMAID_INIT % MERMAID}</script>'
    return head + body + tail + "\n</body></html>\n"


def build(root, icons):
    root = root.resolve()
    desc = root / "Description" / "Description.md"
    if not desc.exists():
        return [f"{root}: thiếu Description/Description.md"]
    by_role, questions, errors = load(root, icons)
    write_toc(desc, root, by_role)
    out = root / "Description" / "Description.html"
    out.write_text(page(root, by_role, questions, icons), encoding="utf-8", newline="\n")
    n = sum(len(b) for b in by_role.values())
    print(f"{rel(out)}: {len(by_role)} vai trò, {n} khối, {len(questions)} câu hỏi")
    return errors


def main(args):
    if not args or args[0] != "build":
        print(__doc__)
        return 2
    roots = [pathlib.Path(a) for a in args[1:]] or \
        sorted(p for top in ("Projects", "General") for p in (KB / top).glob("*") if p.is_dir())
    icons = roles()
    errors = [e for r in roots for e in build(r, icons)]
    for e in errors:
        print("SAI KHUÔN", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
