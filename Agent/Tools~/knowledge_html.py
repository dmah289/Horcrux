"""Dựng trang tri thức của một dự án hay dòng game trong `GameKnowledge~`: viết lại mục lục trong `Description.md` và
sinh `Description.html` tự chứa từ `Description.md`, các file vai trò, `Questions.md`. Model không viết HTML — mỗi phiên học
chạy lại lệnh này, không tốn token. Khuôn khối, tên vai trò: `GameKnowledge~/README.md`. Cách dùng:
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
TOC_MARK = "<!-- knowledge_html.py dựng mục này từ file vai trò; không sửa tay -->"
KINDS = ("thêm mới", "thay đổi")
SOURCES = ("developer nói", "bộ phận xác nhận", "suy luận, chưa xác nhận", "thị trường")
LABEL = re.compile(r"^`(\d{4}-\d{2})` · gặp (\d+) · (" + "|".join(KINDS) + r") · nguồn: (" +
                   "|".join(map(re.escape, SOURCES)) + r")( · giả thuyết từ một dự án)?$")
Q_LABEL = re.compile(r"^`(\d{4}-\d{2}-\d{2})` · hỏi: (.+?) · khối chờ: (.+)$")
FIELD = re.compile(r"\*\*([^*]+?):\*\*")
CROSS = re.compile(r"`([A-Za-z0-9]+)` › ([^*]+)")


def roles():
    """Tên vai trò theo thứ tự ở bảng `## Tám vai trò` của README — một nơi định nghĩa."""
    text = (KB / "README.md").read_text(encoding="utf-8")
    block = re.split(r"^## ", text.split("## Tám vai trò", 1)[1], maxsplit=1, flags=re.M)[0]
    return re.findall(r"^\| `([A-Za-z0-9]+)` \|", block, re.M)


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


def load(root):
    errors, known = [], roles()
    by_role = {}
    for role in known:
        blocks = []
        for f in role_files(root, role):
            topic = f.stem if f.parent.name == role else None
            for title, lines in split_blocks(f.read_text(encoding="utf-8")):
                b = parse_block(title, lines, f.relative_to(KB).as_posix(), errors)
                b["file"], b["topic"] = f, topic
                blocks.append(b)
        if blocks:
            by_role[role] = blocks
    for f in root.glob("*.md"):
        if f.stem not in known and f.name != "Questions.md":
            errors.append(f"{f.relative_to(KB).as_posix()}: không phải tên vai trò trong README")
    for role, blocks in by_role.items():
        for b in blocks:
            src = b["fields"].get("Ràng buộc từ", "")
            for other, _ in CROSS.findall(src):
                if other not in known:
                    errors.append(f"{role}: khối \"{b['title']}\" ràng buộc từ vai trò lạ `{other}`")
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


SOURCE_CLASS = {"developer nói": "dev", "bộ phận xác nhận": "team", "suy luận, chưa xác nhận": "guess",
                "thị trường": "market"}
FIELD_ORDER = ("Tình huống", "Quyết định", "Vì", "Ràng buộc từ", "Áp khi", "Trước → Sau", "Vì sao đổi", "Từ")

CSS = """
body{font:15px/1.55 system-ui,sans-serif;max-width:960px;margin:0 auto;padding:24px;color:#222;background:#fafafa}
h1{margin:0 0 4px}h2{margin-top:36px;border-bottom:2px solid #ddd;padding-bottom:4px}
nav a{margin-right:12px}code{background:#eee;padding:0 4px;border-radius:3px}
.block{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px 16px;margin:12px 0}
.block h3{margin:0 0 6px;font-size:16px}.meta{font-size:13px;color:#666;margin-bottom:8px}
.tag{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12px;margin-right:6px;color:#fff}
.add{background:#2e7d32}.change{background:#ef6c00}.dev{background:#1565c0}.team{background:#00838f}
.guess{background:#c62828}.market{background:#6a1b9a}.hypo{background:#757575}
dl{margin:0;display:grid;grid-template-columns:max-content 1fr;gap:4px 12px}dt{font-weight:600;color:#444}dd{margin:0}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #ddd;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f0f0f0}.empty{color:#888}
"""


def block_html(b):
    kind = f'<span class="tag {"add" if b["kind"] == "thêm mới" else "change"}">{b["kind"] or "?"}</span>'
    src = f'<span class="tag {SOURCE_CLASS.get(b["source"], "guess")}">{html.escape(b["source"] or "?")}</span>'
    hypo = '<span class="tag hypo">giả thuyết từ một dự án</span>' if b["hypo"] else ""
    topic = f" · {html.escape(b['topic'])}" if b["topic"] else ""
    rows = "".join(f"<dt>{k}</dt><dd>{inline(b['fields'][k])}</dd>" for k in FIELD_ORDER if b["fields"].get(k))
    rows += "".join(f"<dt>{inline(k)}</dt><dd>{inline(v)}</dd>" for k, v in b["fields"].items() if k not in FIELD_ORDER)
    return (f'<div class="block"><h3>{inline(b["title"])}</h3><div class="meta">{kind}{src}{hypo}'
            f'{b["month"]} · gặp {b["seen"]}{topic}</div><dl>{rows}</dl></div>')


def page(root, by_role, questions):
    desc = (root / "Description" / "Description.md").read_text(encoding="utf-8")
    title = next((l[2:].strip() for l in desc.splitlines() if l.startswith("# ")), root.name)
    overview = desc.split("## Mục lục")[0]
    overview = "\n".join(l for l in overview.splitlines() if not l.startswith("# "))
    nav = "".join(f'<a href="#{r}">{r} ({len(bs)})</a>' for r, bs in by_role.items())
    nav += '<a href="#cross">Ràng buộc chéo</a>' + ('<a href="#questions">Câu hỏi</a>' if questions else "")
    parts = [f"<h1>{html.escape(title)}</h1>", f"<nav>{nav}</nav>", md_html(overview)]
    for role, blocks in by_role.items():
        parts.append(f'<h2 id="{role}">{role}</h2>' + "".join(block_html(b) for b in blocks))
    cross = [(role, b["title"], o, t.strip()) for role, bs in by_role.items() for b in bs
             for o, t in CROSS.findall(b["fields"].get("Ràng buộc từ", ""))]
    parts.append('<h2 id="cross">Ràng buộc chéo</h2>')
    parts.append("<table><tr><th>Vai trò ra quyết định</th><th>Khối</th><th>Ràng buộc</th><th>Khối bị ràng buộc</th></tr>" +
                 "".join(f"<tr><td>{o}</td><td>{inline(t)}</td><td>{r}</td><td>{inline(bt)}</td></tr>"
                         for r, bt, o, t in cross) + "</table>" if cross else '<p class="empty">Chưa có.</p>')
    if questions:
        parts.append('<h2 id="questions">Câu hỏi đang chờ</h2><table><tr><th>Câu hỏi</th><th>Hỏi</th><th>Khối chờ</th>'
                     "<th>Ngày</th></tr>" + "".join(
                         f"<tr><td><b>{inline(q['title'])}</b><br>{inline(q['text'])}</td><td>{inline(q['who'])}</td>"
                         f"<td>{inline(q['wait'])}</td><td>{q['date']}</td></tr>" for q in questions) + "</table>")
    if not by_role:
        parts.append('<p class="empty">Chưa có khối tri thức nào.</p>')
    return (f'<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f"<style>{CSS}</style></head><body>\n" + "\n".join(parts) + "\n</body></html>\n")


def build(root):
    root = root.resolve()
    desc = root / "Description" / "Description.md"
    if not desc.exists():
        return [f"{root}: thiếu Description/Description.md"]
    by_role, questions, errors = load(root)
    write_toc(desc, root, by_role)
    out = root / "Description" / "Description.html"
    out.write_text(page(root, by_role, questions), encoding="utf-8", newline="\n")
    n = sum(len(b) for b in by_role.values())
    print(f"{out.relative_to(KB).as_posix()}: {len(by_role)} vai trò, {n} khối, {len(questions)} câu hỏi")
    return errors


def main(args):
    if not args or args[0] != "build":
        print(__doc__)
        return 2
    roots = [pathlib.Path(a) for a in args[1:]] or \
        sorted(p for top in ("Projects", "General") for p in (KB / top).glob("*") if p.is_dir())
    errors = [e for r in roots for e in build(r)]
    for e in errors:
        print("SAI KHUÔN", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
