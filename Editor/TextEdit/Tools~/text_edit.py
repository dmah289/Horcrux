"""Thay chuỗi chính xác trên nhiều file trong một lệnh: soát hết rồi mới ghi, giữ kiểu xuống dòng và BOM của từng file.

  python text_edit.py apply <spec> [--root <dir>] [--dry-run]
      spec: {"<đường dẫn>": [["<cũ>", "<mới>"], ...], ...}, đường dẫn tính từ --root (mặc định thư mục hiện tại).
      Các cặp của một file áp theo thứ tự; mỗi <cũ> phải xuất hiện đúng một lần trong file lúc áp cặp đó.
      <cũ> rỗng: nối <mới> vào cuối file (thêm xuống dòng trước nếu file chưa kết bằng xuống dòng).
      Đoạn nhiều dòng, nhiều `"` và `\\` thì viết chữ nguyên văn, không escape; dạng nhận theo dòng đầu của spec.
      Khối chữ thô (`=== `): chữ giữa các dòng mốc lấy nguyên.
          === <đường dẫn>
          <<<<
          <cũ>
          ====
          <mới>
          >>>>
      Thay cả một đoạn dài mà không chép nó: phần <cũ> ghi dòng đầu, một dòng `....`, dòng cuối (JSON: ["<đầu>", "<cuối>"]);
      cả đoạn, kể cả hai mốc, thành <mới>. Mốc đầu phải xuất hiện đúng một lần, mốc cuối là chỗ gần nhất sau nó.
      Viết spec bằng "\\n"; file CRLF thì tool đổi sang CRLF. Một cặp sai ở bất kỳ file nào thì không file nào được ghi.
      Bản vá chữ (`@@@ `): mỗi khối bắt đầu bằng một dòng `@@@ `:
        @@@ <file>                                  chữ cũ, dòng `===`, chữ mới. Chữ cũ trống: nối vào cuối file; chữ
                                                    mới trống: xoá trọn các dòng cũ.
        @@@ <file> :: <đầu dòng mở> :: <đầu dòng kế | END>
                                                    thay cả đoạn từ dòng mở (kể cả) tới dòng kế (không kể) bằng thân
                                                    khối, giữ dòng trống ngăn cách; thân trống: xoá đoạn. Dòng mở phải
                                                    khớp đúng một dòng, so cả thụt lề.
      Dòng trống ở đầu, cuối mỗi phần bị bỏ. Các khối áp nối nhau như các cặp.
  python text_edit.py selftest
"""
import argparse
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

BOM = b"\xef\xbb\xbf"
FILE, OLD, NEW, END = "=== ", "<<<<", "====", ">>>>"  # dòng mốc của spec chữ thô, đứng riêng một dòng
GAP = "...."  # trong phần cũ: mọi dòng giữa mốc đầu và mốc cuối


def newline_of(text):
    crlf = text.count("\r\n")
    lone = text.count("\n") - crlf
    if crlf and lone:
        return None  # lẫn hai kiểu: không đổi spec
    return "\r\n" if crlf else "\n"


def find_range(text, head, tail):
    """(đầu, cuối) của đoạn từ mốc đầu tới hết mốc cuối gần nhất sau nó; lỗi thì (None, câu lỗi)."""
    n = text.count(head)
    if n != 1:
        return None, f"mốc đầu xuất hiện {n} lần (cần 1): {head[:70]!r}"
    start = text.index(head)
    stop = text.find(tail, start + len(head))
    if stop < 0:
        return None, f"không thấy mốc cuối sau mốc đầu: {tail[:70]!r}"
    return (start, stop + len(tail)), None


