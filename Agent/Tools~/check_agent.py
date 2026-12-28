"""Kiểm bộ Agent/ của Horcrux: con trỏ, định nghĩa, trần kích thước (cả mỗi mục `## ` của `reference.md`), tên dự án,
đường dẫn máy và type, namespace của code dự án lọt vào Horcrux (NT8), asmdef Horcrux tham chiếu asmdef dự án (NT4), mục
developer-only, nội dung so với mốc, và chỗ nối với phần mở rộng dự án đã đăng ký (`SETUP.md` › Phần mở rộng): tên rule,
skill không trùng, con trỏ và bảng chỉ dẫn của nó trúng đích, rồi lệnh kiểm riêng của nó.
Con trỏ gồm cả chiều ngược: mục `## ` của `reference.md` không có hàng Tra cứu, rule hay skill không hàng nào của bảng chỉ
dẫn gọi, thư mục rule, skill có trên đĩa mà chưa khai ở `RULES`, `SKILLS` — thứ không ai dẫn tới thì không bao giờ được đọc.
`all` còn in cảnh báo `CÓ THỂ ĐÃ NÂNG` (không tính lỗi) cho khối memory mà câu Làm phần lớn đã có ở luật, tra cứu hay tài
liệu công cụ cùng miền — khối nâng rồi mà chưa xoá; đối chiếu tay rồi `memory drop`. Cảnh báo theo file (Plan nhắc dự án)
gộp một dòng đếm; `--warnings` liệt kê từng file.

    python -X utf8 -I check_agent.py all [--base <git-ref>] [--own] [--warnings]
    python -X utf8 -I check_agent.py leaks <file | thư mục> ...
    python -X utf8 -I check_agent.py preserve <git-ref>
    python -X utf8 -I check_agent.py meta
    python -X utf8 -I check_agent.py selftest
    python -X utf8 -I check_agent.py memory drop <file> "<đầu tiêu đề>" ... [--dry-run]
    python -X utf8 -I check_agent.py memory move <từ> <tới> "<đầu tiêu đề>" ... [--dry-run]

`memory` dọn file memory theo khối `### `: <file> là tên trong `Agent/Memory/` (`workflow`, `inbox.md`) hoặc đường dẫn
(memory dự án `docs/agent-memory/x.md`); mỗi đầu tiêu đề phải khớp đúng một khối. Giữ kiểu xuống dòng của từng file. Từ
chối, không ghi gì, khi: `drop` mà tiêu đề còn được nhắc ở file khác · `move` mà dòng nhắc tiêu đề còn gọi tên file nguồn ·
file đích đã có khối cùng tiêu đề hay sẽ vượt trần memory.

`leaks` chỉ soát tên, type dự án, đường dẫn máy trong các file nêu tên (và asmdef Horcrux phụ thuộc dự án): hook commit dùng
khi commit không chạm `Agent/`.

Đối chứng (`docs/Editor/MutateCheck.md` › Bộ ca của `Agent/`): `check_agent_cases.json`; `all` đỏ khi một ca của cổng chặn
(`GATE_CASES`) không còn khớp code, cảnh báo với tool báo cáo.

`--own` chỉ kiểm file của Horcrux và chỗ nối (tên trùng, bảng chỉ dẫn của phần mở rộng trỏ hụt): bỏ con trỏ trong file
của phần mở rộng và lệnh kiểm riêng của nó. Hook chặn commit dùng cờ này cho commit vào Horcrux, vì lỗi của phần mở rộng
in theo đường dẫn dưới `Agent/` của nó, trùng đường dẫn tương đối với file Horcrux (`Memory/workflow.md`).
"""
import collections
import json
import os
import pathlib
import re
import subprocess
import sys
import uuid

AGENT = pathlib.Path(__file__).resolve().parent.parent
HORCRUX = AGENT.parent
RULES = ["workflow", "reuse-gate", "code-design", "async-presentation", "editor-first", "math-physics", "data-integrity", "docs", "lessons"]
SKILLS = ["feel-tune", "build-size", "compile-check", "ui-reskin", "demo-compare", "merge-audit", "changelog", "localize"]
# Đầu phiên chỉ đọc horcrux.md; WORKFLOW cho mọi việc làm, WORK cộng thêm reuse-gate cho việc tạo, sửa, lên Plan.
ALWAYS = []
WORKFLOW = ["workflow"]
WORK = ["workflow", "reuse-gate"]
CEIL = {"horcrux": 19 * 1024, "rule": int(14.15 * 1024), "skill": 8 * 1024, "memory": 11 * 1024, "section": 4 * 1024}
DEV_START, DEV_END = "<!-- DEVELOPER-ONLY: START", "<!-- DEVELOPER-ONLY: END -->"
# Nhãn của mọi dòng lỗi `all` in ra, định nghĩa một nơi: hook chặn commit (`agent_hooks.agent_errors`) lọc dòng theo
# `is_error_line`, selftest ở đây đỏ khi một lệnh `print` mang nhãn chưa khai.
LINE_ERRORS = ("KHÔNG CÓ FILE", "KHÔNG CÓ MỤC", "THIẾU BẢNG TRA CỨU", "TRA CỨU TRỎ HỤT", "MỤC KHÔNG CÓ HÀNG TRA CỨU",
               "DESCRIPTION HỎNG YAML", "CÒN BẪY NGOÀI MEMORY", "SAI DÒNG NHÃN", "THIẾU THẤY/VÌ/LÀM", "THIẾU CA EVAL",
               "CA EVAL CANH MỤC KHÔNG CÓ",
               "PHẦN MỞ RỘNG HỎNG", "TRÙNG TÊN", "BẢNG CHỈ DẪN TRỎ HỤT", "BẢNG CHỈ DẪN KHÔNG GỌI", "THƯ MỤC CHƯA KHAI",
               "TÊN DỰ ÁN TRONG HORCRUX", "TYPE DỰ ÁN TRONG HORCRUX", "HORCRUX PHỤ THUỘC DỰ ÁN", "CA ĐỐI CHỨNG LỆCH")
INLINE_ERRORS = ("VƯỢT TRẦN", "ĐÃ BỊ ĐỔI", "THIẾU DẤU")
WARN_LABELS = ("CÓ THỂ ĐÃ NÂNG", "CẢNH BÁO ĐỐI CHỨNG LỆCH")
GATE_CASES = ("agent_hooks_cases.json", "check_agent_cases.json")


def is_error_line(line):
    """Dòng `all` hay `leaks` in ra có phải dòng lỗi không."""
    line = line.strip()
    return line.startswith(LINE_ERRORS) or any(label in line for label in INLINE_ERRORS)
LABEL = re.compile(
    r"^`\d{4}-\d{2}` · vấp \d+ · (đã đo|đọc tài liệu|suy luận|chuyển sang, chưa kiểm lại)( · đúng với .+)?$")
# Mục là chuỗi trong backtick (`.md`) hoặc tối đa hai từ trơn; từ thứ hai có thể là chữ của câu chứa con trỏ.
POINTER = re.compile(r"`([a-z-]+)` › (tra cứu › )?(`[^`]+`|[^\s,.;:)·|(`]+(?: [^\s,.;:)·|(`]+)?)")


_TEXT_CACHE = {}
_HEADINGS_CACHE = {}


def _file_sig(p):
    st = p.stat()
    return (str(p), st.st_mtime_ns, st.st_size)


def read(p, errors="strict", _sig=None):
    key = (*(_sig or _file_sig(p)), errors)
    text = _TEXT_CACHE.get(key)
    if text is None:
        text = p.read_text(encoding="utf-8", errors=errors)
        _TEXT_CACHE[key] = text
    return text


def headings(p):
    sig = _file_sig(p)
    hs = _HEADINGS_CACHE.get(sig)
    if hs is None:
        hs = [l.lstrip("#").strip() for l in read(p).splitlines() if l.startswith("#")]
        _HEADINGS_CACHE[sig] = hs
    return hs


