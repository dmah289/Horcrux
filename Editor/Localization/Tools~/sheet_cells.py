"""Đọc, ghi ô của bảng dịch CSV theo key, không mở bảng tính. Tài liệu: docs/Editor/LocalizationImport.md › Sửa ô từ dòng lệnh.

  python sheet_cells.py get <sheet.csv> --cols key,vi,context [--prefix menu.] [--missing fr]
      in TSV có dòng tiêu đề; xuống dòng trong ô in thành \\n. --missing: chỉ dòng mà cột đó còn trống.
  python sheet_cells.py set <sheet.csv> <cells.tsv> [--dry-run]
      TSV cùng dạng `get` in ra: cột đầu là key, mỗi cột sau là một cột của bảng. Ô trống giữ nguyên ô đang có.
      Key, cột lạ hay dòng sai số ô thì không ghi gì, thoát 1. In mỗi ô đổi: cũ -> mới.
  python sheet_cells.py selftest
"""
import argparse
import csv
import io
import os
import subprocess
import sys
import tempfile

BOM = b"\xef\xbb\xbf"


def read_sheet(path):
    """(dòng[], có BOM, kiểu xuống dòng giữa các dòng). newline="" giữ nguyên xuống dòng nằm trong ô."""
    raw = open(path, "rb").read()
    bom = raw.startswith(BOM)
    text = raw[len(BOM) if bom else 0:].decode("utf-8")
    rows = list(csv.reader(io.StringIO(text, newline=""), strict=True))
    if not rows or "key" not in rows[0]:
        sys.exit(f"{path}: không có cột key")
    return rows, bom, "\r\n" if text.split("\n", 1)[0].endswith("\r") else "\n"


def column(head, name):
    if name not in head:
        sys.exit(f"bảng không có cột {name!r}; có: {', '.join(head)}")
    return head.index(name)


def escape(cell):
    return cell.replace("\r\n", "\n").replace("\n", "\\n")


def get(args):
    rows, _, _ = read_sheet(args.sheet)
    head = rows[0]
    key = column(head, "key")
    cols = [column(head, name) for name in args.cols.split(",")]
    missing = column(head, args.missing) if args.missing else None
    print("\t".join(head[c] for c in cols))
    for row in rows[1:]:
        if row[key].startswith(args.prefix) and (missing is None or not row[missing].strip()):
            print("\t".join(escape(row[c]) for c in cols))
    return 0


def put(args):
    rows, bom, newline = read_sheet(args.sheet)
    head = rows[0]
    key = column(head, "key")
    by_key = {row[key]: row for row in rows[1:]}
    lines = [line for line in open(args.cells, encoding="utf-8-sig").read().splitlines() if line.strip()]
    names = lines[0].split("\t") if lines else []
    if len(names) < 2 or names[0] != "key":
        sys.exit(f"{args.cells}: dòng đầu cần là key và ít nhất một cột, cách nhau bằng tab")
    cols = [column(head, name) for name in names[1:]]

    errors, changes = [], []
    for number, line in enumerate(lines[1:], 2):
        cells = line.split("\t")
        if len(cells) != len(names):
            errors.append(f"dòng {number}: {len(cells)} ô, cần {len(names)}")
        elif cells[0] not in by_key:
            errors.append(f"dòng {number}: bảng không có key {cells[0]!r}")
        else:
            row = by_key[cells[0]]
            for col, cell in zip(cols, cells[1:]):
                # Ô viết \n bằng chữ và ô xuống dòng thật nhập vào game như nhau: coi là không đổi, giữ cách viết đang có.
                if cell and cell != escape(row[col]):
                    changes.append((cells[0], head[col], row[col], cell))
                    row[col] = cell.replace("\\n", "\n")
    if errors:
        print("\n".join("LỖI " + e for e in errors))
        print(f"không ghi gì: {len(errors)} lỗi")
        return 1
    for name, col, old, new in changes:
        print(f"{name} [{col}] {escape(old) or '(trống)'} -> {escape(new)}")
    if changes and not args.dry_run:
        out = io.StringIO(newline="")
        csv.writer(out, lineterminator=newline).writerows(rows)
        with open(args.sheet, "wb") as f:
            f.write((BOM if bom else b"") + out.getvalue().encode("utf-8"))
    print(("chạy thử, chưa ghi: " if args.dry_run else "đã ghi: ") + f"{len(changes)} ô")
    return 0