def parse_patch(text):
    """Bản vá chữ → {file: [[cũ, mới] | {"from", "to", "new"}]}; dạng sai thì dừng, nêu số dòng."""
    blocks, body = [], None
    for n, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        if line.startswith("@@@ "):
            head, body = line[4:].split(" :: "), []
            if len(head) not in (1, 3) or not all(part.strip() for part in head):
                sys.exit(f"spec dòng {n}: cần `@@@ <file>` hoặc `@@@ <file> :: <đầu dòng mở> :: <đầu dòng kế | END>`")
            blocks.append((n, head, body))
        elif body is not None:
            body.append(line)
    spec = {}
    for n, head, body in blocks:
        if len(head) == 3:
            item = {"from": head[1], "to": head[2], "new": "\n".join(body).strip("\n")}
        else:
            if body.count("===") != 1:
                sys.exit(f"spec dòng {n}: khối cặp cần đúng một dòng `===`, đang có {body.count('===')}")
            cut = body.index("===")
            old, new = ("\n".join(part).strip("\n") for part in (body[:cut], body[cut + 1:]))
            # chữ mới trống là xoá dòng, chữ cũ trống là nối cuối: cả hai tính trọn dòng, kèm xuống dòng của nó
            item = [old if old and new else old and old + "\n", new if old else new + "\n"]
        spec.setdefault(head[0].strip(), []).append(item)
    return spec


def replace_section(text, item):
    """(chữ mới, None) hoặc (None, lỗi). Dòng trống cuối đoạn là khoảng ngăn với đoạn kế: thay thì giữ, xoá thì bỏ theo."""
    crlf = newline_of(text) == "\r\n"
    lines = (text.replace("\r\n", "\n") if crlf else text).split("\n")
    starts = [i for i, line in enumerate(lines) if line.startswith(item["from"])]
    if len(starts) != 1:
        return None, f"dòng mở khớp {len(starts)} dòng (cần 1): {item['from'][:70]!r}"
    start = starts[0]
    end = len(lines) if item["to"] == "END" else next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith(item["to"])), None)
    if end is None:
        return None, f"không thấy dòng kế sau dòng mở: {item['to'][:70]!r}"
    blank = end
    while blank > start and not lines[blank - 1].strip():
        blank -= 1
    before, after = lines[:start], lines[end:]
    if item["new"]:
        before += item["new"].split("\n") + lines[blank:end]
    elif end == len(lines):  # xoá đoạn cuối: file vẫn kết bằng đúng một xuống dòng
        while before and not before[-1].strip():
            before.pop()
        after = [""]
    out = "\n".join(before + after)
    return (out.replace("\n", "\r\n") if crlf else out), None


def plan_file(path, pairs):
    """Trả (bytes mới, số cặp, lỗi[], ghi chú[]) mà không ghi gì."""
    try:
        raw = open(path, "rb").read()
    except OSError as e:
        return None, 0, [f"không đọc được: {e.strerror}"], []
    bom = raw.startswith(BOM)
    try:
        text = raw[len(BOM) if bom else 0:].decode("utf-8")
    except UnicodeDecodeError as e:
        return None, 0, [f"không phải UTF-8 (byte {e.start})"], []
    nl = newline_of(text)
    errors, notes = [], []
    for i, pair in enumerate(pairs, 1):
        if isinstance(pair, dict) and set(pair) == {"from", "to", "new"}:
            changed, error = replace_section(text, pair)
            if error:
                errors.append(f"khối {i}: {error}")
            else:
                text = changed
            continue
        ends = pair[0] if isinstance(pair, list) and len(pair) == 2 and isinstance(pair[0], list) else None
        parts = [*ends, pair[1]] if ends else pair
        if not (isinstance(parts, list) and len(parts) == (3 if ends else 2) and all(isinstance(s, str) for s in parts)
                and (not ends or all(s.strip() for s in ends))):
            errors.append(f"cặp {i}: cần [\"cũ\", \"mới\"] hay [[\"mốc đầu\", \"mốc cuối\"], \"mới\"]")
            continue
        parts = [s.replace("\r\n", "\n") for s in parts]
        if nl == "\r\n":
            parts = [s.replace("\n", "\r\n") for s in parts]
        if ends:
            head, tail, new = parts
            span, error = find_range(text, head, tail)
            if error:
                errors.append(f"cặp {i}: {error}")
                continue
            gone = text[span[0]:span[1]].splitlines()
            notes.append(f"cặp {i}: thay {len(gone)} dòng, từ {gone[0][:60]!r} tới {gone[-1][:60]!r}")
            text = text[:span[0]] + new + text[span[1]:]
            continue
        old, new = parts
        if old == "":
            if text and not text.endswith("\n"):
                text += nl or "\n"
            text += new
            continue
        n = text.count(old)
        if n != 1:
            errors.append(f"cặp {i}: chuỗi cũ xuất hiện {n} lần (cần 1): {old[:70]!r}")
            continue
        text = text.replace(old, new, 1)
    out = (BOM if bom else b"") + text.encode("utf-8")
    return out, len(pairs), errors, notes


