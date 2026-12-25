"""So hai lượt đo của cùng một tập hàng, ghép theo khoá: giá trị nào đổi, mất, có lại; có đáp án thì lượt nào gần hơn.
Tài liệu: docs/Editor/RunDiff.md.

  python run_diff.py compare <cũ> <mới> --key case,id --value got.1 [--value <đường>]... [--truth truth.1]
                             [--by group] [--rows rows] [--noise 0.02] [--show 10]
  python run_diff.py selftest

<cũ>, <mới>: JSON (mảng object, hay object chứa mảng ở `--rows`) hoặc JSONL. Đường trong một hàng: `got.1` là phần tử 1
của mảng `got`. Thoát 0 khi không gì đổi, 1 khi có đổi, 2 khi không so được.
"""
import argparse
import collections
import json
import math
import os
import statistics
import sys
import tempfile

MISSING = object()


def at(item, path):
    """Giá trị ở đường `a.b.1`; MISSING khi đường không có trong hàng."""
    for part in path.split('.'):
        if isinstance(item, list) and part.isdigit() and int(part) < len(item):
            item = item[int(part)]
        elif isinstance(item, dict) and part in item:
            item = item[part]
        else:
            return MISSING
    return item


def value(row, path):
    """Như `at`, nhưng thiếu và NaN đều là None: lượt đó không ra số. NaN để nguyên thì mọi phép so với nó đều "không đổi"."""
    found = at(row, path)
    return None if found is MISSING or isinstance(found, float) and math.isnan(found) else found


def load(path, inside=None):
    with open(path, encoding='utf-8') as f:
        data = [json.loads(line) for line in f if line.strip()] if path.endswith('.jsonl') else json.load(f)
    data = at(data, inside) if inside else data
    if not isinstance(data, list) or not data or not all(isinstance(r, dict) for r in data):
        raise ValueError(f'{path}: cần một mảng object không rỗng' + (f' ở `{inside}`' if inside else '; mảng nằm trong object thì thêm --rows'))
    return data


def indexed(rows, keys, fields, name):
    """{khoá: hàng}. Hai hàng cùng khoá, khác số thì không biết ghép hàng nào: từ chối, không lấy hàng sau đè hàng trước."""
    for path in keys + fields:
        if all(at(r, path) is MISSING for r in rows):
            raise ValueError(f'{name}: không hàng nào có `{path}`')
    held, clash = {}, collections.Counter()
    for row in rows:
        key = tuple(json.dumps(value(row, k), ensure_ascii=False) for k in keys)
        if key in held and any(value(held[key], f) != value(row, f) for f in fields):
            clash[key] += 1
        held.setdefault(key, row)
    if clash:
        raise ValueError(f'{name}: {len(clash)} khoá có nhiều hàng khác số, thêm trường vào --key: '
                         + ' · '.join(said(k) for k in list(clash)[:3]))
    return held


def said(key):
    return ' '.join(part.strip('"') for part in key)


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def p90(values):
    return statistics.quantiles(values, n=10, method='inclusive')[8] if len(values) > 1 else values[0]


def compared(pairs, path, truth, noise, show):
    """(có gì đổi, các dòng) của một giá trị trên [(khoá, hàng cũ, hàng mới)]."""
    read = [(k, value(a, path), value(b, path), a, b) for k, a, b in pairs]
    both = [r for r in read if r[1] is not None and r[2] is not None]
    lost = [r for r in read if r[1] is not None and r[2] is None]
    back = [r for r in read if r[1] is None and r[2] is not None]
    gap = lambda r: abs(r[2] - r[1]) if number(r[1]) and number(r[2]) else math.inf * (r[1] != r[2]) if r[1] != r[2] else 0  # noqa: E731
    moved = sorted((r for r in both if gap(r) > noise), key=gap, reverse=True)
    small = sum(0 < gap(r) <= noise for r in both)
    flips = sum(number(a) and number(b) and a * b < 0 for _, a, b, _, _ in moved)
    line = f'{path}: {len(both)} hàng cả hai lượt có số · đổi {len(moved)}' + (f' (> {noise:g}), {small} đổi nhỏ hơn' if noise else '')
    line += f' · đổi dấu {flips} · mất số {len(lost)} · có lại số {len(back)}'
    lines = [line]
    if truth:
        held = [(a, b, value(x, truth), value(y, truth)) for _, a, b, x, y in both]
        held = [h for h in held if all(number(v) for v in h)]
        if held:
            old, new = [abs(a - t) for a, _, t, _ in held], [abs(b - t) for _, b, _, t in held]
            wrong = [sum(got * t < 0 for got, t in side if abs(t) > noise) for side in
                     ([(a, t) for a, _, t, _ in held], [(b, t) for _, b, _, t in held])]
            lines.append(f'  so với đáp án trên {len(held)} hàng ấy: sai số {statistics.fmean(old):.4f} → {statistics.fmean(new):.4f}'
                         f' · p90 {p90(old):.4f} → {p90(new):.4f} · sai dấu {wrong[0]} → {wrong[1]}'
                         f' · gần hơn {sum(n < o for o, n in zip(old, new))}, xa hơn {sum(n > o for o, n in zip(old, new))}')
            shifted = sum(abs(t - u) > noise for _, _, t, u in held)
            if shifted:
                lines.append(f'  đáp án tự đổi ở {shifted} hàng: bước vừa sửa cũng dựng nên đáp án, sai số hai lượt không cùng thước')
        else:
            lines.append('  không hàng nào có đủ hai số và đáp án')
    for kind, rows in (('đổi', moved), ('mất', lost), ('có lại', back)):
        lines += [f'  {kind:6} {said(k)}: {a} → {b}' for k, a, b, _, _ in rows[:show]]
        lines += [f'  {kind:6} … còn {len(rows) - show}'] if show and len(rows) > show else []
    return bool(moved or lost or back), lines