def project_root(start):
    """Gốc dự án Unity chứa `start`: thư mục gần nhất phía trên có `ProjectSettings/` và `Assets/`, dù Horcrux nằm ở
    `Assets/Horcrux` hay lồng trong repo khác. None khi đứng ngoài dự án."""
    for p in start.parents:
        if (p / "ProjectSettings").is_dir() and (p / "Assets").is_dir():
            return p
    return None


PROJECT = project_root(HORCRUX)
# Sổ đăng ký phần mở rộng của dự án, do `agent_hooks.py install --extension` ghi: {"extensions": ["<Agent/ từ gốc dự án>"]}.
REGISTRY = ".horcrux.json"
LEGACY_REGISTRY = ".claude/horcrux.json"


def registry_path(project=None):
    """Đường dẫn sổ đăng ký đang có của dự án: ưu tiên `.horcrux.json`, rơi về `.claude/horcrux.json` cũ."""
    project = project or PROJECT
    if not project:
        return None
    for rel in (REGISTRY, LEGACY_REGISTRY):
        p = project / rel
        if p.exists():
            return p
    return None


def extensions(project=None):
    """[(thư mục Agent/ của phần mở rộng, manifest `extension.json`; None khi thiếu hay hỏng)] theo sổ đăng ký."""
    project = project or PROJECT
    registry = registry_path(project)
    if not registry:
        return []
    out = []
    for rel in json.loads(read(registry)).get("extensions", []):
        root = project / rel
        try:
            out.append((root, json.loads(read(root / "extension.json"))))
        except (OSError, ValueError):
            out.append((root, None))
    return out


def extension_units(root):
    """Tên rule và skill của một phần mở rộng, đọc từ thư mục: manifest không khai lại."""
    return (sorted(p.parent.name for p in root.glob("Rules/*/RULE.md")),
            sorted(p.parent.name for p in root.glob("Skills/*/SKILL.md")))


def main_file(name):
    return AGENT / "Rules" / name / "RULE.md" if name in RULES else AGENT / "Skills" / name / "SKILL.md"


def ref_file(name):
    return main_file(name).with_name("reference.md")


def all_files():
    out = [AGENT / "horcrux.md"]
    for n in RULES + SKILLS:
        out.append(main_file(n))
        if ref_file(n).exists():
            out.append(ref_file(n))
    out += sorted((AGENT / "Memory").glob("*.md")) if (AGENT / "Memory").exists() else []
    return out


def pointer_errors(where, text):
    """Số con trỏ `tên` › Mục trong `text` trỏ tới rule, skill của Horcrux mà hụt file hay hụt mục; in từng dòng."""
    bad = 0
    for i, line in enumerate(text.splitlines(), 1):
        for m in POINTER.finditer(line):
            name, ref, sec = m.group(1), m.group(2), m.group(3).strip("`")
            if name not in RULES + SKILLS:
                continue
            target = ref_file(name) if ref else main_file(name)
            if not target.exists():
                print("KHÔNG CÓ FILE", where, i, m.group(0)); bad += 1; continue
            if not section_found(sec, headings(target)):
                print("KHÔNG CÓ MỤC", where, i, m.group(0)); bad += 1
    return bad


def section_found(sec, heads):
    """Mục `sec` khớp một tiêu đề khi trùng tên mục (phần trước " — ", bỏ backtick), là đầu tên mục trọn từ, hoặc từ đầu
    của `sec` trùng trọn tên mục (từ thứ hai là chữ của câu). Không khớp theo nửa từ hay theo riêng từ đầu."""
    if not sec:
        return False
    first = sec.split(" ")[0]
    for h in heads:
        name = h.replace("`", "").split(" — ")[0].strip()
        if name == sec or name.startswith(sec + " ") or name == first:
            return True
    return False


def check_pointers():
    bad = 0
    for f in all_files():
        bad += pointer_errors(f.relative_to(AGENT), read(f))
    for n in RULES + SKILLS:
        ref = ref_file(n)
        text = read(main_file(n))
        if not ref.exists():
            continue
        if "## Tra cứu" not in text:
            print("THIẾU BẢNG TRA CỨU", n); bad += 1; continue
        hs = [h.replace("`", "") for h in headings(ref)]
        for row in text.split("## Tra cứu")[1].splitlines():
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            if len(cells) == 2 and cells[1] != "Mục" and not set(cells[1]) <= set("-"):
                if cells[1].replace("`", "") not in hs:
                    print("TRA CỨU TRỎ HỤT", n, cells[1]); bad += 1
        for sec in unrouted_sections(text, read(ref)):
            print("MỤC KHÔNG CÓ HÀNG TRA CỨU", n, "›", sec); bad += 1
    return bad + check_routing()


def unrouted_sections(main_text, ref_text):
    """Mục `## ` của `reference.md` mà bảng Tra cứu không có hàng nào trỏ tới: agent đọc theo hàng nên mục đó không bao
    giờ được nạp."""
    rows = set()
    for row in main_text.split("## Tra cứu", 1)[1].splitlines() if "## Tra cứu" in main_text else []:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) == 2:
            rows.add(cells[1].replace("`", ""))
    return [l[3:].strip() for l in ref_text.splitlines() if l.startswith("## ") and l[3:].strip().replace("`", "") not in rows]


def routing_errors(entry_text, units, on_disk):
    """[(nhãn, tên)] — bảng chỉ dẫn ở file cửa vào gọi tên không phải rule, skill; rule, skill không hàng nào gọi (không
    việc nào dẫn tới nó); thư mục rule, skill có trên đĩa mà chưa khai nên không phép kiểm nào ở đây soát."""
    named = routing_names(entry_text)
    return ([("BẢNG CHỈ DẪN TRỎ HỤT", n) for n in sorted(named - set(units))]
            + [("BẢNG CHỈ DẪN KHÔNG GỌI", n) for n in sorted(set(units) - named)]
            + [("THƯ MỤC CHƯA KHAI", n) for n in sorted(set(on_disk) - set(units))])


def check_routing():
    on_disk = [p.parent.name for kind, file in (("Rules", "RULE.md"), ("Skills", "SKILL.md")) for p in AGENT.glob(f"{kind}/*/{file}")]
    errors = routing_errors(read(AGENT / "horcrux.md"), RULES + SKILLS, on_disk)
    for label, name in errors:
        print(label, "horcrux.md", name)
    return len(errors)


def check_definitions():
    bad = 0
    for f in all_files():
        rel = f.relative_to(AGENT)
        text = read(f)
        # Giá trị YAML không nháy có ": " hay " #" thì frontmatter hỏng: Claude Code bỏ description, skill không được gọi.
        desc = re.search(r"\A---\n(?:.*\n)*?description: (.*)\n", text)
        if desc and re.search(r": | #", desc.group(1)):
            print("DESCRIPTION HỎNG YAML (': ' hay ' #')", rel); bad += 1
        if rel.parts[0] in ("Rules", "Skills") and ("*Bẫy:*" in text or re.search(r"^## Bẫy", text, re.M)):
            print("CÒN BẪY NGOÀI MEMORY", rel); bad += 1
        # inbox.md cũng kiểm: khối chờ xếp miền vẫn phải đúng hình dạng, không thì lỗi chỉ lộ lúc dời về miền.
        if rel.parts[0] == "Memory":
            lines = text.splitlines()
            for i, line in enumerate(lines):
                if not line.startswith("### "):
                    continue
                label = lines[i + 1] if i + 1 < len(lines) else ""
                body = "\n".join(lines[i + 2:i + 8])
                if not LABEL.match(label):
                    print("SAI DÒNG NHÃN", rel, i + 2, label[:60]); bad += 1
                if not all(k in body for k in ("**Thấy:**", "**Vì:**", "**Làm:**")):
                    print("THIẾU THẤY/VÌ/LÀM", rel, i + 1, line[:60]); bad += 1
    cases = json.loads(read(AGENT / "Tools~" / "evals.json"))["cases"]
    for where in uncovered_units(cases):
        print("THIẾU CA EVAL", where); bad += 1
    for where in stale_watch(cases):
        print("CA EVAL CANH MỤC KHÔNG CÓ", where); bad += 1
    return bad