def parse_blocks(text):
    """Spec chữ thô → {đường dẫn: [[cũ, mới], ...]}. Xuống dòng cuối mỗi phần không thuộc phần đó: xoá hay thêm trọn một
    dòng thì để thêm một dòng trống. Chữ nằm ngoài khối là lỗi, không bỏ qua: mốc gõ sai làm mất cả khối mà không ai biết."""
    spec, path, part, start = {}, None, None, 0  # part: None ngoài khối, 0 phần cũ, 1 phần mới
    for i, line in enumerate(text.split("\n"), 1):
        if part is None:
            if line.startswith(FILE) and line[len(FILE):].strip():
                path = line[len(FILE):].strip()
                spec.setdefault(path, [])
            elif line == OLD and path:
                pair, part, start = ([], []), 0, i
            elif line.strip():
                raise ValueError(f"dòng {i} ngoài khối: {line[:70]!r}")
        elif line == (NEW if part == 0 else END):
            if part:
                old, new = ("\n".join(p) for p in pair)
                if GAP in pair[0]:
                    k = pair[0].index(GAP)
                    head, tail = "\n".join(pair[0][:k]), "\n".join(pair[0][k + 1:])
                    if GAP in pair[0][k + 1:] or not head.strip() or not tail.strip():
                        raise ValueError(f"khối ở dòng {start}: `{GAP}` cần đúng một lần, có chữ ở cả hai phía")
                    old = [head, "\n" + tail]  # phần bỏ là trọn dòng: mốc cuối bắt đầu ở đầu dòng
                spec[path].append([old, new if old else new + "\n"])  # nối cuối file: file kết bằng xuống dòng
            part = None if part else 1
        elif line in (OLD, NEW, END):
            raise ValueError(f"dòng {i}: mốc {line!r} nằm trong khối mở ở dòng {start}; nội dung có dòng này thì dùng spec JSON")
        else:
            pair[part].append(line)
    if part is not None:
        raise ValueError(f"khối mở ở dòng {start} không đóng")
    return spec


def read_spec(path):
    text = open(path, encoding="utf-8-sig").read()
    first = text.lstrip()
    if first.startswith(("{", "[")):
        return json.loads(text)
    return parse_patch(text) if first.startswith("@@@ ") else parse_blocks(text)


def write_file(path, data, retries=40, delay=0.05):
    """Ghi `data`, thử lại chừng hai giây. Tiến trình khác đang ánh xạ file vào bộ nhớ thì Windows từ chối mở để ghi
    (`OSError 22`, đo 2026-12-25), nội dung cũ còn nguyên; bên giữ thường nhả ngay."""
    for left in range(retries, -1, -1):
        try:
            with open(path, "wb") as f:
                f.write(data)
            return
        except OSError:
            if not left:
                raise
            time.sleep(delay)


