"""Đọc, ghi ô của bảng dịch CSV theo key, không mở bảng tính. Tài liệu: docs/Editor/LocalizationImport.md › Sửa ô từ dòng lệnh.

  python sheet_cells.py get <sheet.csv> --cols key,vi,context [--prefix menu.] [--missing fr]
      in TSV có dòng tiêu đề; xuống dòng trong ô in thành \\n, dấu cách đặc biệt thành \\u202F. --missing: chỉ dòng mà cột đó còn trống.
  python sheet_cells.py set <sheet.csv> <cells.tsv> [--long] [--dry-run]
      TSV cùng dạng `get` in ra: cột đầu là key, mỗi cột sau là một cột của bảng. Ô trống giữ nguyên ô đang có.
      --long: không tiêu đề, mỗi dòng một ô `key, cột, chữ`.
      Key, cột lạ hay dòng sai số ô thì không ghi gì, thoát 1. In mỗi ô đổi: cũ -> mới.
  python sheet_cells.py diff <cũ.csv> <mới.csv> [--cols de,fr] [--prefix menu.] [--count]
      ô khác nhau và tổng theo cột. Đổi ngoài --cols, thêm hay mất dòng: in NGOÀI PHẠM VI, thoát 1.
  python sheet_cells.py blind <sheet.csv> <cột> --out <tsv> [--prefix p] [--skip p] [--places <tsv>] [--shuffle <seed>]
      chữ của một cột cho người kiểm mù: chỉ số thứ tự, không key, không câu gốc, không context.
  python sheet_cells.py score <sheet.csv> <cột> <answers.tsv> --codes <tsv> --shuffle <seed> [--prefix p] [--show en] [--notes] [--answered-only]
      chấm lượt ghép mã với chữ đã xáo bằng `blind --shuffle` cùng seed, cùng --prefix.
  python sheet_cells.py selftest
"""
import argparse
import csv
import io
import os
import random
import re
import subprocess
import sys
import tempfile

BOM = b"\xef\xbb\xbf"
# Nhìn như dấu cách hay không nhìn thấy: in, gõ bằng mã để người sửa thấy và không làm rơi chúng.
HIDDEN = "\u00a0\u00ad\u200b\u202f\u2060\ufeff"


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
    cell = cell.replace("\r\n", "\n").replace("\n", "\\n")
    return "".join(f"\\u{ord(c):04X}" if c in HIDDEN else c for c in cell)


def unescape(cell):
    return re.sub(r"\\u([0-9A-Fa-f]{4})", lambda m: chr(int(m[1], 16)), cell.replace("\\n", "\n"))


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
    # Không dùng splitlines: nó cắt cả ở U+2028, U+0085 nằm trong câu.
    lines = [line for line in re.split("\r?\n", open(args.cells, encoding="utf-8-sig", newline="").read()) if line.strip()]
    errors, changes, wanted = [], [], []
    if args.long:
        for number, line in enumerate(lines, 1):
            cells = line.split("\t")
            if len(cells) != 3:
                errors.append(f"dòng {number}: {len(cells)} ô, cần 3: key, cột, chữ")
            elif cells[1] not in head or cells[1] == "key":
                errors.append(f"dòng {number}: bảng không có cột {cells[1]!r}")
            else:
                wanted.append((number, cells[0], [(head.index(cells[1]), cells[2])]))
    else:
        names = lines[0].split("\t") if lines else []
        if len(names) < 2 or names[0] != "key":
            sys.exit(f"{args.cells}: dòng đầu cần là key và ít nhất một cột, cách nhau bằng tab")
        cols = [column(head, name) for name in names[1:]]
        for number, line in enumerate(lines[1:], 2):
            cells = line.split("\t")
            if len(cells) != len(names):
                errors.append(f"dòng {number}: {len(cells)} ô, cần {len(names)}")
            else:
                wanted.append((number, cells[0], list(zip(cols, cells[1:]))))

    for number, name, cells in wanted:
        if name not in by_key:
            errors.append(f"dòng {number}: bảng không có key {name!r}")
            continue
        row = by_key[name]
        for col, cell in cells:
            # Ô viết \n bằng chữ và ô xuống dòng thật nhập vào game như nhau: coi là không đổi, giữ cách viết đang có.
            if cell and escape(unescape(cell)) != escape(row[col]):
                changes.append((name, head[col], row[col], cell))
                row[col] = unescape(cell)
    if errors:
        print("\n".join("LỖI " + e for e in errors))
        print(f"không ghi gì: {len(errors)} lỗi")
        return 1
    for name, col, old, new in changes:
        print(f"{name} [{col}] {escape(old) or '(trống)'} -> {escape(unescape(new))}")
    if changes and not args.dry_run:
        out = io.StringIO(newline="")
        csv.writer(out, lineterminator=newline).writerows(rows)
        with open(args.sheet, "wb") as f:
            f.write((BOM if bom else b"") + out.getvalue().encode("utf-8"))
    print(("chạy thử, chưa ghi: " if args.dry_run else "đã ghi: ") + f"{len(changes)} ô")
    return 0