def watched_units(case):
    """Rule, skill (hay `horcrux`) mà ca canh, suy từ `watch`: mỗi phần tử là `<tên> › <đầu tiêu đề mục>`."""
    return list(dict.fromkeys(w.split(" › ")[0] for w in case.get("watch", [])))


def uncovered_units(cases):
    """Rule, skill không ca nào của `evals.json` canh. `agent_evals.py selftest` cũng đỏ vì điều này, nhưng cổng commit chỉ
    chạy lệnh kiểm ở đây: skill mới vào mà không có ca thì selftest ấy đỏ sẵn cho mọi phiên sau."""
    covered = {u for c in cases for u in watched_units(c)}
    return [f"{folder}/{name}/{file}" for folder, names, file in (("Rules", RULES, "RULE.md"), ("Skills", SKILLS, "SKILL.md"))
            for name in names if name not in covered]


def unit_file(unit):
    return AGENT / "horcrux.md" if unit == "horcrux" else main_file(unit)


def find_section(names, want):
    """Tên mục mà `want` chỉ tới: khớp trọn hoặc khớp đầu tiêu đề tới hết một từ. Không thấy hay nhiều hơn một thì None."""
    flat_want = want.replace("`", "")
    hits = [n for n in names for f in [n.replace("`", "")] if f == flat_want] or [
        n for n in names for f in [n.replace("`", "")] if f.startswith(flat_want) and not f[len(flat_want)].isalnum()]
    return hits[0] if len(hits) == 1 else None


def stale_watch(cases):
    """`watch` trỏ mục đã đổi tên thì phần sửa của mục đó không kéo ca nào chạy lại."""
    out = []
    for c in cases:
        for w in c.get("watch", []):
            unit, _, want = w.partition(" › ")
            known = unit == "horcrux" or unit in RULES + SKILLS
            if not known or not find_section([n for n, _ in section_bodies(read(unit_file(unit)))], want):
                out.append(f"{c.get('name')}: {w}")
    return out


# Phần cụm ba từ của câu Làm đã có ở luật, tra cứu hay tài liệu công cụ. Đo trên đợt dọn 2026-11 (73 khối): ngưỡng 0.3
# bắt 31/39 khối đã nâng, báo 2/34 khối giữ (cả hai có câu Làm nằm trong luật); so nguyên văn từng vế chỉ bắt 15/39.
PROMOTED_SHARE = 0.3
GRAM = 3


def flat(text):
    """Chữ thường, bỏ con trỏ `(… › …)`, dấu câu và định dạng — để so vế câu không lệch vì backtick, xuống dòng."""
    text = re.sub(r"\([^()]*›[^()]*\)", " ", text)
    text = re.sub(r"[^\w\s]", " ", text.replace("`", "").replace("*", "").lower())
    return re.sub(r"\s+", " ", text).strip()


def grams(text):
    words = text.split()
    return {" ".join(words[i:i + GRAM]) for i in range(len(words) - GRAM + 1)}


def promoted_corpus(name):
    """Cụm từ của luật, tra cứu và tài liệu công cụ mà luật hay skill `name` gọi tên — nơi bài học đã nâng sẽ nằm."""
    files = [main_file(name), ref_file(name)]
    main = read(main_file(name)) if main_file(name).exists() else ""
    files += [HORCRUX / p for p in re.findall(r"`(docs/[^`\s]+\.md)`", main)]
    return grams(" ".join(flat(read(f)) for f in files if f.exists()))


def promoted_share(lam, corpus):
    """Cụm từ, không vế nguyên văn: luật thường viết lại bài học bằng lời khác."""
    own = grams(flat(lam.replace("**Làm:**", "")))
    return len(own & corpus) / len(own) if own else 0.0


def lam_of(lines, start):
    """Câu Làm của khối memory mở ở dòng `start`: từ `**Làm:**` — đầu dòng hay giữa dòng — tới hết khối."""
    block = []
    for l in lines[start + 1:]:
        if l.startswith("### "):
            break
        block.append(l)
    text = "\n".join(block)
    return text[text.index("**Làm:**"):] if "**Làm:**" in text else ""


def check_promoted():
    """Cảnh báo, không tính lỗi: khối memory mà phần lớn câu Làm đã có nguyên văn ở luật, tra cứu hay tài liệu công cụ —
    thường là khối nâng rồi mà chưa xoá. Đối chiếu tay rồi `memory drop`."""
    for name in RULES + SKILLS:
        mem = AGENT / "Memory" / f"{name}.md"
        if not mem.exists():
            continue
        corpus = promoted_corpus(name)
        lines = read(mem).splitlines()
        for i, line in enumerate(lines):
            if not line.startswith("### "):
                continue
            share = promoted_share(lam_of(lines, i), corpus)
            if share >= PROMOTED_SHARE:
                print(f"CÓ THỂ ĐÃ NÂNG Memory\\{mem.name} {i + 1} ({share:.0%} câu Làm đã có ở luật, tra cứu): {line[4:64]}")


def text_size(f):
    """Byte của file với xuống dòng LF: checkout CRLF (Windows, `core.autocrlf`) không được làm file vượt trần."""
    return len(f.read_bytes().replace(b"\r\n", b"\n"))


def check_sizes():
    bad, always = 0, 0
    for f in all_files():
        rel, size = f.relative_to(AGENT), text_size(f)
        kind = "horcrux" if rel.name == "horcrux.md" else "rule" if rel.name == "RULE.md" else \
            "skill" if rel.name == "SKILL.md" else "memory" if rel.parts[0] == "Memory" else None
        first = rel.name == "horcrux.md" or (len(rel.parts) > 1 and rel.parts[1] in ALWAYS and rel.name == "RULE.md") \
            or (rel.parts[0] == "Memory" and rel.stem in ALWAYS)
        always += size if first else 0
        over = kind and size > CEIL[kind]
        bad += 1 if over else 0
        print(f"{size:7d} {'ĐẦU PHIÊN' if first else '         '} {'VƯỢT TRẦN' if over else ''} {rel}")
    print("đọc đầu phiên:", always)
    return bad + check_section_sizes()


HEAD_SECTION = "đầu"  # tên quy ước của phần trước mục `## ` đầu tiên


def section_bodies(text):
    """[(tên mục `## `, thân LF kể cả dòng tiêu đề)]; phần đầu file (không tính frontmatter) mang tên `HEAD_SECTION`."""
    text = re.sub(r"\A---\n.*?\n---\n", "", text.replace("\r\n", "\n"), flags=re.S)
    out, name, buf = [], HEAD_SECTION, []
    for line in text.split("\n"):
        if line.startswith("## "):
            out.append((name, "\n".join(buf)))
            name, buf = line[3:].strip(), [line]
        else:
            buf.append(line)
    out.append((name, "\n".join(buf)))
    return out


def sections(text):
    """[(tên mục `## `, byte LF)] của một file Markdown; phần trước mục đầu không tính."""
    return [(name, len(body.encode())) for name, body in section_bodies(text)[1:]]


def check_section_sizes():
    """`reference.md` không đọc cả file mà đọc một mục theo bảng Tra cứu: trần đặt trên mỗi mục `## `."""
    bad = 0
    for n in RULES + SKILLS:
        if ref_file(n).exists():
            for name, size in sections(read(ref_file(n))):
                if size > CEIL["section"]:
                    print(f"{size:7d}           VƯỢT TRẦN MỤC {ref_file(n).relative_to(AGENT)} › {name}"); bad += 1
    return bad


