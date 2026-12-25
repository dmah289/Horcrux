"""Thay chuỗi chính xác trên nhiều file trong một lệnh: soát hết rồi mới ghi, giữ kiểu xuống dòng và BOM của từng file.

  python text_edit.py apply <spec.json> [--root <dir>] [--dry-run]
      spec: {"<đường dẫn>": [["<cũ>", "<mới>"], ...], ...}, đường dẫn tính từ --root (mặc định thư mục hiện tại).
      Các cặp của một file áp theo thứ tự; mỗi <cũ> phải xuất hiện đúng một lần trong file lúc áp cặp đó.
      <cũ> rỗng: nối <mới> vào cuối file (thêm xuống dòng trước nếu file chưa kết bằng xuống dòng).
      Viết spec bằng "\\n"; file CRLF thì tool đổi sang CRLF. Một cặp sai ở bất kỳ file nào thì không file nào được ghi.
      spec không mở đầu bằng `{` là bản vá chữ, viết nguyên văn, không escape. Mỗi khối bắt đầu bằng một dòng `@@@ `:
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
import json
import os
import shutil
import subprocess
import sys
import tempfile

BOM = b"\xef\xbb\xbf"


def newline_of(text):
    crlf = text.count("\r\n")
    lone = text.count("\n") - crlf
    if crlf and lone:
        return None  # lẫn hai kiểu: không đổi spec
    return "\r\n" if crlf else "\n"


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
        elif line.strip():
            sys.exit(f"spec dòng {n}: chữ nằm trước khối `@@@ ` đầu tiên")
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
    """Trả (bytes mới, số cặp, lỗi[]) mà không ghi gì."""
    try:
        raw = open(path, "rb").read()
    except OSError as e:
        return None, 0, [f"không đọc được: {e.strerror}"]
    bom = raw.startswith(BOM)
    try:
        text = raw[len(BOM) if bom else 0:].decode("utf-8")
    except UnicodeDecodeError as e:
        return None, 0, [f"không phải UTF-8 (byte {e.start})"]
    nl = newline_of(text)
    errors = []
    for i, pair in enumerate(pairs, 1):
        if isinstance(pair, dict) and set(pair) == {"from", "to", "new"}:
            changed, error = replace_section(text, pair)
            if error:
                errors.append(f"khối {i}: {error}")
            else:
                text = changed
            continue
        if not (isinstance(pair, list) and len(pair) == 2 and all(isinstance(s, str) for s in pair)):
            errors.append(f"cặp {i}: cần [\"cũ\", \"mới\"]")
            continue
        old, new = (s.replace("\r\n", "\n") for s in pair)
        if nl == "\r\n":
            old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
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
    return out, len(pairs), errors


def apply(spec_path, root, dry_run):
    try:
        with open(spec_path, encoding="utf-8-sig", newline="") as f:
            source = f.read()
        spec = json.loads(source) if source.lstrip().startswith("{") else parse_patch(source)
    except (OSError, ValueError) as e:
        sys.exit(f"spec: {e}")
    if not isinstance(spec, dict) or not spec:
        sys.exit("spec: cần object {đường dẫn: [[cũ, mới], ...]}")
    planned, failed = [], 0
    for rel, pairs in spec.items():
        if not isinstance(pairs, list):
            print(f"LỖI {rel}: cần danh sách cặp")
            failed += 1
            continue
        path = os.path.join(root, rel)
        out, n, errors = plan_file(path, pairs)
        for e in errors:
            print(f"LỖI {rel}: {e}")
        if errors:
            failed += 1
            continue
        mixed = out is not None and newline_of(out.decode("utf-8", "replace")) is None
        planned.append((rel, path, out, n, mixed))
    if failed:
        print(f"không ghi file nào: {failed} file lỗi")
        return 1
    for rel, path, out, n, mixed in planned:
        if not dry_run:
            with open(path, "wb") as f:
                f.write(out)
        print(f"{rel}: {n} cặp" + (" (file lẫn CRLF và LF, spec áp nguyên)" if mixed else ""))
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

    def run(spec, *flags):
        with open(os.path.join(tmp, "spec.json"), "w", encoding="utf-8", newline="") as f:
            f.write(spec if isinstance(spec, str) else json.dumps(spec, ensure_ascii=False))
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", me, "apply", os.path.join(tmp, "spec.json"),
                            "--root", tmp, *flags], capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout

    def case(name, ok):
        print(("ok   " if ok else "ĐỎ   ") + name)
        if not ok:
            fails.append(name)

    try:
        write("crlf.md", "a\r\nb\r\nc\r\n".encode())
        write("lf.md", BOM + "x\ny".encode())
        code, _ = run({"crlf.md": [["a\nb", "A\nB"], ["A\nB\nc", "A\nB\nC"]], "lf.md": [["", "z\n"]]})
        case("CRLF giữ CRLF, cặp sau thấy kết quả cặp trước", code == 0 and read("crlf.md") == b"A\r\nB\r\nC\r\n")
        case("nối cuối file thêm xuống dòng, giữ BOM", read("lf.md") == BOM + b"x\ny\nz\n")

        write("one.md", b"q\n")
        before = read("crlf.md")
        code, out = run({"crlf.md": [["C", "D"]], "one.md": [["missing", "w"]]})
        case("chuỗi vắng: thoát 1, không file nào ghi", code == 1 and read("crlf.md") == before and "0 lần" in out)

        write("two.md", b"k k\n")
        code, out = run({"two.md": [["k", "m"]]})
        case("chuỗi xuất hiện hai lần: lỗi", code == 1 and read("two.md") == b"k k\n" and "2 lần" in out)

        code, out = run({"one.md": [["q", "r"]]}, "--dry-run")
        case("--dry-run không ghi", code == 0 and read("one.md") == b"q\n" and "chưa ghi" in out)

        write("bad.md", b"\xff\xfe")
        code, out = run({"bad.md": [["a", "b"]]})
        case("file không UTF-8: lỗi", code == 1 and "UTF-8" in out)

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