def by_key(path):
    rows, _, _ = read_sheet(path)
    key = column(rows[0], "key")
    return rows[0], {row[key]: dict(zip(rows[0], row)) for row in rows[1:] if row[key]}


def diff(args):
    head_old, old = by_key(args.old)
    head, new = by_key(args.new)
    cols = args.cols.split(",") if args.cols else [c for c in head if c != "key"]
    for name in cols:
        column(head, name)
    count, outside = dict.fromkeys(cols, 0), []
    for key in [*new, *(k for k in old if k not in new)]:
        if not key.startswith(args.prefix):
            continue
        if key not in new or key not in old:
            outside.append(f"{key}: {'mất dòng' if key not in new else 'dòng mới'}")
            continue
        for name in dict.fromkeys([*head, *head_old]):
            a, b = escape(old[key].get(name, "")), escape(new[key].get(name, ""))
            if a == b:
                continue
            line = f"{key} [{name}] {a or '(trống)'} -> {b or '(trống)'}"
            if name not in count:
                outside.append(line)
                continue
            count[name] += 1
            if not args.count:
                print(line)
    print("đổi: " + " · ".join(f"{name} {n}" for name, n in count.items()))
    for line in outside:
        print("NGOÀI PHẠM VI " + line)
    return 1 if outside else 0


def texts(sheet, name, prefix="", skip=""):
    """key -> chữ trên một dòng của một cột, theo thứ tự bảng; bỏ ô trống. Xuống dòng thành ⏎."""
    head, rows = by_key(sheet)
    column(head, name)
    return {key: row[name].replace("\r\n", "\n").replace("\\n", "⏎").replace("\n", "⏎") for key, row in rows.items()
            if key.startswith(prefix) and not (skip and key.startswith(skip)) and row[name].strip()}


def shuffled(found, name, seed):
    """Thứ tự phát cho người kiểm: số n là phần tử thứ n. Chỉ phụ thuộc tập key, tên cột và seed, nên chấm lại được."""
    order = sorted(found)
    random.Random(f"{name}{seed}").shuffle(order)
    return order


