"""Lớp của chữ art, nút có viền và bóng dọc một đường cắt: bản Python của DemoCompare.Layers (DemoCompare.Layers.cs cạnh
thư mục này), cho công cụ Python đọc ảnh không cần mở Unity. Cùng thước, cùng đáp án: selftest chạy lại nguyên các ca của
Tests/EditMode/DemoCompareLayersTests.cs.

  layers.py split <ảnh> --cut col|row --index N [--from a --to b] [--edge 12 --blend 1]
  layers.py selftest
Gọi từ Python: split_layers(line) nhận dãy pixel RGB (list tuple, mảng numpy N×3), trả list Layer.
Tài liệu: docs/Editor/UIReskin.md › Layers trong Python.
"""
import argparse
import os
import sys
import tempfile

FLAT_SPAN = 12  # lệch kênh lớn nhất giữa hai đầu lõi dải không quá số này thì dải là màu phẳng, quá thì là gradient
EDGE, BLEND = 12, 1  # mặc định của DemoCompare.Layers


def step(a, b):
    """Tổng lệch ba kênh: thước của ranh lớp."""
    return abs(int(a[0]) - int(b[0])) + abs(int(a[1]) - int(b[1])) + abs(int(a[2]) - int(b[2]))


def channel_delta(a, b):
    return max(abs(int(a[i]) - int(b[i])) for i in range(3))