def git_show(ref, path):
    r = subprocess.run(["git", "-C", str(HORCRUX), "show", f"{ref}:{path}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def dev_block(text):
    if not text or DEV_START not in text or DEV_END not in text:
        return None
    return text[text.index(DEV_START):text.index(DEV_END) + len(DEV_END)]


def check_dev_block(ref):
    old = dev_block(git_show(ref, "Skills/horcrux_skill.md") or git_show(ref, "Agent/horcrux.md"))
    new = dev_block(read(AGENT / "horcrux.md"))
    if old is None or new is None:
        print("mục developer-only: THIẾU DẤU", "ở mốc" if old is None else "ở horcrux.md")
        return 1
    same = old == new
    print("mục developer-only:", "nguyên" if same else "ĐÃ BỊ ĐỔI")
    return 0 if same else 1


def norm(line):
    return re.sub(r"\s+", " ", line.strip().lstrip("-*> ").strip())


def preserve(ref):
    """In các dòng có ở mốc mà không còn ở đâu trong Agent/ — để soát tay, không tự kết luận là mất."""
    new = " ".join(norm(l) for f in all_files() for l in read(f).splitlines())
    names = subprocess.run(["git", "-C", str(HORCRUX), "ls-tree", "-r", "--name-only", ref, "Skills", "Agent"],
                           capture_output=True).stdout.decode("utf-8").splitlines()
    missing = 0
    for path in names:
        if not path.endswith(".md"):
            continue
        for i, line in enumerate(git_show(ref, path).splitlines(), 1):
            n = norm(line)
            if len(n) > 12 and n not in new:
                print(f"{path}:{i}: {n[:140]}"); missing += 1
    print("dòng không tìm thấy:", missing)


def stale_cases(cases, source):
    """Tên các ca đối chứng không chạy được nữa: `source(<file>)` không chứa `old` đúng một lần."""
    return [c["name"] for c in cases if source(c["file"]).count(c["old"]) != 1]


def check_cases(root=None):
    """Bộ ca `Tools~/<script>_cases.json` còn khớp code: cổng chặn (`GATE_CASES`) lệch thì lỗi cứng, tool báo cáo thì cảnh báo."""
    root = root or AGENT
    bad = 0
    for f in sorted((root / "Tools~").glob("*_cases.json")):
        gate = f.name in GATE_CASES
        label = "CA ĐỐI CHỨNG LỆCH" if gate else "CẢNH BÁO ĐỐI CHỨNG LỆCH"
        for name in stale_cases(json.loads(read(f)), lambda rel: read(root / rel) if (root / rel).is_file() else ""):
            print(label, f"Tools~/{f.name}", name)
            bad += 1 if gate else 0
    return bad


def write_meta():
    """Sinh .meta còn thiếu cho thư mục và file .md dưới Agent/ (khi Unity đang đóng)."""
    folder_tmpl = read(AGENT / "Rules" / "workflow.meta")
    file_tmpl = read(AGENT / "horcrux.md.meta")
    for p in sorted(AGENT.rglob("*")):
        if any(part.endswith("~") for part in p.relative_to(AGENT).parts):
            continue
        if not (p.is_dir() or p.suffix == ".md"):
            continue
        meta = p.with_name(p.name + ".meta")
        if not meta.exists():
            tmpl = folder_tmpl if p.is_dir() else file_tmpl
            meta.write_bytes(re.sub(r"guid: [0-9a-f]{32}", "guid: " + uuid.uuid4().hex, tmpl).encode("utf-8"))
            print("đã sinh", meta.relative_to(AGENT))


def routing_names(entry_text):
    """Tên trong hai cột luật của mục `Bảng chỉ dẫn` ở file cửa vào; con trỏ `tên` › Mục tính phần tên."""
    block = entry_text.split("## Bảng chỉ dẫn", 1)[1].split("\n## ", 1)[0] if "## Bảng chỉ dẫn" in entry_text else ""
    names = set()
    for line in block.splitlines():
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) == 3 and not set(cols[0]) <= set("-"):
            names |= set(re.findall(r"`([a-z0-9-]+)`", cols[1] + " " + cols[2]))
    return names


def check_extensions(junction_only=False):
    """Chỗ nối với phần mở rộng đã đăng ký. Khuôn, trần, con trỏ nội bộ của nó là việc của lệnh kiểm riêng nó khai.
    `junction_only`: chỉ chỗ nối, bỏ con trỏ trong file của nó và lệnh kiểm riêng của nó."""
    bad, owner = 0, {n: "Horcrux" for n in RULES + SKILLS}
    for root, manifest in extensions():
        entry = root / manifest.get("entry", "") if manifest else None
        label = manifest.get("name", root.name) if manifest else root.as_posix()
        if not entry or not entry.is_file():
            print("PHẦN MỞ RỘNG HỎNG", label, "— thiếu extension.json hoặc file cửa vào"); bad += 1
            continue
        own = [n for names in extension_units(root) for n in names]
        for n in own:
            if n in owner:
                print("TRÙNG TÊN", n, f"— {label} và {owner[n]}"); bad += 1
            owner.setdefault(n, label)
        for n in sorted(routing_names(read(entry)) - set(RULES + SKILLS) - set(own)):
            print("BẢNG CHỈ DẪN TRỎ HỤT", f"{label}/{entry.name}", n); bad += 1
        if junction_only:
            continue
        for dirpath, dirs, filenames in os.walk(root):
            dirs[:] = [d for d in dirs if not d.startswith(".") and not d.endswith("~")]
            dp = pathlib.Path(dirpath)
            for fn in sorted(filenames):
                if fn.endswith(".md"):
                    f = dp / fn
                    rel = f.relative_to(root)
                    bad += pointer_errors(f"{label}/{rel.as_posix()}", read(f))
        if manifest.get("check"):
            script, *args = manifest["check"].split()
            r = subprocess.run([sys.executable, "-X", "utf8", "-I", str(root / script), *args], capture_output=True)
            print(f"--- {label}: {manifest['check']}")
            print(r.stdout.decode("utf-8", "replace").rstrip())
            bad += 1 if r.returncode else 0
    return bad


def squash(s):
    return re.sub(r"[^0-9a-z]", "", s.lower())


def _walk_assets(assets, suffixes, skip_root=None):
    """Duyệt nhanh `Assets/` bằng `os.scandir` (0 syscall `stat` phụ trên Windows), bỏ qua `.git`, `*~`, `Library`."""
    out = []
    skip_norm = os.path.normcase(os.path.abspath(str(skip_root))) if skip_root else ""
    stack = [str(assets)]
    while stack:
        cur = stack.pop()
        if skip_norm:
            cur_norm = os.path.normcase(os.path.abspath(cur))
            if cur_norm == skip_norm or cur_norm.startswith(skip_norm + os.sep):
                continue
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    name = entry.name
                    if name.startswith("."):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if not name.endswith("~") and name not in ("Library", "__pycache__", "Temp", "Obj"):
                            stack.append(entry.path)
                    elif pathlib.PurePath(name).suffix in suffixes:
                        out.append(pathlib.Path(entry.path))
        except OSError:
            continue
    return sorted(out)


def project_vocab():
    """Tên riêng của dự án đang chứa Horcrux: thư mục dự án, `productName`, root namespace, và đoạn đầu tên asmdef ngoài
    Horcrux trùng một trong các tên đó (`<Tên>.Gameplay`). Tên package bên thứ ba không vào: Horcrux được nhắc chúng."""
    if not PROJECT:
        return []
    names = {PROJECT.name}
    for f, key in (("ProjectSettings.asset", "productName"), ("EditorSettings.asset", "m_ProjectGenerationRootNamespace")):
        path = PROJECT / "ProjectSettings" / f
        m = re.search(rf"^\s*{key}: *(\S.*)$", read(path, errors="replace"), re.M) \
            if path.exists() else None
        names |= {m.group(1).strip()} if m else set()
    keys = {squash(n) for n in names}
    for a in _walk_assets(PROJECT / "Assets", (".asmdef",), skip_root=HORCRUX):
        head = a.stem.split(".")[0]
        if squash(head) in keys:
            names.add(head)
    return sorted(n for n in names if len(squash(n)) >= 5)


def vocab_pattern(name):
    """`my-game`, `MyGame`, `My Game` khớp nhau: tách từ rồi cho phép nối bằng rỗng, gạch, cách."""
    words = re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", name)
    return re.compile(r"(?<![0-9A-Za-z])" + r"[\s_-]?".join(map(re.escape, words)) + r"(?![0-9A-Za-z])", re.I)


# Plan chờ gõ có dòng Bản tạm và khối Chuyển dự án trỏ về dự án (`reuse-gate` › Đặt ở đâu): chỉ cảnh báo.
LEAK_WARN = ("Plans",)
LEAK_EXT = (".md", ".cs", ".py", ".json", ".asmdef", ".sh")
ABS_PATH = re.compile(r"(?<![\w`])[A-Za-z]:[\\/](?:Users|game|Projects?)\b", re.I)


def check_leaks(only=None):
    """NT8: tên riêng của dự án chứa Horcrux, đường dẫn tuyệt đối của máy, trong text Horcrux; `only`: chỉ các file này."""
    vocab = project_vocab()
    pats = [vocab_pattern(v) for v in vocab] + [ABS_PATH]
    any_pat = re.compile("|".join(f"(?:{p.pattern})" for p in pats), re.I)
    bad, warn = 0, collections.Counter()
    for f, rel, sig in _horcrux_text_entries(HORCRUX, only):
        text = read(f, errors="replace", _sig=sig)
        if not any_pat.search(text):
            continue
        for i, line in enumerate(text.splitlines(), 1):
            hit = next((m.group(0) for p in pats for m in [p.search(line)] if m), None)
            if hit and rel.parts[0] in LEAK_WARN:
                warn[rel.as_posix()] += 1
            elif hit:
                print("TÊN DỰ ÁN TRONG HORCRUX", rel.as_posix(), i, hit); bad += 1
    print("tên dự án đã dò:", ", ".join(vocab) or "(không nằm trong dự án)")
    print_warnings(warn, "nhắc dự án")
    return bad


def print_warnings(warn, what):
    """Cảnh báo theo file gộp một dòng đếm; `--warnings` liệt kê từng file."""
    if not warn:
        return
    print(f"cảnh báo: {len(warn)} file {what}, {sum(warn.values())} dòng (liệt kê: --warnings)")
    for path, n in sorted(warn.items()) if "--warnings" in sys.argv else []:
        print(f"  {path} {what} {n} dòng")


DECL = re.compile(r"\b(?:class|struct|interface|enum|record)\s+([A-Z][A-Za-z0-9_]*)")
FENCE = re.compile(r"^[ \t>]*```[^\n]*\n(.*?)^[ \t>]*```", re.S | re.M)
USES_HORCRUX = re.compile(r"\busing\s+(?:static\s+)?Horcrux\b|\bHorcrux\.[A-Z]")


def load_asmdef(path):
    try:
        data = json.loads(read(path).lstrip("\ufeff"))
    except (OSError, ValueError):
        return None
    meta = path.with_name(path.name + ".meta")
    m = re.search(r"^guid: *([0-9a-f]+)", read(meta), re.M) if meta.exists() else None
    return {"path": path, "name": data.get("name", path.stem), "root": data.get("rootNamespace") or "",
            "refs": set(data.get("references") or []), "guid": m.group(1) if m else None}


def project_code(project, horcrux):
    """Code riêng của dự án — thứ NT8 cấm Horcrux gọi tên, NT4 cấm Horcrux phụ thuộc: asmdef ngoài Horcrux có tham chiếu
    một assembly Horcrux, và file `.cs` không thuộc asmdef nào mà dùng namespace Horcrux. Code bên thứ ba không phụ thuộc
    Horcrux nên không vào, dù nằm ở thư mục nào. Trả (asmdef của Horcrux, asmdef của dự án, file `.cs` của dự án)."""
    assets = project / "Assets"
    all_asset_files = _walk_assets(assets, (".asmdef", ".cs"))
    asms = [a for a in (load_asmdef(p) for p in all_asset_files if p.suffix == ".asmdef") if a]
    own = [a for a in asms if horcrux in a["path"].parents]
    keys = {a["name"] for a in own} | {f"GUID:{a['guid']}" for a in own if a["guid"]}
    proj = [a for a in asms if horcrux not in a["path"].parents and a["refs"] & keys]
    dirs = {a["path"].parent: a for a in asms}
    files = []
    for f in all_asset_files:
        if f.suffix != ".cs" or horcrux in f.parents:
            continue
        owner = next((dirs[d] for d in f.parents if d in dirs), None)
        if (owner in proj) if owner else bool(USES_HORCRUX.search(read(f, errors="replace"))):
            files.append(f)
    return own, proj, files


def _horcrux_text_entries(horcrux, only=None):
    """[(Path, rel, (path_str, mtime_ns, size))] dùng `os.scandir` để lấy `stat` miễn phí trên Windows."""
    roots = [horcrux] if only is None else only
    found = {}
    for root in roots:
        if root.is_dir():
            stack = [str(root)]
            while stack:
                cur = stack.pop()
                try:
                    with os.scandir(cur) as it:
                        for entry in it:
                            name = entry.name
                            if name.startswith("."):
                                continue
                            if entry.is_dir(follow_symlinks=False):
                                if name not in ("Library", "__pycache__"):
                                    stack.append(entry.path)
                            elif pathlib.PurePath(name).suffix in LEAK_EXT:
                                p = pathlib.Path(entry.path)
                                st = entry.stat(follow_symlinks=False)
                                found[p] = (str(p), st.st_mtime_ns, st.st_size)
                except OSError:
                    continue
        elif root.suffix in LEAK_EXT and root.is_file():
            rel = root.relative_to(horcrux)
            if not any(p.startswith(".") or p in ("Library", "__pycache__") for p in rel.parts):
                found[root] = _file_sig(root)
    return [(f, f.relative_to(horcrux), found[f]) for f in sorted(found)]


def horcrux_text_files(horcrux, only=None):
    """(file, đường dẫn từ gốc Horcrux) của mọi file text; `only`: chỉ file, thư mục liệt kê ở đó."""
    for f, rel, _sig in _horcrux_text_entries(horcrux, only):
        yield f, rel


def own_type_names(horcrux):
    """Tên thuộc Horcrux dù dự án cũng có: type khai trong `.cs`; type khai trong khối code của tài liệu, Plan (tên mẫu của
    lớp nối, type chờ gõ mà dự án đang giữ bản tạm); và `Foo` khi Horcrux khai `IFoo`. Nhắc suông trong câu chữ không tính."""
    names = set()
    for f, _, sig in _horcrux_text_entries(horcrux):
        if f.suffix not in (".cs", ".md"):
            continue
        text = read(f, errors="replace", _sig=sig)
        if f.suffix == ".md":
            text = "\n".join(FENCE.findall(text))
        names |= set(DECL.findall(text))
    return names | {n[1:] for n in names if re.match(r"I[A-Z][a-z]", n)}


def type_leaks(project, horcrux, code=None, only=None):
    """[(file, dòng, tên)] — type khai trong code dự án (≥ hai từ ghép, không thuộc `own_type_names`) hay root namespace của
    asmdef dự án mà text Horcrux gọi tên. `code`: kết quả `project_code` đã có, khỏi quét lại; `only`: chỉ dò các file này."""
    own, proj, files = code or project_code(project, horcrux)
    names = {n for f in files for n in DECL.findall(read(f, errors="replace"))
             if len(re.findall(r"[A-Z][a-z0-9]+", n)) >= 2}
    names -= own_type_names(horcrux)
    names |= {a["root"] for a in proj if len(a["root"]) >= 5}
    if not names:
        return []
    pat = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r")(?![A-Za-z0-9_])")
    out = []
    for f, rel, sig in _horcrux_text_entries(horcrux, only):
        text = read(f, errors="replace", _sig=sig)
        if not pat.search(text):  # phần lớn file không nhắc tên nào: một lượt dò cả file rẻ hơn dò từng dòng
            continue
        for i, line in enumerate(text.splitlines(), 1):
            out += [(rel, i, n) for n in sorted({m.group(1) for m in pat.finditer(line)})]
    return out


