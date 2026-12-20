"""Tờ ảnh mang mã cho lượt kiểm mù ghép tên với vật. Tài liệu: docs/Editor/LocalizationImport.md › Kiểm mù. Cần Pillow.

  python code_sheets.py <images.tsv> --out <thư mục> --codes <tsv> [--only key1,key2]
      images.tsv: mỗi dòng `key, đường dẫn ảnh, đường dẫn ảnh…`. Ra các tờ 01.png, 02.png…, mỗi hàng một vật mang mã, và TSV
      `mã, key` cho `sheet_cells.py score --codes`: file này là đáp án, để ngoài thư mục phát cho người kiểm.
  python code_sheets.py selftest
"""
import argparse
import os
import random
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

SEED = 20261217
ROWS, COLS, CELL, LABEL = 12, 10, 104, 84


def codes(keys):
    """mã -> key. Cố định cho mọi ngôn ngữ nên tờ ảnh dùng chung; thứ tự không theo key, để số thứ tự không gợi ý tên."""
    order = sorted(keys)
    random.Random(SEED).shuffle(order)
    return {f"A{i + 1:03d}": key for i, key in enumerate(order)}


def draw(rows, out):
    """rows: (nhãn, [ảnh]) mỗi hàng một vật."""
    font = ImageFont.load_default(size=24)
    sheet = Image.new("RGB", (LABEL + COLS * CELL, len(rows) * CELL), (214, 219, 226))
    pen = ImageDraw.Draw(sheet)
    for y, (label, paths) in enumerate(rows):
        top = y * CELL
        pen.line((0, top, sheet.width, top), fill=(120, 128, 140), width=2)
        pen.text((8, top + CELL // 2 - 14), label, fill=(20, 20, 20), font=font)
        # Nhiều ảnh quá một hàng thì thu nhỏ cho đủ: không ảnh nào bị bỏ khỏi phép kiểm.
        width = min(CELL, COLS * CELL // max(1, len(paths)))
        for x, path in enumerate(paths):
            icon = Image.open(path).convert("RGBA")
            icon.thumbnail((width - 6, CELL - 6), Image.LANCZOS)
            sheet.paste(icon, (LABEL + x * width + (width - icon.width) // 2, top + (CELL - icon.height) // 2), icon)
    sheet.save(out)


def write_sheets(rows, out):
    """Xóa tờ cũ rồi vẽ; trả số tờ. Tờ cũ còn lại thì người kiểm thấy vật không thuộc lượt này."""
    os.makedirs(out, exist_ok=True)
    for old in os.listdir(out):
        if old.endswith(".png") and old[:-4].isdigit():
            os.remove(os.path.join(out, old))
    starts = range(0, len(rows), ROWS)
    for start in starts:
        draw(rows[start:start + ROWS], os.path.join(out, f"{start // ROWS + 1:02d}.png"))
    return len(starts)


def read_images(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        lines = [line.rstrip("\r\n").split("\t") for line in f if line.strip()]
    missing = [image for line in lines for image in line[1:] if not os.path.isfile(image)]
    bare = [line[0] for line in lines if len(line) < 2]
    if missing or bare:
        sys.exit("\n".join([f"không có ảnh: {image}" for image in missing] + [f"key không có ảnh nào: {key}" for key in bare]))
    return {line[0]: line[1:] for line in lines}


def make(args):
    images = read_images(args.images)
    if os.path.abspath(os.path.dirname(os.path.abspath(args.codes))) == os.path.abspath(args.out):
        sys.exit("--codes là đáp án: để ngoài thư mục phát cho người kiểm")
    wanted = args.only.split(",") if args.only else list(images)
    unknown = [key for key in wanted if key not in images]
    if unknown:
        sys.exit("không có key: " + ", ".join(unknown))
    found = {code: key for code, key in codes(images).items() if key in wanted}
    count = write_sheets([(code, images[key]) for code, key in found.items()], args.out)
    with open(args.codes, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{code}\t{key}\n" for code, key in found.items())
    print(f"{len(found)} vật, {count} tờ → {args.out}")
    return 0


def selftest():
    fails = []

    def case(name, ok):
        print(("ok   " if ok else "ĐỎ   ") + name)
        if not ok:
            fails.append(name)

    keys = [f"n.{i:02d}" for i in range(20)]
    found = codes(keys)
    case("mã: đủ key, không theo thứ tự key, không đổi theo thứ tự đưa vào",
         sorted(found.values()) == keys and list(found.values()) != keys and codes(reversed(keys)) == found)
    with tempfile.TemporaryDirectory(prefix="code_sheets_") as tmp:
        red = os.path.join(tmp, "red.png")
        Image.new("RGBA", (200, 200), (255, 0, 0, 255)).save(red)
        out = os.path.join(tmp, "out")
        os.makedirs(out)
        Image.new("RGB", (4, 4)).save(os.path.join(out, "09.png"))
        count = write_sheets([("A001", [red]), ("A002", [red] * 13)] + [(f"A{i:03d}", [red]) for i in range(3, 14)], out)
        case("tờ: mỗi tờ 12 hàng, tờ cũ bị xóa", count == 2 and sorted(os.listdir(out)) == ["01.png", "02.png"])
        sheet = Image.open(os.path.join(out, "01.png"))
        width = COLS * CELL // 13
        centers = [sheet.getpixel((LABEL + x * width + width // 2, CELL + CELL // 2)) for x in range(13)]
        case("hàng 13 ảnh: đủ 13 ảnh", centers == [(255, 0, 0)] * 13)
        case("hàng một ảnh: ô kế trống", sheet.getpixel((LABEL + CELL + CELL // 2, CELL // 2)) == (214, 219, 226))
    print("selftest: " + (f"{len(fails)} ca ĐỎ" if fails else "mọi ca đúng"))
    return 1 if fails else 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images")
    ap.add_argument("--out", required=True)
    ap.add_argument("--codes", required=True)
    ap.add_argument("--only", default="")
    sys.exit(make(ap.parse_args()))


if __name__ == "__main__":
    main()
