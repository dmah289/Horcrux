"""Thay chuỗi chính xác trên nhiều file trong một lệnh: soát hết rồi mới ghi, giữ kiểu xuống dòng và BOM của từng file.

  python text_edit.py apply <spec> [--root <dir>] [--dry-run]
      spec: {"<đường dẫn>": [["<cũ>", "<mới>"], ...], ...}, đường dẫn tính từ --root (mặc định thư mục hiện tại).
      Các cặp của một file áp theo thứ tự; mỗi <cũ> phải xuất hiện đúng một lần trong file lúc áp cặp đó.
      <cũ> rỗng: nối <mới> vào cuối file (thêm xuống dòng trước nếu file chưa kết bằng xuống dòng).
      Spec chữ thô (file không mở bằng `{`) cho đoạn nhiều dòng, nhiều `"` và `\\`: chữ giữa các dòng mốc lấy nguyên.
          === <đường dẫn>
          <<<<
          <cũ>
          ====
          <mới>
          >>>>
      Viết spec bằng "\\n"; file CRLF thì tool đổi sang CRLF. Một cặp sai ở bất kỳ file nào thì không file nào được ghi.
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
FILE, OLD, NEW, END = "=== ", "<<<<", "====", ">>>>"  # dòng mốc của spec chữ thô, đứng riêng một dòng


def newline_of(text):
    crlf = text.count("\r\n")
    lone = text.count("\n") - crlf
    if crlf and lone:
        return None  # lẫn hai kiểu: không đổi spec
    return "\r\n" if crlf else "\n"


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
    return json.loads(text) if text.lstrip().startswith(("{", "[")) else parse_blocks(text)


def apply(spec_path, root, dry_run):
    try:
        spec = read_spec(spec_path)
    except (OSError, ValueError) as e:
        sys.exit(f"spec: {e}")
    if not isinstance(spec, dict) or not spec:
        sys.exit("spec: cần object {đường dẫn: [[cũ, mới], ...]}, hay khối chữ thô mở bằng `=== <đường dẫn>`")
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
        with open(os.path.join(tmp, "spec"), "w", encoding="utf-8") as f:
            f.write(spec if isinstance(spec, str) else json.dumps(spec, ensure_ascii=False))
        r = subprocess.run([sys.executable, "-X", "utf8", "-I", me, "apply", os.path.join(tmp, "spec"),
                            "--root", tmp, *flags], capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr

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

        write("raw.py", b'a = "x\\n"\r\nb = 2\r\nc = 3\r\n')
        code, out = run('=== raw.py\n<<<<\na = "x\\n"\nb = 2\n====\na = \'\\\\\'\n>>>>\n\n<<<<\nc = 3\n\n====\n>>>>\n'
                        '=== one.md\n<<<<\n====\ncuối\n>>>>\n')
        case("spec chữ thô: `\\\\`, nháy lấy nguyên; hai khối một file; dòng trống cuối xoá trọn dòng",
             code == 0 and read("raw.py") == b"a = '\\\\'\r\n")
        case("spec chữ thô: phần cũ rỗng nối cuối file, kết bằng xuống dòng", read("one.md") == "q\ncuối\n".encode())
        for name, spec, told in (
                ("chữ ngoài khối", "=== one.md\nq\n<<<<\nq\n====\nw\n>>>>\n", "dòng 2 ngoài khối"),
                ("khối trước mọi `===`", "<<<<\nq\n====\nw\n>>>>\n", "dòng 1 ngoài khối"),
                ("khối không đóng", "=== one.md\n<<<<\nq\n====\nw\n", "dòng 2 không đóng"),
                ("mốc trong nội dung", "=== one.md\n<<<<\nq\n====\nw\n====\nv\n>>>>\n", "dòng 6: mốc '===='")):
            code, out = run(spec)
            case(f"spec chữ thô, {name}: lỗi nêu dòng, không ghi",
                 code == 1 and told in out and read("one.md") == "q\ncuối\n".encode())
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