def dependency_errors(project, horcrux, code=None):
    """[(asmdef Horcrux, tham chiếu)] — NT4: phụ thuộc một chiều dự án → Horcrux; asmdef Horcrux không tham chiếu asmdef dự án."""
    own, proj, _ = code or project_code(project, horcrux)
    keys = {a["name"]: a["name"] for a in proj} | {f"GUID:{a['guid']}": a["name"] for a in proj if a["guid"]}
    return [(a["path"].relative_to(horcrux), keys[r]) for a in own for r in sorted(a["refs"]) if r in keys]


def check_project_coupling(only=None):
    if not PROJECT:
        return 0
    bad, warn = 0, collections.Counter()
    code = project_code(PROJECT, HORCRUX)
    for rel, i, name in type_leaks(PROJECT, HORCRUX, code, only):
        if rel.parts[0] in LEAK_WARN:
            warn[rel.as_posix()] += 1
        else:
            print("TYPE DỰ ÁN TRONG HORCRUX", rel.as_posix(), i, name); bad += 1
    for rel, ref in dependency_errors(PROJECT, HORCRUX, code):
        print("HORCRUX PHỤ THUỘC DỰ ÁN", rel.as_posix(), ref); bad += 1
    print_warnings(warn, "nhắc type dự án")
    return bad


