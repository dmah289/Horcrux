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
      Thay cả một đoạn dài mà không chép nó: phần <cũ> ghi dòng đầu, một dòng `....`, dòng cuối (JSON: ["<đầu>", "<cuối>"]);
      cả đoạn, kể cả hai mốc, thành <mới>. Mốc đầu phải xuất hiện đúng một lần, mốc cuối là chỗ gần nhất sau nó.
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
    return json.loads(text) if text.lstrip().startswith(("{", "[")) else parse_blocks(text)


def write_file(path, data):
    """Ghi `data`, thử lại chừng hai giây. Tiến trình khác đang ánh xạ file vào bộ nhớ thì Windows từ chối mở để ghi
    (`OSError 22`, đo 2026-12-25), nội dung cũ còn nguyên; bên giữ thường nhả ngay."""
    for left in range(40, -1, -1):
        try:
            with open(path, "wb") as f:
                f.write(data)
            return
        except OSError:
            if not left:
                raise
            time.sleep(0.05)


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
                write_file(path, out)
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

        if os.name == "nt":
            hold = ("import mmap, sys, time\nf = open(sys.argv[1], 'rb')\nm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)\n"
                    "print('giữ', flush=True)\ntime.sleep(float(sys.argv[2]))\n")
            for held, want, told in ((0.6, (0, b"R\n", b"P\n"), "đã ghi: 2 file"),
                                     (30, (1, b"R\n", b"p\n"), "đã ghi 1 file đầu, còn 1 file chưa ghi")):
                write("free.md", b"r\n")
                write("held.md", b"p\n")
                holder = subprocess.Popen([sys.executable, "-X", "utf8", "-I", "-c", hold, os.path.join(tmp, "held.md"), str(held)],
                                          stdout=subprocess.PIPE)
                holder.stdout.readline()
                code, out = run({"free.md": [["r", "R"]], "held.md": [["p", "P"]]})
                got = (code, read("free.md"), read("held.md"))
                holder.kill()
                holder.communicate()
                case(f"file bị tiến trình khác ánh xạ {held} s: {told}", got == want and told in out)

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