class Layer:
    """Một dải từ start tới end (tính cả hai đầu); first, last là màu hai đầu lõi, mean là màu trung bình lõi."""

    def __init__(self, start, end, first, last, mean):
        self.start, self.end, self.first, self.last, self.mean = start, end, first, last, mean

    @property
    def length(self):
        return self.end - self.start + 1

    @property
    def gradient(self):
        return channel_delta(self.first, self.last) > FLAT_SPAN

    @staticmethod
    def measure(line, start, end):
        """Lõi bỏ một pixel mỗi mép: mép pha màu lớp kề."""
        inset = 1 if end - start >= 2 else 0
        a, b = start + inset, end - inset
        total = [sum(int(line[i][c]) for i in range(a, b + 1)) for c in range(3)]
        n = b - a + 1
        return Layer(start, end, tuple(int(v) for v in line[a][:3]), tuple(int(v) for v in line[b][:3]),
                     tuple(t // n for t in total))

    def join(self, other):
        """Hai nửa của một lớp bị dải nhiễu cắt: trung bình theo bề dày, đầu của nửa trước, cuối của nửa sau."""
        w0, w1 = self.length, other.length
        mean = tuple((self.mean[c] * w0 + other.mean[c] * w1) // (w0 + w1) for c in range(3))
        return Layer(self.start, other.end, self.first, other.last, mean)

    def describe(self, offset=0):
        """`a-b (dày) r,g,b`, gradient ghi `đầu→cuối`: cùng dạng dòng của DemoCompare.Layers."""
        rgb = (lambda c: f'{c[0]},{c[1]},{c[2]}')
        return f'{self.start + offset}-{self.end + offset} ({self.length}) ' + (
            f'{rgb(self.first)}→{rgb(self.last)}' if self.gradient else rgb(self.mean))


def split_layers(line, edge=EDGE, blend=BLEND):
    """Ranh lớp là hai pixel kề lệch tổng ba kênh quá edge, nên ruột gradient là một lớp; dải không quá blend px (khử răng
    cưa) bỏ; hai lớp kề cùng màu (nhiễu cắt đôi) gộp. Vị trí tính từ đầu dãy."""
    layers, start, n = [], 0, len(line)
    for i in range(1, n + 1):
        if i < n and step(line[i - 1], line[i]) <= edge:
            continue
        if i - start > blend:
            layer = Layer.measure(line, start, i - 1)
            if layers and step(layers[-1].last, layer.first) <= edge:
                layers[-1] = layers[-1].join(layer)
            else:
                layers.append(layer)
        start = i
    return layers


def load_rgb(path):
    """Ảnh thành mảng RGB, gốc trên trái, bỏ alpha như Texture2D.LoadImage rồi đọc Color32 của DemoCompare."""
    import cv2
    import numpy as np
    data = np.fromfile(path, np.uint8)  # imread không mở được đường dẫn có ký tự ngoài ANSI trên Windows
    image = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if image is None:
        raise SystemExit(f'không đọc được ảnh {path}')
    return image[..., ::-1]


def split_image(path, vertical, index, start=0, end=None, edge=EDGE, blend=BLEND):
    """Các dòng của DemoCompare.Layers(path, vertical, index, from, to, edge, blend)."""
    rgb = load_rgb(path)
    across, length = (rgb.shape[1], rgb.shape[0]) if vertical else (rgb.shape[0], rgb.shape[1])
    end = length if end is None else min(end, length)
    if not 0 <= index < across or not 0 <= start < end:
        raise SystemExit(f"đường cắt {'cột' if vertical else 'hàng'} {index}, {start}..{end} nằm ngoài ảnh "
                         f'{rgb.shape[1]}x{rgb.shape[0]}')
    line = rgb[start:end, index] if vertical else rgb[index, start:end]
    return [layer.describe(start) for layer in split_layers(line, edge, blend)]


def cmd_split(args):
    for row in split_image(args.image, args.cut == 'col', args.index, args.start, args.to, args.edge, args.blend):
        print(row)
    return 0


def write_column(folder, name, height, colour):
    """Ảnh rộng 3 px, mỗi hàng một màu, y tính từ trên: như WriteColumn của DemoCompareLayersTests."""
    import cv2
    import numpy as np
    image = np.array([[colour(y)[::-1]] * 3 for y in range(height)], np.uint8)
    path = os.path.join(folder, name)
    cv2.imwrite(path, image)
    return path


def cmd_selftest(_):
    results = []

    def check(condition, message):
        results.append(bool(condition))
        print(('ok   ' if condition else 'FAIL ') + message)

    white, black, red = (255, 255, 255), (0, 0, 0), (255, 0, 0)
    # Đáp án chép từ DemoCompareLayersTests.cs, không tính lại bằng code này.
    cases = [
        ('aa', 16, lambda y: white if y < 5 else (128, 128, 128) if y == 5 else black if y < 10 else red, {},
         ['0-4 (5) 255,255,255', '6-9 (4) 0,0,0', '10-15 (6) 255,0,0'], 'bỏ pixel khử răng cưa giữa hai lớp'),
        ('gradient', 24, lambda y: black if y < 4 else (255, 200 - 5 * (y - 4), 0), {},
         ['0-3 (4) 0,0,0', '4-23 (20) 255,195,0→255,110,0'], 'ruột gradient là một lớp, ghi hai đầu'),
        ('noise', 10, lambda y: (255, 60, 60) if y == 5 else red, {}, ['0-9 (10) 255,0,0'], 'gộp lớp bị nhiễu cắt đôi'),
        # Đối chứng ghi trong comment của test C#: blend 0 giữ pixel pha thành lớp riêng.
        ('aa', 16, lambda y: white if y < 5 else (128, 128, 128) if y == 5 else black if y < 10 else red, {'blend': 0},
         ['0-4 (5) 255,255,255', '5-5 (1) 128,128,128', '6-9 (4) 0,0,0', '10-15 (6) 255,0,0'], 'blend 0 giữ nét 1 px'),
    ]
    with tempfile.TemporaryDirectory() as folder:
        for name, height, colour, options, want, what in cases:
            got = split_image(write_column(folder, name + '.png', height, colour), True, 1, 0, height, **options)
            check(got == want, f'{what}: {got}')
        path = write_column(folder, 'range.png', 16, lambda y: white if y < 5 else black if y < 10 else red)
        got = split_image(path, True, 1, 3, 12)
        check(got == ['3-4 (2) 255,255,255', '5-9 (5) 0,0,0', '10-11 (2) 255,0,0'], f'from/to: vị trí tính trong ảnh {got}')
        rows = split_image(path, False, 7, 0, 3)
        check(rows == ['0-2 (3) 0,0,0'], f'cắt theo hàng: {rows}')
    line = [black] * 4 + [(255, 200 - 5 * k, 0) for k in range(20)]
    check([(l.start, l.end, l.gradient) for l in split_layers(line)] == [(0, 3, False), (4, 23, True)],
          'split_layers nhận dãy tuple, không cần ảnh')
    print(f'layers selftest: {sum(results)}/{len(results)}')
    return 0 if all(results) else 1


def main(argv):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('split', help='các lớp dọc một cột hay hàng của ảnh')
    p.add_argument('image')
    p.add_argument('--cut', choices=('col', 'row'), required=True)
    p.add_argument('--index', type=int, required=True)
    p.add_argument('--from', dest='start', type=int, default=0)
    p.add_argument('--to', type=int)
    p.add_argument('--edge', type=int, default=EDGE)
    p.add_argument('--blend', type=int, default=BLEND)
    p.set_defaults(handler=cmd_split)
    sub.add_parser('selftest').set_defaults(handler=cmd_selftest)
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