# ---------- dọn memory ----------


class MemoryFile:
    """File memory tách thành phần đầu và các khối `### `; ghi lại giữ kiểu xuống dòng gốc."""

    def __init__(self, arg):
        named = AGENT / "Memory" / (arg if arg.endswith(".md") else arg + ".md")
        self.path = named if "/" not in arg and "\\" not in arg else pathlib.Path(arg).resolve()
        raw = self.path.read_bytes()
        self.eol = "\r\n" if b"\r\n" in raw else "\n"
        self.head, *self.blocks = re.split(r"(?m)^(?=### )", raw.decode("utf-8").replace("\r\n", "\n"))

    @staticmethod
    def title(block):
        return block.split("\n", 1)[0][4:].strip()

    def pick(self, prefixes):
        """Khối khớp mỗi đầu tiêu đề; lỗi khi một đầu khớp không hoặc nhiều khối."""
        chosen, errors = [], []
        for prefix in prefixes:
            hits = [b for b in self.blocks if self.title(b).startswith(prefix)]
            if len(hits) != 1:
                errors.append(f"{self.path.name}: \"{prefix}\" khớp {len(hits)} khối, cần đúng 1")
            elif hits[0] not in chosen:
                chosen.append(hits[0])
        return chosen, errors

    def text(self, blocks):
        body = self.head + "".join(b.rstrip("\n") + "\n\n" for b in blocks)
        return (body.rstrip("\n") + "\n").replace("\n", self.eol).encode("utf-8")


def mentions(title, skip):
    """(file, dòng, nội dung) nhắc tiêu đề, ngoài file `skip`: Agent/, tài liệu Horcrux, tài liệu và memory dự án.
    So theo vế trước dấu phẩy đầu tiên: con trỏ hay trích phần đầu tiêu đề. Dòng `### ` là khối, không phải con trỏ."""
    key = title.split(",")[0].strip()
    key = key if len(key) >= 12 else title
    roots = [HORCRUX] + ([PROJECT / "docs", PROJECT / "Assets", PROJECT / "AGENTS.md", PROJECT / "CLAUDE.md"]
                         if PROJECT else [])
    seen, out = set(), []
    for root in roots:
        files = [root] if root.is_file() else root.rglob("*.md") if root.exists() else []
        for f in files:
            if f in seen or f.resolve() == skip.resolve():
                continue
            seen.add(f)
            for i, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if key in line and not line.startswith("### "):
                    out.append((f, i, line.strip()))
    return out


def memory(args):
    dry = "--dry-run" in args
    args = [a for a in args if a != "--dry-run"]
    if len(args) < 3 or args[0] not in ("drop", "move") or (args[0] == "move" and len(args) < 4):
        print(__doc__)
        return 2
    action, source = args[0], MemoryFile(args[1])
    target = MemoryFile(args[2]) if action == "move" else None
    if target and target.path.resolve() == source.path.resolve():
        print("memory move: file nguồn và đích trùng nhau")
        return 2
    chosen, errors = source.pick(args[3:] if target else args[2:])
    for block in chosen:
        title = MemoryFile.title(block)
        for f, i, line in mentions(title, source.path):
            if target and source.path.name not in line:
                continue
            where = f"{f.relative_to(PROJECT or HORCRUX).as_posix()}:{i}"
            errors.append(f"còn con trỏ tới \"{title}\" ở {where} — sửa con trỏ trước" if target else
                          f"\"{title}\" còn được nhắc ở {where} — sửa hay bỏ con trỏ trước khi xoá")
        if target and any(MemoryFile.title(b) == title for b in target.blocks):
            errors.append(f"{target.path.name} đã có khối \"{title}\"")
    kept = [b for b in source.blocks if b not in chosen]
    new_source = source.text(kept)
    new_target = target.text(target.blocks + chosen) if target else None
    if target and len(new_target) > CEIL["memory"]:
        errors.append(f"{target.path.name} sẽ {len(new_target)} byte, vượt trần {CEIL['memory']} — dọn file đích trước")
    if errors:
        print("\n".join(errors))
        print("memory: không ghi gì")
        return 1
    for block in chosen:
        verb = f"dời {source.path.name} → {target.path.name}" if target else f"xoá {source.path.name}"
        print(f"{verb}: {MemoryFile.title(block)}")
    print(f"{source.path.name}: {len(source.path.read_bytes())} → {len(new_source)} byte" +
          (f" · {target.path.name}: {len(target.path.read_bytes())} → {len(new_target)} byte" if target else ""))
    if dry:
        print("memory: --dry-run, không ghi gì")
        return 0
    source.path.write_bytes(new_source)
    if target:
        target.path.write_bytes(new_target)
    return 0


def selftest_coupling():
    """Mười ba ca trên một dự án giả trong thư mục tạm: code dự án (asmdef tham chiếu Horcrux, `.cs` rời dùng Horcrux) bị gọi
    tên thì đỏ, kể cả khi câu chữ viết `class X`; code bên thứ ba, type Horcrux tự khai (`.cs`, khối code của tài liệu và
    Plan, `IFoo` cho `Foo`) thì không; asmdef Horcrux tham chiếu asmdef dự án bằng tên hay GUID
    thì đỏ. Tên type ghép từ mảnh để chính file này không chứa nguyên văn."""
    import tempfile
    door, vendor, shared, loose = "Zq" + "ProjDoor", "Zq" + "VendorKnob", "Zq" + "SharedName", "Zq" + "LooseCrate"
    sample, planned, iface, prose = "Zq" + "SampleSfx", "Zq" + "PlannedTable", "Zq" + "OwnedDoor", "Zq" + "ProseOnly"
    files = {
        "Assets/Horcrux/Runtime/hx.asmdef": '{"name": "hx.runtime"}',
        "Assets/Horcrux/Runtime/hx.asmdef.meta": "guid: 11aa\n",
        "Assets/Horcrux/Runtime/Own.cs": f"namespace Horcrux {{ class {shared} {{}} }}",
        "Assets/Game/game.asmdef": '{"name": "game.main", "rootNamespace": "ZqGame", "references": ["GUID:11aa"]}',
        "Assets/Game/game.asmdef.meta": "guid: 22bb\n",
        "Assets/Game/Door.cs": f"class {door} {{}} class {shared} {{}}",
        "Assets/Loose/Crate.cs": f"using Horcrux;\nclass {loose} {{}}",
        "Assets/Vendor/v.asmdef": '{"name": "vendor.lib"}',
        "Assets/Vendor/Knob.cs": f"class {vendor} {{}}",
        "Assets/Horcrux/docs/A.md": f"gọi {door}, {vendor}, {shared}, {loose}, ZqGame.Sub\n",
        "Assets/Game/Own.cs": f"class {sample} {{}} class {planned} {{}} class {iface} {{}} class {prose} {{}}",
        "Assets/Horcrux/Runtime/Iface.cs": f"namespace Horcrux {{ interface I{iface} {{}} }}",
        "Assets/Horcrux/docs/B.md": f"dùng {sample}, {planned}, {iface}; dự án có class {prose}.\n\n```csharp\nenum {sample} {{ A }}\n```\n",
        "Assets/Horcrux/Plans/P.md": f"```csharp\npublic sealed class {planned} {{}}\n```\n",
    }
    fail = []
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        hx = root / "Assets" / "Horcrux"
        got = {n for _, _, n in type_leaks(root, hx)}
        fail += [("type dự án lọt mà không đỏ", n) for n in (door, loose, "ZqGame", prose) if n not in got]
        fail += [("đỏ oan type không của dự án", n) for n in (vendor, shared, sample, planned, iface) if n in got]
        only = {rel.as_posix() for rel, _, _ in type_leaks(root, hx, only=[hx / "docs" / "B.md"])}
        fail += [("`leaks` không khoanh đúng file được nêu", only)] if only != {"docs/B.md"} else []
        fail += [("phụ thuộc đỏ oan", dependency_errors(root, hx))] if dependency_errors(root, hx) else []
        for ref in ("game.main", "GUID:22bb"):
            (hx / "Runtime" / "hx.asmdef").write_text(json.dumps({"name": "hx.runtime", "references": [ref]}), encoding="utf-8")
            fail += [("Horcrux phụ thuộc dự án mà không đỏ", ref)] if not dependency_errors(root, hx) else []
    return fail