def apply(spec_path, root, dry_run, retries=40, delay=0.05):
    try:
        spec = read_spec(spec_path)
    except (OSError, ValueError) as e:
        sys.exit(f"spec: {e}")
    if not isinstance(spec, dict) or not spec:
        sys.exit("spec: cần object {đường dẫn: [[cũ, mới], ...]}, khối chữ thô mở bằng `=== <đường dẫn>` hay bản vá mở bằng `@@@ <đường dẫn>`")
    planned, failed = [], 0
    for rel, pairs in spec.items():
        if not isinstance(pairs, list):
            print(f"LỖI {rel}: cần danh sách cặp")
            failed += 1
            continue
        path = os.path.join(root, rel)
        out, n, errors, notes = plan_file(path, pairs)
        for e in errors:
            print(f"LỖI {rel}: {e}")
        if errors:
            failed += 1
            continue
        mixed = out is not None and newline_of(out.decode("utf-8", "replace")) is None
        planned.append((rel, path, out, n, mixed, notes))
    if failed:
        print(f"không ghi file nào: {failed} file lỗi")
        return 1
    for done, (rel, path, out, n, mixed, notes) in enumerate(planned):
        if not dry_run:
            try:
                write_file(path, out, retries=retries, delay=delay)
            except OSError as e:
                print(f"LỖI {rel}: không ghi được: {e.strerror}\ndừng giữa chừng: đã ghi {done} file đầu, còn "
                      f"{len(planned) - done} file chưa ghi; bỏ các file đã ghi khỏi spec rồi chạy lại")
                return 1
        print(f"{rel}: {n} cặp" + (" (file lẫn CRLF và LF, spec áp nguyên)" if mixed else ""))
        for note in notes:
            print("  " + note)
    print(("chạy thử, chưa ghi: " if dry_run else "đã ghi: ") + f"{len(planned)} file")
    return 0


