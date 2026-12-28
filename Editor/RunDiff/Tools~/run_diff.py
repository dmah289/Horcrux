"""So hai lượt đo của cùng một tập hàng, ghép theo khoá: giá trị nào đổi, mất, có lại; có đáp án thì lượt nào gần hơn.
Tài liệu: docs/Editor/RunDiff.md.

  python run_diff.py compare <cũ> <mới> --key case,id --value got.1 [--value <đường>]... [--truth truth.1]
                             [--by group] [--rows rows] [--noise 0.02] [--show 10]
  python run_diff.py tree <cũ> <mới> [--show 10]
  python run_diff.py files <thư mục> <ra.jsonl> [--skip <đường>]...
  python run_diff.py records <file trong git>... --key id [--rows facts] [--from HEAD] [--to <commit>] [--value text]...
  python run_diff.py selftest

`compare`: <cũ>, <mới> là JSON (mảng object, hay object chứa mảng ở `--rows`) hoặc JSONL. Đường trong một hàng: `got.1` là
phần tử 1 của mảng `got`. `tree`: hai file JSON, JSONL dạng bất kỳ, hay hai thư mục ghép file theo tên; so mọi giá trị.
`files`: ghi mỗi file của thư mục một hàng {path, kind, bytes, sha256} cho `compare`, khi việc sửa thẳng trên thư mục đó.
`records`: file dữ liệu trong git giữa hai commit, hay giữa một commit và đĩa: bản ghi nào đổi (khoá nào), thêm, bớt, đếm tổng.
Thoát 0 khi không gì đổi, 1 khi có đổi, 2 khi không so được.
"""
import argparse
import collections
import concurrent.futures
import contextlib
import hashlib
import io
import json
import math
import os
import pathlib
import re
import statistics
import subprocess
import sys
import tempfile

MISSING = object()


def at(item, path):
    """Giá trị ở đường `a.b.1`; MISSING khi đường không có trong hàng."""
    for part in path.split('.'):
        if isinstance(item, list) and re.fullmatch(r'-?\d+', part) and -len(item) <= int(part) < len(item):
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


def read_tree(path):
    """Cây giá trị của một file JSON, JSONL. `1.0` đọc như `1`: hai thư viện ghi khác nhau, giá trị thì một."""
    def real(text):
        x = float(text)
        return int(x) if x.is_integer() else x
    try:
        with open(path, encoding='utf-8-sig') as f:
            return ([json.loads(line, parse_float=real) for line in f if line.strip()] if path.endswith('.jsonl')
                    else json.load(f, parse_float=real))
    except ValueError as error:
        raise ValueError(f'{path}: {error}') from error


def canon(x):
    """Chữ để so hai giá trị: thứ tự khoá không tính, `true` khác `1`, NaN bằng NaN."""
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def leaves(x):
    """Số giá trị của một cây; mảng, object rỗng là một giá trị."""
    return sum(map(leaves, x.values() if isinstance(x, dict) else x)) if isinstance(x, (dict, list)) and x else 1


def spelled(path, group=False):
    """Chữ của một đường. `group`: chỉ số mảng thành `[]`, khoá không phải một tên (`scope/a-b`, `2026-12`) là dữ liệu nên
    thành `{}`; không gộp thì một object dùng làm bảng tra ra mỗi khoá một nhóm."""
    return ''.join(('[]' if group else f'[{p}]') if isinstance(p, int)
                   else '{}' if group and not re.fullmatch(r'[^\W\d]\w*', p) else f'.{p}' for p in path)