def compare(old, new, keys, values, truth=None, by=(), noise=0.0, show=10):
    """(mã, các dòng) trên hai mảng hàng."""
    fields = values + ([truth] if truth else []) + list(by)
    try:
        before, now = indexed(old, keys, fields, 'lượt cũ'), indexed(new, keys, fields, 'lượt mới')
    except ValueError as error:
        return 2, [str(error)]
    pairs = [(k, before[k], now[k]) for k in before if k in now]
    gone, extra = [k for k in before if k not in now], [k for k in now if k not in before]
    lines = [f'ghép {len(pairs)} hàng · chỉ lượt cũ có {len(gone)} · chỉ lượt mới có {len(extra)}']
    lines += [f'  chỉ {name}: ' + ' · '.join(said(k) for k in keys_[:show or 1]) + (' …' if len(keys_) > (show or 1) else '')
              for name, keys_ in (('cũ', gone), ('mới', extra)) if keys_]
    if not pairs:
        return 2, lines + ['không hàng nào ghép được: khoá của hai lượt không cùng nghĩa']
    groups = collections.defaultdict(list)
    for pair in pairs:
        groups[' '.join(str(value(pair[1], b)) for b in by)].append(pair)
    changed = bool(gone or extra)
    for name, held in groups.items():
        for path in values:
            red, found = compared(held, path, truth, noise, show)
            changed |= red
            lines += [(f'[{name}] ' if by else '') + found[0]] + found[1:]
    return int(changed), lines