def selftest():
    tmp = tempfile.mkdtemp(prefix="text_edit_")
    me = os.path.abspath(__file__)
    fails = []

    def write(name, data):
        with open(os.path.join(tmp, name), "wb") as f:
            f.write(data)

    def read(name):
        return open(os.path.join(tmp, name), "rb").read()

    def run(spec, *flags, cli=False, retries=40, delay=0.05):
        spec_path = os.path.join(tmp, "spec")
        with open(spec_path, "w", encoding="utf-8", newline="") as f:
            f.write(spec if isinstance(spec, str) else json.dumps(spec, ensure_ascii=False))
        if cli:
            r = subprocess.run([sys.executable, "-X", "utf8", "-I", me, "apply", spec_path,
                                "--root", tmp, *flags], capture_output=True, text=True, encoding="utf-8")
            return r.returncode, r.stdout + r.stderr
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                code = apply(spec_path, tmp, "--dry-run" in flags, retries=retries, delay=delay)
            except SystemExit as e:
                if isinstance(e.code, int):
                    code = e.code
                elif e.code is None:
                    code = 0
                else:
                    print(e.code)
                    code = 1
        return code, buf.getvalue()

    def case(name, ok):
        print(("ok   " if ok else "ĐỎ   ") + name)
        if not ok:
            fails.append(name)

    try:
        write("crlf.md", "a\r\nb\r\nc\r\n".encode())
        write("lf.md", BOM + "x\ny".encode())
        code, out = run({"crlf.md": [["a\nb", "A\nB"], ["A\nB\nc", "A\nB\nC"]], "lf.md": [["", "z\n"]]}, cli=True)
        case("CRLF giữ CRLF, cặp sau thấy kết quả cặp trước",
             code == 0 and "đã ghi: 2 file" in out and read("crlf.md") == b"A\r\nB\r\nC\r\n")
        case("nối cuối file thêm xuống dòng, giữ BOM", read("lf.md") == BOM + b"x\ny\nz\n")

        write("one.md", b"q\n")
        before = read("crlf.md")
        code, out = run({"crlf.md": [["C", "D"]], "one.md": [["missing", "w"]]}, cli=True)
        case("chuỗi vắng: thoát 1, không file nào ghi", code == 1 and read("crlf.md") == before and "0 lần" in out)

        write("two.md", b"k k\n")
        code, out = run({"two.md": [["k", "m"]]})
        case("chuỗi xuất hiện hai lần: lỗi", code == 1 and read("two.md") == b"k k\n" and "2 lần" in out)

        code, out = run({"one.md": [["q", "r"]]}, "--dry-run")
        case("--dry-run không ghi", code == 0 and read("one.md") == b"q\n" and "chưa ghi" in out)

        write("bad.md", b"\xff\xfe")
        code, out = run({"bad.md": [["a", "b"]]})
        case("file không UTF-8: lỗi", code == 1 and "UTF-8" in out)

        if os.name == "nt":
            hold = ("import mmap, sys, time\n"
                    "for line in sys.stdin:\n"
                    "    path, sec = line.strip().split('\\t')\n"
                    "    f = open(path, 'rb')\n"
                    "    m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)\n"
                    "    print('giữ', flush=True)\n"
                    "    time.sleep(float(sec))\n"
                    "    m.close()\n"
                    "    f.close()\n")
            holder = subprocess.Popen([sys.executable, "-X", "utf8", "-I", "-c", hold],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
            try:
                for i, (held, want, told) in enumerate(((0.03, (0, b"R\n", b"P\n"), "đã ghi: 2 file"),
                                                        (5, (1, b"R\n", b"p\n"), "đã ghi 1 file đầu, còn 1 file chưa ghi"))):
                    held_name = f"held{i}.md"
                    write("free.md", b"r\n")
                    write(held_name, b"p\n")
                    holder.stdin.write(f"{os.path.join(tmp, held_name)}\t{held}\n")
                    holder.stdin.flush()
                    holder.stdout.readline()
                    code, out = run({"free.md": [["r", "R"]], held_name: [["p", "P"]]}, retries=6, delay=0.01)
                    got = (code, read("free.md"), read(held_name))
                    case(f"file bị tiến trình khác ánh xạ {held} s: {told}", got == want and told in out)
            finally:
                holder.kill()
                holder.communicate()

        write("raw.py", b'a = "x\\n"\r\nb = 2\r\nc = 3\r\n')
        code, out = run('=== raw.py\n<<<<\na = "x\\n"\nb = 2\n====\na = \'\\\\\'\n>>>>\n\n<<<<\nc = 3\n\n====\n>>>>\n'
                        '=== one.md\n<<<<\n====\ncuối\n>>>>\n')
        case("spec chữ thô: `\\\\`, nháy lấy nguyên; hai khối một file; dòng trống cuối xoá trọn dòng",
             code == 0 and read("raw.py") == b"a = '\\\\'\r\n")
        case("spec chữ thô: phần cũ rỗng nối cuối file, kết bằng xuống dòng", read("one.md") == "q\ncuối\n".encode())
        page = "# A\r\nmở\r\n## B\r\nmột\r\nhai ## C\r\n## C\r\nba\r\n## C\r\nbốn\r\n"
        write("range.md", page.encode())
        code, out = run("=== range.md\n<<<<\n## B\n....\n## C\n====\n## B\nmới\n## C\n>>>>\n")
        case("đoạn giữa hai mốc: thay tới mốc cuối gần nhất đứng đầu dòng, giữ CRLF, in số dòng bỏ",
             code == 0 and read("range.md") == "# A\r\nmở\r\n## B\r\nmới\r\n## C\r\nba\r\n## C\r\nbốn\r\n".encode()
             and "thay 4 dòng, từ '## B' tới '## C'" in out)
        before = read("range.md")
        for name, spec, told in (
                ("mốc đầu khớp hai chỗ", {"range.md": [[["## C", "bốn"], "x"]]}, "mốc đầu xuất hiện 2 lần"),
                ("mốc cuối chỉ có trước mốc đầu", {"range.md": [[["ba", "# A"], "x"]]}, "không thấy mốc cuối"),
                ("mốc rỗng", {"range.md": [[["ba", ""], "x"]]}, "cần ["),
                ("`....` ở cuối phần cũ", "=== range.md\n<<<<\nba\n....\n====\nx\n>>>>\n", "cả hai phía"),
                ("hai `....`", "=== range.md\n<<<<\n# A\n....\nba\n....\nbốn\n====\nx\n>>>>\n", "đúng một lần")):
            code, out = run(spec)
            case(f"đoạn giữa hai mốc, {name}: lỗi, không ghi", code == 1 and told in out and read("range.md") == before)
        for name, spec, told in (
                ("chữ ngoài khối", "=== one.md\nq\n<<<<\nq\n====\nw\n>>>>\n", "dòng 2 ngoài khối"),
                ("khối trước mọi `===`", "<<<<\nq\n====\nw\n>>>>\n", "dòng 1 ngoài khối"),
                ("khối không đóng", "=== one.md\n<<<<\nq\n====\nw\n", "dòng 2 không đóng"),
                ("mốc trong nội dung", "=== one.md\n<<<<\nq\n====\nw\n====\nv\n>>>>\n", "dòng 6: mốc '===='")):
            code, out = run(spec)
            case(f"spec chữ thô, {name}: lỗi nêu dòng, không ghi",
                 code == 1 and told in out and read("one.md") == "q\ncuối\n".encode())

        page = "# t\n\n## A\nmột\n\n## B\nhai \"\\n\"\n\n## C\nba\n"
        write("p.md", page.replace("\n", "\r\n").encode())
        code, _ = run("@@@ p.md :: ## A :: ## B\n## A\nmới\n\n@@@ p.md\nhai \"\\n\"\n===\nhai\nrưỡi\n")
        case("bản vá chữ: thay đoạn giữ dòng ngăn, cặp không escape, giữ CRLF", code == 0 and read("p.md")
             == "# t\n\n## A\nmới\n\n## B\nhai\nrưỡi\n\n## C\nba\n".replace("\n", "\r\n").encode())
        code, _ = run("@@@ p.md :: ## B :: ## C\n@@@ p.md\nmới\n===\n@@@ p.md\n===\nnối\n")
        case("bản vá chữ: xoá đoạn, xoá dòng, nối cuối", code == 0 and read("p.md")
             == "# t\n\n## A\n\n## C\nba\nnối\n".replace("\n", "\r\n").encode())
        code, _ = run("@@@ p.md :: ## C :: END\n")
        case("bản vá chữ: xoá đoạn cuối, file kết bằng một xuống dòng", code == 0 and read("p.md") == b"# t\r\n\r\n## A\r\n")
        write("twin.py", b"def a():\n    x\ndef ab():\n    y\n")
        for label, spec, want in (("dòng mở khớp hai dòng", "@@@ twin.py :: def a :: END\nz\n", "khớp 2 dòng"),
                                  ("dòng mở so cả thụt lề", "@@@ twin.py :: x :: END\nz\n", "khớp 0 dòng"),
                                  ("dòng kế chỉ tìm sau dòng mở", "@@@ twin.py :: def ab :: def a()\nz\n", "không thấy dòng kế")):
            code, out = run(spec)
            case(f"bản vá chữ: {label} thì lỗi, không ghi", code == 1 and want in out and read("twin.py") == b"def a():\n    x\ndef ab():\n    y\n")
        for label, spec in (("thiếu ===", "@@@ twin.py\nx\n"), ("chữ trước khối đầu", "x\n@@@ twin.py\nx\n===\ny\n"),
                            ("đầu khối thiếu phần", "@@@ twin.py :: def a()\nx\n===\nz\n")):
            code, _ = run(spec)
            case(f"bản vá chữ: {label} thì dừng, không ghi", code == 1 and b"z" not in read("twin.py") and b"x" in read("twin.py"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest: " + ("xanh" if not fails else f"đỏ {len(fails)}"))
    return 1 if fails else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("apply")
    a.add_argument("spec")
    a.add_argument("--root", default=".")
    a.add_argument("--dry-run", action="store_true")
    sub.add_parser("selftest")
    args = ap.parse_args()
    if args.cmd == "apply":
        return apply(args.spec, args.root, args.dry_run)
    return selftest()


if __name__ == "__main__":
    sys.exit(main())