def apart(a, b, path=()):
    """Mọi chỗ hai cây khác nhau: (loại, đường, lời). Mảng khác số phần tử thì đếm phần tử bớt, thêm, không so từng cặp: một
    phần tử chèn ở đầu làm mọi cặp sau nó khác nhau."""
    brief = lambda x: (lambda s: s if len(s) <= 80 else s[:77] + '...')(canon(x))  # noqa: E731
    if canon(a) == canon(b):
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in [*a, *(k for k in b if k not in a)]:
            if k not in b:
                yield 'mất', (*path, k), brief(a[k])
            elif k not in a:
                yield 'thêm', (*path, k), brief(b[k])
            else:
                yield from apart(a[k], b[k], (*path, k))
    elif isinstance(a, list) and isinstance(b, list):
        old, new = (collections.Counter(map(canon, side)) for side in (a, b))
        gone, extra = list((old - new).elements()), list((new - old).elements())
        if not gone and not extra:
            yield 'thứ tự', path, f'{len(a)} phần tử như cũ, đổi chỗ'
        elif len(a) == len(b):
            for i, (x, y) in enumerate(zip(a, b)):
                yield from apart(x, y, (*path, i))
        else:
            yield 'độ dài', path, (f'{len(a)} → {len(b)} phần tử, bớt {len(gone)}, thêm {len(extra)}'
                                   + ''.join(f' · {sign} {brief(json.loads(side[0]))}' for sign, side in (('bớt', gone), ('thêm', extra)) if side))
    else:
        yield 'đổi', path, f'{brief(a)} → {brief(b)}'


def paired(old, new):
    """{tên: (file cũ, file mới)}, None ở lượt không có file ấy. Hai thư mục ghép theo đường dẫn bên trong."""
    if not os.path.isdir(old):
        return {os.path.basename(new): (old, new)}
    found = [{os.path.relpath(os.path.join(folder, n), root).replace(os.sep, '/'): os.path.join(folder, n)
              for folder, _, names in os.walk(root) for n in names if n.endswith(('.json', '.jsonl'))} for root in (old, new)]
    return {name: (found[0].get(name), found[1].get(name)) for name in sorted({*found[0], *found[1]})}


def tree(old, new, show=10):
    """(mã, các dòng) khi so mọi giá trị của hai file hay hai thư mục."""
    try:
        files = paired(old, new)
        both = {n: tuple(map(read_tree, p)) for n, p in files.items() if all(p)}
    except (OSError, ValueError) as error:
        return 2, [str(error)]
    alone = [[n for n, p in files.items() if p[1 - side] is None] for side in (0, 1)]
    lines = [f'ghép {len(both)} file · chỉ lượt cũ có {len(alone[0])} · chỉ lượt mới có {len(alone[1])}']
    lines += [f'  chỉ {name}: ' + ' · '.join(names) for name, names in zip(('cũ', 'mới'), alone) if names]
    if not both:
        return 2, lines + ['không file nào ghép được']
    changed = bool(alone[0] or alone[1])
    for name, (a, b) in both.items():
        groups = collections.defaultdict(list)
        for kind, path, text in apart(a, b):
            groups[kind, spelled(path, group=True)].append((spelled(path), text))
        changed |= bool(groups)
        lines.append(f'{name}: {leaves(a)} giá trị · {sum(map(len, groups.values()))} chỗ khác')
        ranked = sorted(groups.items(), key=lambda g: -len(g[1]))
        lines += [f'  {kind:6} {shape or "(gốc)"} ×{len(held)}: ' + (f'{held[0][0]}: ' if shape != held[0][0] else '') + held[0][1]
                  for (kind, shape), held in ranked[:show]]
        lines += [f'  … còn {len(ranked) - show} nhóm'] if len(ranked) > show else []
    return int(changed), lines