def selftest():
    fails = []
    check = lambda ok, name: ok or fails.append(name)  # noqa: E731
    row = lambda i, y, t=.5, g='a': {'id': i, 'got': [0, y], 'truth': t, 'g': g}  # noqa: E731
    run = lambda a, b, **k: (lambda code, lines: (code, '\n'.join(lines)))(*compare(a, b, ['id'], ['got.1'], **k))  # noqa: E731

    base = [row('x', .4), row('y', -.2), row('z', None)]
    check(run(base, base[::-1])[0] == 0, 'cùng số, khác thứ tự hàng: không đổi')
    code, text = run(base, [row('w', .4), row('y', .1), row('z', .3)])
    check(code == 1 and 'ghép 2 hàng · chỉ lượt cũ có 1 · chỉ lượt mới có 1' in text and 'chỉ cũ: x' in text and 'chỉ mới: w' in text, f'hàng một lượt có: {text}')
    check('1 hàng cả hai lượt có số · đổi 1 · đổi dấu 1 · mất số 0 · có lại số 1' in text and 'y: -0.2 → 0.1' in text, f'đổi, đổi dấu, có lại: {text}')
    check(run(base, base[:2])[0] == 1, 'thiếu hẳn một hàng: mã 1')
    code, text = run(base, [row('x', None), *base[1:]])
    check(code == 1 and 'đổi 0 · đổi dấu 0 · mất số 1' in text and 'x: 0.4 → None' in text, f'mất số đếm riêng, không vào phần đổi, vẫn là mã 1: {code} {text}')
    check('mất số 1' in run(base, [row('x', float('nan')), *base[1:]])[1], 'NaN là không ra số')
    check('mất số 1' in run(base, [{'id': 'x', 'got': [0]}, *base[1:]])[1], 'thiếu ô ở một hàng là không ra số')

    code, text = run([row('x', .40), row('y', .1)], [row('x', .41), row('y', .2)], noise=.02)
    check(code == 1 and 'đổi 1 (> 0.02), 1 đổi nhỏ hơn' in text and 'x: ' not in text, f'mức nhiễu: {text}')
    check(run([row('x', .40)], [row('x', .41)], noise=.02)[0] == 0, 'chỉ đổi dưới mức nhiễu: mã 0')

    code, text = run([row('x', 1), row('x', 2)], base)
    check(code == 2 and '1 khoá có nhiều hàng khác số' in text, f'khoá trùng khác số thì từ chối: {code} {text}')
    check(run([row('x', 1), row('x', 1)], [row('x', 1)])[0] == 0, 'khoá trùng cùng số thì gộp')
    check(compare(base, base, ['id'], ['got.7'])[0] == 2 and compare(base, base, ['ten'], ['got.1'])[0] == 2, 'gõ sai đường: mã 2, không phải "không đổi"')
    check(run(base, [row('k', .4)])[0] == 2, 'không hàng nào ghép được: mã 2')

    old, new = [row('x', .3), row('y', -.1), row('z', None)], [row('x', .4), row('y', .1), row('z', 9)]
    text = run(old, new, truth='truth')[1]
    check('trên 2 hàng ấy: sai số 0.4000 → 0.2500 · p90 0.5600 → 0.3700 · sai dấu 1 → 0 · gần hơn 2, xa hơn 0' in text, f'sai số chỉ trên hàng cả hai có số: {text}')
    check('đáp án tự đổi' not in text and 'đáp án tự đổi ở 1 hàng' in run(old, [row('x', .4, t=.6), *new[1:]], truth='truth')[1], 'đáp án dời theo bước vừa sửa phải báo')
    text = run([row('x', .1, g='a'), row('y', .1, g='b')], [row('x', .1, g='a'), row('y', .2, g='b')], by=['g'])[1]
    check('[a] got.1: 1 hàng cả hai lượt có số · đổi 0' in text and '[b] got.1: 1 hàng cả hai lượt có số · đổi 1' in text, f'nhóm: {text}')
    text = compare([{'id': 1, 's': 'đỏ'}, {'id': 2, 's': 'đỏ'}], [{'id': 1, 's': 'xanh'}, {'id': 2, 's': 'đỏ'}], ['id'], ['s'], noise=5)[1]
    check('đổi 1 ' in text[1] and any('đỏ → xanh' in t for t in text), f'giá trị chữ: khác là đổi, không theo mức nhiễu: {text}')
    text = run([row(str(i), 0) for i in range(5)], [row(str(i), i) for i in range(5)], show=2)[1]
    check(text.index('4: 0 → 4') < text.index('3: 0 → 3') and '… còn 2' in text and '1: 0' not in text, f'đổi nhiều in trước, phần còn lại đếm: {text}')

    with tempfile.TemporaryDirectory() as folder:
        paths = [os.path.join(folder, n) for n in ('a.jsonl', 'b.json')]
        with open(paths[0], 'w', encoding='utf-8') as f:
            f.write('\n'.join(json.dumps(r) for r in base) + '\n\n')
        with open(paths[1], 'w', encoding='utf-8') as f:
            json.dump({'done': {'rows': base}}, f)
        check(load(paths[0]) == load(paths[1], 'done.rows') == base, 'JSONL và mảng nằm trong object đọc ra cùng hàng')
        try:
            load(paths[1])
            check(False, 'object không có --rows phải báo')
        except ValueError as error:
            check('--rows' in str(error), f'lỗi nêu --rows: {error}')
    print('\n'.join('FAIL ' + f for f in fails) or 'selftest: xanh')
    return int(bool(fails))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('compare')
    p.add_argument('old')
    p.add_argument('new')
    split = lambda text: text.split(',')  # noqa: E731
    p.add_argument('--key', type=split, required=True, help='các đường nhận ra một hàng, cách nhau bằng dấu phẩy')
    p.add_argument('--value', action='append', required=True, help='đường của giá trị cần so; lặp lại được')
    p.add_argument('--truth', help='đường của đáp án')
    p.add_argument('--by', type=split, default=[], help='chia nhóm theo các đường này, lấy ở lượt cũ')
    p.add_argument('--rows', help='đường tới mảng hàng khi file là một object')
    p.add_argument('--noise', type=float, default=0.0, help='đổi không quá mức này thì đếm riêng, không tính là đổi')
    p.add_argument('--show', type=int, default=10)
    sub.add_parser('selftest')
    args = parser.parse_args(argv)
    if args.command == 'selftest':
        return selftest()
    try:
        old, new = load(args.old, args.rows), load(args.new, args.rows)
    except (OSError, ValueError) as error:
        print(error)
        return 2
    code, lines = compare(old, new, args.key, args.value, args.truth, args.by, args.noise, args.show)
    print('\n'.join(lines))
    return code


if __name__ == '__main__':
    sys.exit(main())