def selftest():
    me, fails = os.path.abspath(__file__), []

    def case(name, ok):
        print(("ok   " if ok else "ĐỎ   ") + name)
        if not ok:
            fails.append(name)

    with tempfile.TemporaryDirectory(prefix="sheet_cells_") as tmp:
        sheet, cells = os.path.join(tmp, "s.csv"), os.path.join(tmp, "c.tsv")

        def run(*cmd):
            r = subprocess.run([sys.executable, "-X", "utf8", "-I", me, *cmd], capture_output=True, text=True, encoding="utf-8")
            return r.returncode, r.stdout

        def put_cells(text, *flags):
            with open(cells, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            return run("set", sheet, cells, *flags)

        def reset(data):
            with open(sheet, "wb") as f:
                f.write(data)

        def content():
            return open(sheet, "rb").read()

        clean = 'key,en,context,de\na.x,"Hi, you",greeting,\na.y,Chair,"a\nb",Stuhl\nb.z,Go,,Los\n'.encode()
        reset(clean)
        case("get --missing chỉ ra ô trống", run("get", sheet, "--cols", "key,en", "--missing", "de") == (0, "key\ten\na.x\tHi, you\n"))
        case("get in xuống dòng thành \\n, lọc theo đầu key",
             run("get", sheet, "--cols", "key,context", "--prefix", "a.y") == (0, "key\tcontext\na.y\ta\\nb\n"))

        code, out = put_cells("key\tde\na.x\tHal-\\nlo\na.y\t\n")
        case("set: \\n thành xuống dòng, ô trống giữ nguyên, ô khác không đổi",
             code == 0 and content() == clean.replace(b"greeting,\n", b'greeting,"Hal-\nlo"\n') and "1 ô" in out)

        reset(clean)
        case("--dry-run không ghi", put_cells("key\tde\na.x\tHallo\n", "--dry-run")[0] == 0 and content() == clean)
        code, out = put_cells("key\tde\na.x\tHallo\nno.key\tX\n")
        case("key lạ: không ghi gì, kể cả dòng đúng", code == 1 and content() == clean and "no.key" in out)
        case("cột lạ: không ghi gì", put_cells("key\tfr\na.x\tSalut\n")[0] == 1 and content() == clean)
        case("dòng thiếu ô: không ghi gì", put_cells("key\ten\tde\na.x\tHallo\n")[0] == 1 and content() == clean)

        literal = clean.replace(b"greeting,", b"greeting,Hal-\\nlo")
        reset(literal)
        code, out = put_cells(run("get", sheet, "--cols", "key,context,de")[1])
        case("ghi lại đúng thứ vừa get: file không đổi byte nào", code == 0 and content() == literal and "0 ô" in out)

        reset(BOM + clean.replace(b"\n", b"\r\n").replace(b"a\r\nb", b"a\nb"))
        before = content()
        put_cells("key\tde\nb.z\tLauf\n")
        case("giữ BOM, CRLF giữa các dòng, LF trong ô", content() == before.replace(b"Los", b"Lauf"))
    print("selftest: " + (f"{len(fails)} ca ĐỎ" if fails else "mọi ca đúng"))
    return 1 if fails else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("get")
    sp.add_argument("sheet")
    sp.add_argument("--cols", required=True)
    sp.add_argument("--prefix", default="")
    sp.add_argument("--missing", default="")
    sp.set_defaults(fn=get)
    sp = sub.add_parser("set")
    sp.add_argument("sheet")
    sp.add_argument("cells")
    sp.add_argument("--dry-run", action="store_true")
    sp.set_defaults(fn=put)
    sub.add_parser("selftest").set_defaults(fn=lambda _: selftest())
    args = ap.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