def files(root, skip=()):
    """Mỗi file dưới `root` một hàng, theo thứ tự đường dẫn; `skip` là đường tính từ `root`, file hay cả thư mục."""
    skip = {os.path.normpath(s) for s in skip}
    inside = lambda folder, name: os.path.relpath(os.path.join(folder, name), root)  # noqa: E731
    found = []
    for folder, folders, names in os.walk(root):
        folders[:] = [d for d in folders if inside(folder, d) not in skip]
        found += [p for p in (inside(folder, n) for n in names) if p not in skip]

    def row(path):
        with open(os.path.join(root, path), 'rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
            return {'path': path.replace(os.sep, '/'), 'kind': os.path.splitext(path)[1].lower(), 'bytes': f.tell(), 'sha256': digest}
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        return list(pool.map(row, sorted(found)))


def version(path, rev=None):
    """Chữ của file ở commit `rev`, None: trên đĩa. File chưa có ở lượt ấy là '': mọi bản ghi của lượt kia là thêm hay bớt."""
    if rev is None:
        return pathlib.Path(path).read_text(encoding='utf-8-sig') if os.path.isfile(path) else ''
    folder, name = os.path.split(os.path.abspath(path))
    git = lambda *a: subprocess.run(['git', '-C', folder, *a], capture_output=True)  # noqa: E731
    if git('rev-parse', '--verify', '-q', rev + '^{commit}').returncode:
        raise ValueError(f'{rev}: không phải commit của repo chứa {path}')
    got = git('show', f'{rev}:./{name}')
    return got.stdout.decode('utf-8-sig') if not got.returncode else ''


def listed(text, path, inside, key):
    """{khoá: bản ghi} theo thứ tự trong file. `key` là `#`: khoá là số thứ tự, cho mảng mà bản ghi không mang id."""
    if not text:
        return {}
    rows = [json.loads(line) for line in text.splitlines() if line.strip()] if path.endswith('.jsonl') else json.loads(text)
    rows = at(rows, inside) if inside else rows
    if not isinstance(rows, list):
        raise ValueError(f'{path}: cần một mảng' + (f' ở `{inside}`' if inside else '; mảng nằm trong object thì thêm --rows'))
    keys = list(range(len(rows))) if key == '#' else [value(r, key) for r in rows]
    twice = [k for k, n in collections.Counter(map(canon, keys)).items() if n > 1 or k == 'null']
    if twice:
        raise ValueError(f'{path}: `{key}` thiếu hay trùng: {", ".join(twice[:3])}; không bản ghi nào mang id thì --key "#"')
    return dict(zip(keys, rows))


def records(paths, key, inside=None, old=None, new=None, values=(), show=None):
    """(mã, các dòng): mỗi file bản ghi nào đổi, thêm, bớt giữa hai lượt, rồi tổng của mọi file."""
    lines, total = [], collections.Counter()
    for path in paths:
        try:
            before, now = (listed(version(path, rev), path, inside, key) for rev in (old or 'HEAD', new))
        except ValueError as error:
            return 2, [str(error)]
        if not before and not now:
            return 2, [f'{path}: không lượt nào có bản ghi']
        both = [k for k in before if k in now]
        moved = [k for k in both if canon(before[k]) != canon(now[k])]
        extra, gone = [k for k in now if k not in before], [k for k in before if k not in now]
        turned = both != [k for k in now if k in before]
        total.update(đổi=len(moved), thêm=len(extra), bớt=len(gone), chỗ=turned)
        lines.append(f'{path}: {len(before)} → {len(now)} bản ghi · đổi {len(moved)} · thêm {len(extra)} · bớt {len(gone)}' + (' · đổi thứ tự' if turned else ''))
        told = []
        for k in moved:
            a, b = before[k], now[k]
            names = [n for n in dict.fromkeys([*a, *b]) if n not in a or n not in b or canon(a[n]) != canon(b[n])] if isinstance(a, dict) and isinstance(b, dict) else []
            told.append([f'  ~ {k}: {", ".join(names)}'] + [line for v in values if value(a, v) != value(b, v)
                                                            for line in (f'      {v}: {value(a, v)}', f'      {" " * len(v)}→ {value(b, v)}')])
        told += [[f'  {sign} {k}'] + [f'      {v}: {value(side[k], v)}' for v in values] for sign, ks, side in (('+', extra, now), ('-', gone, before)) for k in ks]
        lines += [line for one in told[:show] for line in one] + ([f'  … còn {len(told) - show}'] if show is not None and len(told) > show else [])
    lines.append(f'{len(paths)} file: đổi {total["đổi"]} · thêm {total["thêm"]} · bớt {total["bớt"]}')
    return int(any(total.values())), lines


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

        def two(a, b, **k):
            """(mã, chữ) của `tree` trên hai chuỗi JSON đã ghi ra file."""
            pair = [os.path.join(folder, n) for n in ('old.json', 'new.json')]
            for path, text in zip(pair, (a, b)):
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(text)
            code, lines = tree(*pair, **k)
            return code, '\n'.join(lines)
        code, text = two('{"a": 1.0, "b": [NaN, {}]}', '\ufeff{"b": [NaN, {}], "a": 1}')
        check(code == 0 and 'new.json: 3 giá trị · 0 chỗ khác' in text, f'cây: thứ tự khoá, 1.0 và 1, NaN, BOM không phải là đổi: {text}')
        check(two('{"a": 1}', '{"a": true}')[0] == 1, 'cây: 1 và true là hai giá trị')
        code, text = two('{"a": null, "c": {}}', '{"b": null, "c": []}')
        check(code == 1 and all(t in text for t in ('mất    .a ×1: null', 'thêm   .b ×1: null', 'đổi    .c ×1: {} → []')), f'cây: khoá mang null mất đi vẫn là mất: {text}')
        code, text = two('[{"x": 1}, {"x": 2}, {"x": 3}]', '[{"x": 1}, {"x": 5}, {"x": 6}]')
        check(code == 1 and '2 chỗ khác' in text and 'đổi    [].x ×2: [1].x: 2 → 5' in text, f'cây: gộp theo đường, ví dụ mang chỉ số thật: {text}')
        text = two('{"in/a-b": {"x": 1}, "2026": {"x": 1}}', '{"in/a-b": {"x": 2}, "2026": {"x": 2}}')[1]
        check('đổi    {}.x ×2: .in/a-b.x: 1 → 2' in text, f'cây: khoá là dữ liệu thì gộp một nhóm: {text}')
        code, text = two('{"r": [1, 2, 3]}', '{"r": [3, 1, 2]}')
        check(code == 1 and '1 chỗ khác' in text and 'thứ tự .r ×1: 3 phần tử như cũ, đổi chỗ' in text, f'cây: chỉ đổi chỗ thì nói đổi chỗ: {text}')
        code, text = two('[{"a": 1, "b": 2}, 3, 3]', '[9, {"b": 2, "a": 1}, 3, 3]')
        check(code == 1 and '1 chỗ khác' in text and 'độ dài (gốc) ×1: 3 → 4 phần tử, bớt 0, thêm 1 · thêm 9' in text, f'cây: chèn đầu mảng là một chỗ khác, không phải mọi cặp sau: {text}')
        text = two('{"a": 1, "r": [1, 1]}', '{"a": 2, "r": [2, 2]}', show=1)[1]
        check('[] ×2' in text and '.a ×1' not in text and '… còn 1 nhóm' in text, f'cây: nhóm nhiều chỗ in trước, phần còn lại đếm: {text}')
        code, text = two('{"a": 1}', '{"a": ')
        check(code == 2 and 'new.json' in text, f'cây: file hỏng thì thoát 2, nêu tên file: {text}')

        sides = [os.path.join(folder, n) for n in ('before', 'after')]
        for side, names in zip(sides, (('in/x.json', 'gone.jsonl'), ('in/x.json', 'log.txt'))):
            for n in names:
                os.makedirs(os.path.dirname(os.path.join(side, n)), exist_ok=True)
                with open(os.path.join(side, n), 'w', encoding='utf-8') as f:
                    f.write('[1]\n')
        code, lines = tree(*sides)
        check(code == 1 and lines[:2] == ['ghép 1 file · chỉ lượt cũ có 1 · chỉ lượt mới có 0', '  chỉ cũ: gone.jsonl'] and lines[2] == 'in/x.json: 1 giá trị · 0 chỗ khác',
              f'thư mục: ghép theo đường bên trong, file thiếu một bên là đổi: {lines}')
        os.makedirs(os.path.join(folder, 'none'))
        check(tree(sides[0], os.path.join(folder, 'none'))[0] == 2 and tree(sides[0], paths[1])[0] == 2, 'không file nào ghép được, file với thư mục: mã 2')

        kept = os.path.join(folder, 'kept')
        for n, data in (('a/x.PNG', b'\0\1'), ('a/y.txt', b'mot'), ('cache/z.txt', b'z'), ('a/skip.txt', b's')):
            os.makedirs(os.path.dirname(os.path.join(kept, n)), exist_ok=True)
            with open(os.path.join(kept, n), 'wb') as f:
                f.write(data)
        rows = files(kept, ['cache', 'a/skip.txt'])
        check(rows == [{'path': 'a/x.PNG', 'kind': '.png', 'bytes': 2, 'sha256': hashlib.sha256(b'\0\1').hexdigest()},
                       {'path': 'a/y.txt', 'kind': '.txt', 'bytes': 3, 'sha256': hashlib.sha256(b'mot').hexdigest()}], f'files: mỗi file một hàng, bỏ --skip: {rows}')
        with open(os.path.join(kept, 'a', 'y.txt'), 'wb') as f:
            f.write(b'hai')
        out = os.path.join(folder, 'now.jsonl')
        with contextlib.redirect_stdout(io.StringIO()):
            codes = [main(['files', kept, out]), main(['files', os.path.join(folder, 'none'), out + '2']), main(['files', kept, os.path.join(kept, 'in.jsonl')])]
        check(codes == [0, 2, 2] and not os.path.exists(out + '2') and not os.path.exists(os.path.join(kept, 'in.jsonl')),
              f'files: thư mục không có file nào, file ra nằm trong thư mục đang băm thì mã 2, không ghi: {codes}')
        code, lines = compare(rows, load(out), ['path'], ['sha256'], by=['kind'])
        check(code == 1 and lines[0] == 'ghép 2 hàng · chỉ lượt cũ có 0 · chỉ lượt mới có 2' and any(t.startswith('[.txt]') and 'đổi 1 ' in t for t in lines)
              and any(t.startswith('[.png]') and 'đổi 0 ' in t for t in lines), f'files rồi compare: byte đổi cùng cỡ vẫn thấy, đếm theo đuôi: {lines}')
        repo = os.path.join(folder, 'repo')
        data = os.path.join(repo, 'in', 'data.json')
        os.makedirs(os.path.dirname(data))
        git = lambda *a: subprocess.run(['git', '-C', repo, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], capture_output=True, check=True)  # noqa: E731

        def kept_as(*rows, path=data):
            with open(path, 'w', encoding='utf-8') as f:
                json.dump({'sets': [[], list(rows)]}, f)

        def told(*paths, key='id', inside='sets.-1', **k):
            code, lines = records(paths or (data,), key, inside, **k)
            return code, '\n'.join(lines)
        a, b, c = {'id': 'a', 't': 'một', 'n': None}, {'id': 'b', 't': 'hai'}, {'id': 'c', 't': 'ba'}
        git('init', '-q')
        kept_as(a, b, c)
        git('add', '.'), git('commit', '-qm', '1')
        check(told()[0] == 0 and told()[1].endswith('1 file: đổi 0 · thêm 0 · bớt 0'), f'records: không đổi thì mã 0: {told()}')
        kept_as(b, a, c)
        check(told()[0] == 1 and 'đổi 0 · thêm 0 · bớt 0 · đổi thứ tự' in told()[1], f'records: chỉ đổi chỗ thì nói đổi chỗ: {told()}')
        kept_as({'id': 'a', 't': 'mốt'}, b, {'id': 'd', 't': 'tư'})
        want = ['3 → 3 bản ghi · đổi 1 · thêm 1 · bớt 1', '  ~ a: t, n', '      t: một', '       → mốt', '  + d', '      t: tư', '  - c', '      t: ba', '1 file: đổi 1 · thêm 1 · bớt 1']
        code, text = told(values=['t'])
        check(code == 1 and text.split(': ', 1)[1].split('\n') == want, f'records: đĩa so với HEAD, khoá mang null mất đi vẫn là đổi: {text}')
        git('commit', '-qam', '2')
        kept_as(a)
        check(told(old='HEAD~1', new='HEAD', values=['t'])[1].split(': ', 1)[1].split('\n') == want, 'records: giữa hai commit, không đọc đĩa')
        text = told(old='HEAD~1', new='HEAD', show=1)[1]
        check('~ a' in text and '+ d' not in text and '… còn 2' in text, f'records: --show cắt thì đếm phần còn lại: {text}')
        text = told(key='#', old='HEAD~1', new='HEAD')[1]
        check('đổi 2 · thêm 0 · bớt 0' in text and '~ 0: t, n' in text and '~ 2: id, t' in text, f'records: khoá là số thứ tự: {text}')
        other = os.path.join(repo, 'in', 'other.json')
        kept_as(b, path=other)
        code, text = told(other, data, old='HEAD')
        check(code == 1 and 'other.json: 0 → 1 bản ghi' in text and text.endswith('2 file: đổi 1 · thêm 1 · bớt 2'), f'records: file mới là mọi bản ghi thêm, tổng cộng mọi file: {text}')
        check([told(old='khong-co')[0], told(os.path.join(repo, 'x.json'))[0], told(inside='sets.0')[0], told(inside=None)[0]] == [2] * 4, 'records: sai commit, sai tên file, mảng rỗng, không phải mảng: mã 2')
        for rows in ((b, b), (b, {'t': 'không id'})):
            kept_as(*rows)
            check(told()[0] == 2 and 'thiếu hay trùng' in told()[1], f'records: id trùng hay thiếu thì từ chối: {told()}')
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
    p = sub.add_parser('tree')
    p.add_argument('old')
    p.add_argument('new')
    p.add_argument('--show', type=int, default=10, help='số nhóm đường in ra mỗi file, nhiều chỗ khác nhất trước')
    p = sub.add_parser('files')
    p.add_argument('root')
    p.add_argument('out')
    p.add_argument('--skip', action='append', default=[], help='file hay thư mục không băm, tính từ thư mục gốc; lặp lại được')
    p = sub.add_parser('records')
    p.add_argument('files', nargs='+')
    p.add_argument('--key', required=True, help='đường của id trong một bản ghi; `#` là số thứ tự trong mảng')
    p.add_argument('--rows', help='đường tới mảng bản ghi khi file là một object, `-1` là phần tử cuối')
    p.add_argument('--from', dest='old', help='commit của lượt cũ, mặc định HEAD')
    p.add_argument('--to', dest='new', help='commit của lượt mới, bỏ trống là file trên đĩa')
    p.add_argument('--value', action='append', default=[], help='in cũ → mới của đường này ở mỗi bản ghi; lặp lại được')
    p.add_argument('--show', type=int, help='số bản ghi in ra mỗi file, bỏ trống là mọi bản ghi')
    sub.add_parser('selftest')
    args = parser.parse_args(argv)
    if args.command == 'selftest':
        return selftest()
    if args.command == 'records':
        code, lines = records(args.files, args.key, args.rows, args.old, args.new, args.value, args.show)
        print('\n'.join(lines))
        return code
    if args.command == 'files':
        if pathlib.Path(args.out).resolve().is_relative_to(pathlib.Path(args.root).resolve()):  # relpath ném lỗi khi khác ổ đĩa
            print(f'{args.out} nằm trong thư mục đang băm: lượt sau sẽ thấy nó là file mới; đặt ra ngoài')
            return 2
        rows = files(args.root, args.skip)
        if not rows:
            print(f'{args.root}: không có file nào')
            return 2
        with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
        print(f'{len(rows)} file · {sum(r["bytes"] for r in rows) / 1e6:.1f} MB → {args.out}')
        return 0
    if args.command == 'tree':
        code, lines = tree(args.old, args.new, args.show)
        print('\n'.join(lines))
        return code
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