def selftest_registry():
    """Sổ đăng ký `.horcrux.json`, fallback `.claude/horcrux.json`, và `mentions()` quét cả `AGENTS.md` lẫn `CLAUDE.md`."""
    import tempfile
    fail = []
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        ext = root / "Assets" / "Ext" / "Agent"
        ext.mkdir(parents=True)
        (ext / "extension.json").write_text(json.dumps({"name": "ext", "entry": "entry.md"}), encoding="utf-8")
        legacy = root / ".claude" / "horcrux.json"
        legacy.parent.mkdir(parents=True)
        legacy.write_text(json.dumps({"extensions": ["Assets/Ext/Agent"]}), encoding="utf-8")
        if registry_path(root) != legacy or len(extensions(root)) != 1:
            fail.append(("fallback .claude/horcrux.json", str(registry_path(root))))
        modern = root / ".horcrux.json"
        modern.write_text(json.dumps({"extensions": ["Assets/Ext/Agent"]}), encoding="utf-8")
        if registry_path(root) != modern or REGISTRY != ".horcrux.json":
            fail.append(("ưu tiên .horcrux.json", str(registry_path(root))))
        (root / "AGENTS.md").write_text("Xem khối ZqUniqueTitleHere ở memory.\n", encoding="utf-8")
        (root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
        old_proj = globals()["PROJECT"]
        globals()["PROJECT"] = root
        try:
            hits = [f.name for f, _, _ in mentions("ZqUniqueTitleHere", root / "skip.md")]
        finally:
            globals()["PROJECT"] = old_proj
        if "AGENTS.md" not in hits:
            fail.append(("mentions không quét AGENTS.md", str(hits)))
    return fail


def selftest_memory_and_leaks():
    """Đối chứng memory drop/move (chặn khi còn nhắc ở file khác hay vượt trần, giữ CRLF/LF khi sạch) và dò tên dự án, đường dẫn máy."""
    import contextlib
    import io
    import tempfile
    fail = []
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        src = root / "src.md"
        dst = root / "dst.md"
        other = root / "other.md"
        blk1 = "### Dấu hiệu thử một ở đây\r\n`2026-12` · vấp 1 · đã đo\r\n**Thấy:** a. **Vì:** b. **Làm:** c.\r\n"
        blk2 = "### Dấu hiệu thử hai ở đây\r\n`2026-12` · vấp 1 · đã đo\r\n**Thấy:** d. **Vì:** e. **Làm:** f.\r\n"
        src.write_bytes(("# src\r\n\r\n" + blk1 + "\r\n" + blk2).encode("utf-8"))
        dst.write_bytes(b"# dst\n")
        other.write_text("Xem Dấu hiệu thử một ở đây trong tài liệu.\n", encoding="utf-8")
        old_proj, old_hx = globals()["PROJECT"], globals()["HORCRUX"]
        globals()["PROJECT"], globals()["HORCRUX"] = root, root
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                rc_ref = memory(["drop", str(src), "Dấu hiệu thử một"])
            if rc_ref == 0 or "Dấu hiệu thử một" not in src.read_text(encoding="utf-8"):
                fail.append(("memory drop không chặn khi còn được nhắc", rc_ref))
            with contextlib.redirect_stdout(io.StringIO()):
                rc_ok = memory(["drop", str(src), "Dấu hiệu thử hai"])
            if rc_ok != 0 or "Dấu hiệu thử hai" in src.read_text(encoding="utf-8") or b"\r\n" not in src.read_bytes():
                fail.append(("memory drop sạch hỏng hoặc mất CRLF", rc_ok))
            dst.write_bytes(("# dst\n\n### Đầy\n`2026-12` · vấp 1 · đã đo\n**Thấy:** " + "x" * (CEIL["memory"] - 116) + " **Vì:** b. **Làm:** c.\n").encode("utf-8"))
            other.unlink()
            with contextlib.redirect_stdout(io.StringIO()):
                rc_ceil = memory(["move", str(src), str(dst), "Dấu hiệu thử một"])
            if rc_ceil == 0:
                fail.append(("memory move không chặn khi vượt trần đích", rc_ceil))
        finally:
            globals()["PROJECT"], globals()["HORCRUX"] = old_proj, old_hx
    pat = vocab_pattern("my-puzzle")
    if not all(pat.search(s) for s in ("my-puzzle", "MyPuzzle", "My Puzzle")) or pat.search("SubmyPuzzle"):
        fail.append(("vocab_pattern khớp sai biến thể tên dự án", "my-puzzle"))
    if not ABS_PATH.search("Ở C:\\Users\\dev\\proj\\a.cs") or ABS_PATH.search("Assets/Users/a.cs"):
        fail.append(("ABS_PATH khớp sai đường dẫn máy", "ABS_PATH"))
    return fail


def selftest_structure():
    """(số ca, [ca sai]) — mồ côi của bảng Tra cứu và bảng chỉ dẫn, câu Làm giữa dòng, và nhãn lỗi: mọi nhãn viết hoa
    trong file này phải được `is_error_line` nhận hoặc khai là cảnh báo, để dòng lỗi mới không lọt hook commit."""
    fail, n = [], 0

    def case(ok, kind, detail=""):
        nonlocal n
        n += 1
        if not ok:
            fail.append((kind, detail))

    main = "# x\n## Tra cứu — `x/reference.md`\n| Chạm | Mục |\n|---|---|\n| a | A |\n| b | `B` c |\n"
    ref = "# ref\n## A\n…\n## `B` c\n…\n"
    case(unrouted_sections(main, ref) == [], "mục có hàng Tra cứu mà đỏ oan", unrouted_sections(main, ref))
    got = unrouted_sections(main, ref + "## Mồ côi\n…\n")
    case(got == ["Mồ côi"], "mục không hàng Tra cứu nào trỏ tới mà không đỏ", got)
    entry = "## Bảng chỉ dẫn\n| Loại việc | Bắt buộc | Thêm khi chạm |\n|---|---|---|\n| `git pull` | `alpha` | {} |\n## Sau\n`omega`\n"
    got = routing_errors(entry.format("`beta` › tra cứu › Mục"), ["alpha", "beta"], ["alpha", "beta"])
    case(got == [], "bảng chỉ dẫn đủ mà đỏ oan", got)
    got = routing_errors(entry.format("`ghost`"), ["alpha", "beta"], ["alpha", "beta", "stray"])
    want = [("BẢNG CHỈ DẪN TRỎ HỤT", "ghost"), ("BẢNG CHỈ DẪN KHÔNG GỌI", "beta"), ("THƯ MỤC CHƯA KHAI", "stray")]
    case(got == want, "bảng chỉ dẫn gọi tên lạ, bỏ sót rule, thư mục chưa khai mà không đỏ đủ", got)
    block = ["### Một", "`2026-12` · vấp 1 · đã đo", "**Thấy:** a. **Vì:** b. **Làm:** giữa dòng.", "nối.", "### Hai", "**Làm:** khác."]
    case(lam_of(block, 0) == "**Làm:** giữa dòng.\nnối.", "câu Làm giữa dòng không lấy được hoặc lấn sang khối sau", lam_of(block, 0))
    case(lam_of(["### Một", "**Thấy:** a."], 0) == "", "khối không có câu Làm mà vẫn trả chữ")
    for line, want in (("TYPE DỰ ÁN TRONG HORCRUX docs/A.md 3 Foo", True),
                       ("DESCRIPTION HỎNG YAML (': ' hay ' #') Skills/x/SKILL.md", True),
                       ("   9300           VƯỢT TRẦN Memory/x.md", True),
                       ("mục developer-only: ĐÃ BỊ ĐỔI", True),
                       ("cảnh báo: 3 file nhắc dự án, 9 dòng", False),
                       ("NHÃN " + "LẠ docs/A.md", False)):
        case(is_error_line(line) == want, "phân loại dòng sai", line)
    got = stale_cases([{"name": n, "file": "f", "old": n} for n in ("một", "hai", "mất")], lambda _: "một hai hai")
    case(got == ["hai", "mất"], "ca đối chứng lệch không bị bắt", got)
    import contextlib
    import io
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        troot = pathlib.Path(tmp)
        (troot / "Tools~").mkdir()
        (troot / "Tools~" / "s.py").write_text("x = 1\n", encoding="utf-8")
        stale = json.dumps([{"name": "lệch", "file": "Tools~/s.py", "old": "khong_co", "new": "y"}])
        (troot / "Tools~" / "context_audit_cases.json").write_text(stale, encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bad_report = check_cases(troot)
        warn_out = buf.getvalue().strip()
        case(bad_report == 0 and warn_out.startswith("CẢNH BÁO ĐỐI CHỨNG LỆCH Tools~/context_audit_cases.json")
             and not is_error_line(warn_out), "ca tool báo cáo lệch không được tính lỗi cứng", (bad_report, warn_out))
        (troot / "Tools~" / "agent_hooks_cases.json").write_text(stale, encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bad_gate = check_cases(troot)
        gate_out = buf.getvalue().splitlines()
        case(bad_gate == 1 and any(l.startswith("CA ĐỐI CHỨNG LỆCH Tools~/agent_hooks_cases.json") and is_error_line(l)
                                   for l in gate_out), "ca cổng chặn lệch phải đỏ lỗi cứng", (bad_gate, gate_out))
    source = pathlib.Path(__file__).read_text(encoding="utf-8")
    for literal in sorted(set(re.findall(r'"([^"\n]+)"', source))):
        words = literal.split()
        label = " ".join(words[:next((i for i, w in enumerate(words) if not w.isupper()), len(words))])
        if len(label.split()) >= 2:
            case(is_error_line(label) or label.startswith(WARN_LABELS), "nhãn viết hoa chưa khai là lỗi hay cảnh báo", label)
    return n, fail


def selftest():
    """Phép chấm con trỏ và nhãn memory đỏ được trên ca sai, không đỏ oan trên ca đúng. Ca dựng trên tiêu đề giả, không
    phụ thuộc nội dung luật hiện tại."""
    heads = ["workflow — một việc", "Nghiệm thu", "Hỏi rõ", "Trần và đo", "Bất biến — fail sớm", "`.md` — tài liệu",
             "Kỷ luật viết — mọi đầu ra", "Plan — để developer tự triển khai"]
    ok = ["Nghiệm thu", "Hỏi rõ", "Trần và", "Trần", "Bất biến", ".md", "Kỷ luật", "Plan vào"]
    bad = ["", "Nghiệm sai", "Hỏi lung", "Bất kỳ", "Trầ", ".khongco", "Kỷ viết", "Khôngcó", "fail sớm"]
    labels_ok = ["`2026-12` · vấp 1 · đã đo", "`2026-11` · vấp 3 · suy luận · đúng với Windows"]
    labels_bad = ["`2026-12` · vấp 1", "`2026-12` · vấp n · đã đo", "2026-12 · vấp 1 · đã đo", "`2026-12` · vấp 1 · đoán"]
    sec = lambda t: POINTER.search(t).group(3).strip("`")
    fail = [("đỏ oan", s) for s in ok if not section_found(s, heads)]
    fail += [("xanh oan", s) for s in bad if section_found(s, heads)]
    fail += [("bắt sai mục", t) for t, want in [("(`docs` › `.md`)", ".md"), ("`workflow` › Hỏi rõ, rồi", "Hỏi rõ"),
                                                 ("`lessons` › Trần và đo", "Trần và")] if sec(t) != want]
    secs = sections("đầu\n## A\nx\n## B\r\nyy\r\n")
    fail += [("đo mục sai", secs)] if secs != [("A", len("## A\nx")), ("B", len("## B\nyy\n"))] else []
    fail += [("nhãn đỏ oan", l) for l in labels_ok if not LABEL.match(l)]
    fail += [("nhãn xanh oan", l) for l in labels_bad if LABEL.match(l)]
    coupling = selftest_coupling()
    fail += coupling
    fail += selftest_registry()
    fail += selftest_memory_and_leaks()
    every = [{"watch": [f"{n} › x" for n in RULES]}, {"watch": [f"{n} › x" for n in SKILLS[1:]]}]
    fail += [("ca eval thiếu không báo đúng skill", got) for got in [uncovered_units(every)] if got != [f"Skills/{SKILLS[0]}/SKILL.md"]]
    fail += [("ca eval đủ mà vẫn báo", got) for got in [uncovered_units(every + [{"watch": [f"{SKILLS[0]} › x"]}])] if got]
    names = [n for n, _ in section_bodies("---\nname: x\n---\n# H\nmở\n## Bất biến — bảo vệ\n…\n## `.md` — tài liệu\n…\n## Plan\n…\n## Plan mẫu\n…\n## Hàng chờ gửi\n…\n## Hàng chờ nhận\n")]
    for want, expect in (("đầu", "đầu"), ("Bất biến", "Bất biến — bảo vệ"), (".md", "`.md` — tài liệu"), ("Plan", "Plan"),
                         ("Bất", "Bất biến — bảo vệ"), ("Bấ", None), ("Không có", None), ("Hàng chờ", None)):
        fail += [(f"find_section({want!r}) sai", got) for got in [find_section(names, want)] if got != expect]
    fail += [("frontmatter lọt vào phần đầu", got) for got in [section_bodies("---\nname: x\n---\n# H\n## A\n")[0][1]] if got != "# H"]
    ghost = [{"name": "c", "watch": ["workflow › Bàn giao", "workflow › Mục đã đổi tên", "khong-co › đầu"]}]
    fail += [("watch trỏ mục không có mà lọt", got) for got in [stale_watch(ghost)]
             if got != ["c: workflow › Mục đã đổi tên", "c: khong-co › đầu"]]
    structure_cases, structure_fail = selftest_structure()
    fail += structure_fail
    for kind, s in fail:
        print(kind, repr(s))
    n = len(ok) + len(bad) + 4 + len(labels_ok) + len(labels_bad) + 13 + 3 + 5 + 2 + 10 + structure_cases
    print(f"selftest: {n} ca · sai {len(fail)}")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows mặc định cp1252, không in được tiếng Việt
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "selftest":
        sys.exit(selftest())
    if cmd == "memory":
        sys.exit(memory(sys.argv[2:]))
    if cmd == "leaks":
        only = [p for p in (pathlib.Path(a).resolve() for a in sys.argv[2:]) if p.exists() and (p == HORCRUX or HORCRUX in p.parents)]
        bad = check_leaks(only) + check_project_coupling(only)
        print("lỗi:", bad)
        sys.exit(1 if bad else 0)
    if cmd == "preserve":
        preserve(sys.argv[2])
    elif cmd == "meta":
        write_meta()
    else:
        bad = check_pointers() + check_definitions() + check_sizes() + check_leaks() + check_project_coupling() + check_cases() + check_extensions("--own" in sys.argv)
        check_promoted()
        if "--base" in sys.argv:
            bad += check_dev_block(sys.argv[sys.argv.index("--base") + 1])
        print("lỗi:", bad)
        sys.exit(1 if bad else 0)