def read_places(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return dict(line.rstrip("\r\n").split("\t", 1) for line in f if "\t" in line)


def blind_lines(found, order, places=None):
    """Dòng phát cho người kiểm mù. Key, câu gốc và context đều nói sẵn nghĩa nên không có mặt; places là chỗ hiện, viết trung tính."""
    if places is None:
        return [f"{i}\t{found[key]}" for i, key in enumerate(order, 1)]
    missing = [key for key in order if key not in places]
    if missing:
        sys.exit("thiếu chỗ hiện của: " + ", ".join(missing))
    return [f"U{i:02d}\t{places[key]}\t{found[key]}" for i, key in enumerate(order, 1)]


def write_lines(path, lines):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(line + "\n" for line in lines)


def blind(args):
    found = texts(args.sheet, args.column, args.prefix, args.skip)
    order = shuffled(found, args.column, args.shuffle) if args.shuffle else list(found)
    write_lines(args.out, blind_lines(found, order, read_places(args.places) if args.places else None))
    print(f"{len(order)} dòng → {args.out}")
    return 0


def judge(answers, codes, order, found, show=None, notes=False, answered_only=False):
    """(số mã được chấm, dòng sai, dòng hợp hơn một chữ). answers: các dòng `mã, số chọn, số khác cũng hợp, ghi chú`."""
    given = {}
    for line in answers:
        cells = [cell.strip() for cell in line.split("\t")]
        if cells[0] in codes:
            given[cells[0]] = cells[1:] + [""] * 3
    asked = [code for code in codes if code in given or not answered_only]
    wrong, also = [], []
    for code in asked:
        key = codes[code]
        title = f"{code} {key} " + (f"{show[key]} " if show else "") + f"= {found.get(key)}"
        if code not in given:
            wrong.append(f"{title}: không trả lời")
            continue
        best, second, note = given[code][:3]
        chosen = order[int(best) - 1] if best.isdigit() and 0 < int(best) <= len(order) else None
        if chosen != key:
            wrong.append(f"{title}: chọn {found.get(chosen)} ({chosen}) · {note}")
        others = [order[int(n) - 1] for n in re.findall(r"\d+", second) if 0 < int(n) <= len(order)]
        others = [other for other in others if other != key]
        if others:
            also.append(f"{title}: cũng hợp " + ", ".join(f"{found[o]} ({o})" for o in others) + f" · {note}")
        elif note and chosen == key and notes:
            also.append(f"{title}: {note}")
    return len(asked), wrong, also


def report(name, judged, notes=False):
    total, wrong, also = judged
    print(f"{name}: đúng {total - len(wrong)}/{total}, sai {len(wrong)}, hợp hơn một tên {len(also)}")
    print("\n".join(["— SAI", *wrong, "— HỢP HƠN MỘT TÊN" + (", GHI CHÚ" if notes else ""), *also]))


def score(args):
    found = texts(args.sheet, args.column, args.prefix)
    order = shuffled(found, args.column, args.shuffle)
    answers = open(args.answers, encoding="utf-8-sig").read().splitlines()
    show = texts(args.sheet, args.show, args.prefix) if args.show else None
    report(args.column, judge(answers, read_places(args.codes), order, found, show, args.notes, args.answered_only), args.notes)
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
            # Văng lỗi cũng thoát 1: tách ra, không thì ca "phải bị chặn" xanh cả khi bỏ chặn.
            return (-1 if "Traceback" in r.stderr else r.returncode), r.stdout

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

        reset(clean)
        with open(cells, "w", encoding="utf-8", newline="") as f:
            f.write("a.x\tde\tHal\\u202Flo\na.y\tcontext\tc\n")
        code, out = run("set", sheet, cells, "--long")
        case("--long: mỗi dòng một ô, \\u202F thành ký tự thật, get in lại mã",
             code == 0 and "2 ô" in out and "Hal\u202flo".encode() in content()
             and run("get", sheet, "--cols", "de", "--prefix", "a.x")[1] == "de\nHal\\u202Flo\n")
        before = content()
        with open(cells, "w", encoding="utf-8", newline="") as f:
            f.write("a.x\tde\tServus\na.y\tkhông có\tx\n")
        case("--long cột lạ: không ghi gì", run("set", sheet, cells, "--long")[0] == 1 and content() == before)

        other = os.path.join(tmp, "cu.csv")
        with open(other, "wb") as f:
            f.write(clean)
        code, out = run("diff", other, sheet, "--cols", "de,context")
        case("diff: từng ô đổi và tổng theo cột", code == 0 and "a.x [de] (trống) -> Hal\\u202Flo" in out and "de 1 · context 1" in out)
        code, out = run("diff", other, sheet, "--cols", "de", "--count")
        case("diff: cột ngoài phạm vi đổi thì đỏ", code == 1 and "NGOÀI PHẠM VI a.y [context]" in out and "a.x [de]" not in out)
        reset(clean.replace(b"b.z,Go,,Los\n", b""))
        case("diff: mất dòng thì đỏ", run("diff", other, sheet, "--cols", "de") == (1, "đổi: de 0\nNGOÀI PHẠM VI b.z: mất dòng\n"))

        names = [f"n.{i}" for i in range(8)]
        reset(("key,en,context,de\n" + "".join(f"{k},E{i},C{i},D{i}\n" for i, k in enumerate(names)) + "ui.ok,Yes,button,Ja\n").encode())
        out_file, places, codes = (os.path.join(tmp, n) for n in ("b.tsv", "p.tsv", "k.tsv"))
        run("blind", sheet, "de", "--prefix", "n.", "--shuffle", "3", "--out", out_file)
        shown = open(out_file, encoding="utf-8").read().splitlines()
        case("blind --shuffle: đủ chữ, đã xáo, không lộ key, câu gốc, context",
             sorted(s.split("\t")[1] for s in shown) == [f"D{i}" for i in range(8)]
             and shown != [f"{i + 1}\tD{i}" for i in range(8)] and not re.search(r"n\.|E\d|C\d", "\n".join(shown)))
        with open(places, "w", encoding="utf-8") as f:
            f.write("ui.ok\tnút trong popup\n")
        run("blind", sheet, "de", "--skip", "n.", "--places", places, "--out", out_file)
        case("blind --places: số, chỗ hiện, chữ", open(out_file, encoding="utf-8").read() == "U01\tnút trong popup\tJa\n")
        case("blind: thiếu chỗ hiện thì báo, không phát", run("blind", sheet, "de", "--places", places, "--out", out_file)[0] == 1)

        number = {s.split("\t")[1]: s.split("\t")[0] for s in shown}
        with open(codes, "w", encoding="utf-8") as f:
            f.writelines(f"A{i}\t{k}\n" for i, k in enumerate(names))
        with open(cells, "w", encoding="utf-8") as f:
            f.write(f"A0\t{number['D0']}\t\t\nA1\t{number['D2']}\t\tkhó\nA2\t{number['D2']}\t{number['D2']},{number['D5']}\t\nA3\t{number['D3']}\t\tlạ tai\n")
        flags = ("--codes", codes, "--prefix", "n.", "--answered-only", "--notes", "--show", "en")
        code, out = run("score", sheet, "de", cells, "--shuffle", "3", *flags)
        case("score: đúng, sai, hợp hơn một tên, ghi chú", code == 0 and out.startswith("de: đúng 3/4, sai 1, hợp hơn một tên 2\n")
             and "A1 n.1 E1 = D1: chọn D2 (n.2) · khó" in out and "A2 n.2 E2 = D2: cũng hợp D5 (n.5)" in out and "A3 n.3 E3 = D3: lạ tai" in out)
        case("score: chưa trả lời là sai", "đúng 3/8, sai 5" in run("score", sheet, "de", cells, "--shuffle", "3", "--codes", codes, "--prefix", "n.")[1])
        case("score: seed khác thì không khớp", "đúng 3/4" not in run("score", sheet, "de", cells, "--shuffle", "4", *flags)[1])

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
    sp.add_argument("--long", action="store_true", help="mỗi dòng một ô: key, cột, chữ; không tiêu đề")
    sp.add_argument("--dry-run", action="store_true")
    sp.set_defaults(fn=put)
    sp = sub.add_parser("diff")
    sp.add_argument("old")
    sp.add_argument("new")
    sp.add_argument("--cols", default="", help="các cột được phép đổi; bỏ trống là mọi cột")
    sp.add_argument("--prefix", default="")
    sp.add_argument("--count", action="store_true", help="chỉ in tổng")
    sp.set_defaults(fn=diff)
    sp = sub.add_parser("blind")
    sp.add_argument("sheet")
    sp.add_argument("column")
    sp.add_argument("--out", required=True)
    sp.add_argument("--prefix", default="")
    sp.add_argument("--skip", default="", help="bỏ key mở đầu bằng chữ này")
    sp.add_argument("--places", default="", help="TSV `key, chỗ hiện`")
    sp.add_argument("--shuffle", default="", help="seed xáo; bỏ trống thì theo thứ tự bảng")
    sp.set_defaults(fn=blind)
    sp = sub.add_parser("score")
    sp.add_argument("sheet")
    sp.add_argument("column")
    sp.add_argument("answers")
    sp.add_argument("--codes", required=True, help="TSV `mã, key`")
    sp.add_argument("--shuffle", required=True)
    sp.add_argument("--prefix", default="")
    sp.add_argument("--show", default="", help="cột in kèm cho dễ đọc, như câu gốc")
    sp.add_argument("--notes", action="store_true", help="in cả ghi chú của hàng ghép đúng")
    sp.add_argument("--answered-only", action="store_true", help="chỉ chấm mã có trong câu trả lời: lượt kiểm lại vài tên")
    sp.set_defaults(fn=score)
    sub.add_parser("selftest").set_defaults(fn=lambda _: selftest())
    args = ap.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
