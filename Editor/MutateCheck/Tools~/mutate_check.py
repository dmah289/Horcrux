"""Đối chứng cho phép kiểm: bỏ từng bước của code trên bản sao, chạy lệnh kiểm, mong đỏ.

  python mutate_check.py run --root <thư mục> --cases <cases.json> [--timeout <giây>] [--sealed [--allow <tên>]...]
                            -- <lệnh kiểm>...
      Chạy lệnh trên một bản sao nguyên vẹn của <thư mục> (phải xanh), rồi mỗi ca trên một bản sao mới: thay đúng một
      đoạn `old` bằng `new` trong `file`, chạy lại lệnh. {root} trong lệnh = bản sao, {python} = Python đang chạy tool;
      lệnh chạy với thư mục hiện tại là bản sao. Thoát 0: mọi ca đỏ · 1: có ca xanh · 2: dữ liệu ca
      hỏng hoặc bản nguyên vẹn đã đỏ.
      --sealed: lệnh chạy với PATH chỉ thư mục Python (cộng thư mục của từng chương trình --allow) và proxy HTTP(S)
      trỏ vào cổng chết, để bản đột biến bỏ mất chốt chặn không gọi được dịch vụ ngoài trên máy.
  python mutate_check.py revert --root <repo> [--base HEAD] [--file <f>]... [--only <tên>]... [--emit <cases.json>]
                               [--timeout] [--sealed [--allow <tên>]...] -- <lệnh kiểm>...
      Phép kiểm đỏ-trước của một đợt sửa: mỗi hàm Python đã đổi so với --base thành một ca trả hàm đó về bản cũ;
      lệnh kiểm phải đỏ ở mọi ca. Ca xanh: bản sửa chưa có ca kiểm nào bắt, hoặc hàm chỉ đổi cách viết.
  python mutate_check.py selftest

cases.json: [{"name": "...", "file": "<đường dẫn trong thư mục>", "old": "<đoạn có đúng một lần>", "new": "..."}]
"""
import argparse
import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

CASE_KEYS = ('name', 'file', 'old', 'new')
COPY_IGNORE = shutil.ignore_patterns('.git', '__pycache__', '*.meta')
DEAD_PROXY = 'http://127.0.0.1:9'  # cổng discard: kết nối bị từ chối ngay, không chờ hết giờ


def sealed_env(allow=()):
    """Môi trường bịt: PATH chỉ thư mục Python đang chạy tool và thư mục của từng chương trình `allow` (tìm trên PATH
    của máy); proxy HTTP(S) chết. Trả (env, lỗi); lỗi khác None khi một chương trình `allow` không có trên máy."""
    folders = [os.path.dirname(sys.executable)]
    for name in allow:
        found = shutil.which(name)
        if found is None:
            return None, f'--allow {name}: không thấy trên PATH của máy'
        folders.append(os.path.dirname(found))
    env = dict(os.environ)
    env['PATH'] = os.pathsep.join(dict.fromkeys(folders))
    # Windows: tên biến không phân hoa thường, hai bản cùng tên trong một env là trùng khoá
    names = ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY') + (() if os.name == 'nt' else ('http_proxy', 'https_proxy', 'all_proxy'))
    for key in list(env):
        if key.upper() in ('NO_PROXY', 'HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY'):
            del env[key]
    env.update({name: DEAD_PROXY for name in names})
    return env, None


def case_errors(root, cases):
    """Soát cả file ca trước khi chạy; trả danh sách lỗi, rỗng là hợp lệ."""
    if not isinstance(cases, list) or not cases:
        return ['cases phải là danh sách ca không rỗng']
    errors, names = [], set()
    for number, case in enumerate(cases, 1):
        where = f'ca {number}'
        if not isinstance(case, dict):
            errors.append(f'{where}: không phải object')
            continue
        missing = [key for key in CASE_KEYS if not isinstance(case.get(key), str)]
        if missing:
            errors.append(f'{where}: thiếu hoặc không phải chuỗi: {", ".join(missing)}')
            continue
        where = f'ca {number} "{case["name"]}"'
        if case['name'] in names:
            errors.append(f'{where}: tên trùng')
        names.add(case['name'])
        if case['old'] == case['new']:
            errors.append(f'{where}: old trùng new, không đổi gì')
        path = os.path.realpath(os.path.join(root, case['file']))
        if os.path.isabs(case['file']) or os.path.commonpath([path, os.path.realpath(root)]) != os.path.realpath(root):
            errors.append(f'{where}: file phải là đường dẫn tương đối nằm trong --root: {case["file"]}')
            continue
        if not os.path.isfile(path):
            errors.append(f'{where}: không thấy file {case["file"]}')
            continue
        try:
            count = read_text(path).count(case['old'])
        except UnicodeDecodeError:
            errors.append(f'{where}: {case["file"]} không đọc được bằng UTF-8')
            continue
        if count != 1:
            errors.append(f'{where}: old xuất hiện {count} lần trong {case["file"]}, cần đúng 1')
    return errors


def read_text(path):
    """CRLF đọc thành LF, để `old` nhiều dòng khớp cả file Windows; bản sao ghi lại bằng LF."""
    with open(path, encoding='utf-8') as handle:
        return handle.read()


def write_text(path, text):
    with open(path, 'w', encoding='utf-8', newline='') as handle:
        handle.write(text)


def run_command(command, copy_root, timeout, env=None):
    """Trả (đỏ?, dòng cuối của output); quá giờ tính là đỏ, có ghi rõ. Có `env` thì chương trình đầu của lệnh cũng
    tìm trên PATH của nó: Windows tìm chương trình theo PATH của tiến trình cha, không theo `env`."""
    argv = [part.replace('{root}', copy_root).replace('{python}', sys.executable) for part in command]
    if env is not None:
        found = shutil.which(argv[0], path=env['PATH'])
        if found is None:
            raise FileNotFoundError(f'{argv[0]} không có trên PATH bịt')
        argv[0] = found
    try:
        result = subprocess.run(argv, cwd=copy_root, capture_output=True, text=True, encoding='utf-8',
                                errors='replace', timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return True, f'quá giờ {timeout} s'
    lines = (result.stdout + result.stderr).strip().splitlines()
    return result.returncode != 0, lines[-1].strip() if lines else f'mã thoát {result.returncode}'


def run_cases(root, cases, command, timeout, env=None):
    """Trả (mã thoát, các dòng báo cáo); không bao giờ sửa thư mục gốc. `env`: môi trường của lệnh kiểm (`sealed_env`)."""
    errors = case_errors(root, cases)
    if errors:
        return 2, [f'LỖI | {error}' for error in errors]
    with tempfile.TemporaryDirectory(prefix='mutate_check_', ignore_cleanup_errors=True) as temp:
        # a fresh copy per case: no mutation or bytecode cache of one case can leak into the next
        def fresh_copy(label):
            copy_root = os.path.join(temp, label)
            shutil.copytree(root, copy_root, ignore=COPY_IGNORE)
            return copy_root

        try:
            red, last = run_command(command, fresh_copy('intact'), timeout, env)
        except OSError as error:
            return 2, [f'LỖI | không chạy được lệnh kiểm: {error}']
        if red:
            return 2, [f'NGUYÊN VẸN ĐÃ ĐỎ | {last}']
        report, green = [], 0
        for number, case in enumerate(cases, 1):
            copy_root = fresh_copy(f'case{number}')
            path = os.path.join(copy_root, case['file'])
            write_text(path, read_text(path).replace(case['old'], case['new'], 1))
            red, last = run_command(command, copy_root, timeout, env)
            green += not red
            report.append(f'{"ĐỎ" if red else "XANH (ca này không bắt được bước bị bỏ)"} | {case["name"]} | {last}')
        report.append(f'đỏ {len(cases) - green}/{len(cases)}')
        return (1 if green else 0), report


def py_units(source):
    """Hàm cấp module và method của class cấp module → (tên, đoạn nguồn từ decorator đầu tới dòng cuối, ast.dump)."""
    lines = source.split('\n')
    units = {}

    def add(node, name):
        start = min([d.lineno for d in node.decorator_list] + [node.lineno])
        units[name] = ('\n'.join(lines[start - 1:node.end_lineno]), ast.dump(node))

    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            add(node, node.name)
        elif isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    add(item, f'{node.name}.{item.name}')
    return units


def is_test_name(name):
    leaf = name.rsplit('.', 1)[-1].lstrip('_')
    return leaf == 'main' or 'selftest' in leaf or leaf.startswith('test')


def revert_cases(root, base, files=()):
    """Mỗi hàm Python đổi so với `base` (khác cây cú pháp, không chỉ khác chú thích, khoảng trắng) thành một ca: thay bản
    hiện tại bằng bản ở `base`. Bỏ qua file test và hàm selftest, test, main: chúng là phép kiểm, không phải thứ được kiểm.
    Trả (ca, ghi chú); ghi chú kể hàm mới, hàm có đoạn nguồn không duy nhất, file không đọc được ở `base`."""
    def git(*argv):
        return subprocess.run(['git', '-C', root, *argv], capture_output=True, text=True, encoding='utf-8')

    listed = git('diff', '--name-only', '--no-renames', '--relative', base, '--', '*.py')
    if listed.returncode != 0:
        return None, [f'git diff {base}: {listed.stderr.strip()}']
    changed = [p for p in listed.stdout.splitlines() if p and os.path.isfile(os.path.join(root, p))]
    if files:
        wanted = {os.path.normpath(f) for f in files}
        changed = [p for p in changed if os.path.normpath(p) in wanted]
    cases, notes = [], []
    for rel in changed:
        name = os.path.basename(rel)
        if name.endswith('_test.py') or name.startswith('test_'):
            continue
        shown = git('show', f'{base}:./{rel}')
        if shown.returncode != 0:
            notes.append(f'{rel}: không có ở {base} (file mới), không có bản cũ để trả về')
            continue
        new_text = read_text(os.path.join(root, rel))
        try:
            old_units, new_units = py_units(shown.stdout.replace('\r\n', '\n')), py_units(new_text)
        except SyntaxError as error:
            notes.append(f'{rel}: không parse được: {error}')
            continue
        for unit, (segment, tree) in new_units.items():
            if is_test_name(unit):
                continue
            if unit not in old_units:
                notes.append(f'{rel}:{unit}: hàm mới, không có bản cũ để trả về')
            elif old_units[unit][1] != tree:
                if new_text.count(segment) != 1:
                    notes.append(f'{rel}:{unit}: đoạn nguồn không duy nhất trong file, bỏ qua')
                    continue
                cases.append({'name': f'{rel}:{unit}', 'file': rel, 'old': segment, 'new': old_units[unit][0]})
    return cases, notes


def pick_cases(cases, only):
    """Lọc ca theo tên đúng; tên không có trả lỗi, để gõ nhầm không thành 'đỏ 0/0'."""
    if not only:
        return cases, None
    missing = [name for name in only if name not in {case.get('name') for case in cases if isinstance(case, dict)}]
    if missing:
        return None, f'--only không có ca: {", ".join(missing)}'
    return [case for case in cases if case.get('name') in only], None


def command_and_env(args):
    """Trả (lệnh, env, lỗi) chung cho run và revert."""
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        return None, None, 'thiếu lệnh kiểm sau --'
    if args.allow and not args.sealed:
        return None, None, '--allow chỉ đi cùng --sealed'
    env = None
    if args.sealed:
        env, error = sealed_env(args.allow)
        if error:
            return None, None, error
    return command, env, None


def cmd_run(args):
    command, env, error = command_and_env(args)
    if error:
        print(f'LỖI | {error}')
        return 2
    try:
        # utf-8-sig: files saved by Notepad or PowerShell start with a BOM
        with open(args.cases, encoding='utf-8-sig') as handle:
            cases = json.load(handle)
    except (OSError, ValueError) as error:
        print(f'LỖI | không đọc được file ca {args.cases}: {error}')
        return 2
    cases, error = pick_cases(cases, args.only)
    if error:
        print(f'LỖI | {error}')
        return 2
    code, report = run_cases(os.path.abspath(args.root), cases, command, args.timeout, env)
    print('\n'.join(report))
    return code


def cmd_revert(args):
    root = os.path.abspath(args.root)
    cases, notes = revert_cases(root, args.base, args.file)
    for note in notes:
        print(f'GHI CHÚ | {note}')
    if cases is None:
        return 2
    cases, error = pick_cases(cases, args.only)
    if error:
        print(f'LỖI | {error}')
        return 2
    if args.emit:
        with open(args.emit, 'w', encoding='utf-8') as handle:
            json.dump(cases, handle, ensure_ascii=False, indent=1)
        print(f'{len(cases)} ca → {args.emit}')
        return 0
    if not cases:
        print(f'LỖI | không hàm nào đổi so với {args.base}')
        return 2
    command, env, error = command_and_env(args)
    if error:
        print(f'LỖI | {error}')
        return 2
    code, report = run_cases(root, cases, command, args.timeout, env)
    print('\n'.join(report))
    return code


SAMPLE = '''def add(a, b):
    return a + b


def clamp(x):
    return max(0, x)


if __name__ == '__main__':
    assert add(2, 3) == 5
    assert clamp(-1) == 0
    print('ok')
'''

PROBE = '''import shutil, subprocess, sys, urllib.request
found = shutil.which('fakeprov')
if found:
    subprocess.run([found])
print(urllib.request.getproxies().get('https', ''))
sys.exit(0)
'''


REVERT_BASE = '''def double(f):
    return lambda x: f(x) * 2


def twice(x):
    return x


def selftest_x():
    pass


def clamp(x):
    return x


def neg(x):
    return -x


def add(a, b):
    return a + b


class Box:
    def area(self, w, h):
        return w


if __name__ == '__main__':
    print('ok')
'''

# sửa clamp, Box.area và decorator của twice (có ca kiểm), neg chỉ đổi cách viết (không ca nào bắt được), add chỉ thêm chú thích
# (cùng cây cú pháp: không thành ca), mul là hàm mới; selftest_x là phép kiểm, không thành ca
REVERT_FIXED = '''def double(f):
    return lambda x: f(x) * 2


@double
def twice(x):
    return x


def clamp(x):
    return max(0, x)


def neg(x):
    return 0 - x


def add(a, b):
    # cộng
    return a + b


def mul(a, b):
    return a * b


class Box:
    def area(self, w, h):
        return w * h


def selftest_x():
    assert clamp(-1) == 0
    assert Box().area(2, 3) == 6
    assert twice(3) == 6


if __name__ == '__main__':
    selftest_x()
    print('ok')
'''


def selftest_revert(check):
    """revert trên một repo git tạm: hàm sửa có ca kiểm thì đỏ, hàm đổi cách viết thì xanh, hàm mới chỉ vào ghi chú."""
    with tempfile.TemporaryDirectory() as temp:
        def git(*argv):
            subprocess.run(['git', '-C', temp, '-c', 'user.name=t', '-c', 'user.email=t@t', *argv],
                           capture_output=True, check=True)
        write_text(os.path.join(temp, 'calc.py'), REVERT_BASE)
        write_text(os.path.join(temp, 'calc_test.py'), 'def f():\n    return 1\n')
        git('init', '-q')
        git('add', '.')
        git('commit', '-q', '-m', 'base')
        write_text(os.path.join(temp, 'calc.py'), REVERT_FIXED)
        write_text(os.path.join(temp, 'calc_test.py'), 'def f():\n    return 2\n')
        cases, notes = revert_cases(temp, 'HEAD')
        names = sorted(case['name'] for case in cases)
        check('revert: hàm sửa thành ca, chú thích, selftest, file test thì không',
              names == ['calc.py:Box.area', 'calc.py:clamp', 'calc.py:neg', 'calc.py:twice'])
        check('revert: hàm mới vào ghi chú', any('calc.py:mul' in note for note in notes))
        check('tên hàm kiểm: selftest ở giữa tên, test_ ở đầu, main; không bắt chữ test giữa tên khác',
              all(map(is_test_name, ['cmd_selftest', 'Box.test_x', '_selftest_dupes', 'main']))
              and not any(map(is_test_name, ['attest', 'latest', 'domain'])))
        command = ['{python}', '-X', 'utf8', '-I', '{root}/calc.py']
        code, report = run_cases(temp, cases, command, 30)
        verdict = {line.split(' | ')[1]: line.startswith('ĐỎ') for line in report[:-1]}
        check('revert: bản sửa có ca kiểm → đỏ, chỉ đổi cách viết → xanh, thoát 1',
              code == 1 and verdict == {'calc.py:Box.area': True, 'calc.py:clamp': True, 'calc.py:neg': False,
                                         'calc.py:twice': True})
        picked, error = pick_cases(cases, ['calc.py:clamp'])
        check('--only chọn đúng ca', error is None and [case['name'] for case in picked] == ['calc.py:clamp'])
        check('--only tên không có → lỗi', pick_cases(cases, ['calc.py:khong'])[1] is not None)
        check('revert --file lọc file', revert_cases(temp, 'HEAD', ['khac.py'])[0] == [])
        ran = subprocess.run([sys.executable, '-X', 'utf8', '-I', os.path.abspath(__file__), 'revert', '--root', temp,
                              '--only', 'calc.py:clamp', '--', *command], capture_output=True, text=True, encoding='utf-8')
        check('CLI revert --only: đỏ 1/1, thoát 0', ran.returncode == 0 and ran.stdout.strip().endswith('đỏ 1/1'))
        ran = subprocess.run([sys.executable, '-X', 'utf8', '-I', os.path.abspath(__file__), 'revert', '--root', temp,
                              '--base', 'khong-co-commit', '--', *command], capture_output=True, text=True, encoding='utf-8')
        check('CLI revert base không có → thoát 2, báo lỗi git', ran.returncode == 2 and 'git diff' in ran.stdout)


def tree_digest(root):
    digest = hashlib.sha256()
    for folder, dirs, files in sorted(os.walk(root)):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(folder, name)
            digest.update(os.path.relpath(path, root).encode())
            with open(path, 'rb') as handle:
                digest.update(handle.read())
    return digest.hexdigest()


def cmd_selftest(_):
    checks = []

    def check(label, ok):
        checks.append((label, ok))

    command = ['{python}', '-X', 'utf8', '-I', '{root}/calc.py']
    with tempfile.TemporaryDirectory() as temp:
        root = os.path.join(temp, 'src')
        os.makedirs(root)
        write_text(os.path.join(root, 'calc.py'), SAMPLE)
        with open(os.path.join(root, 'latin.txt'), 'wb') as handle:
            handle.write(b'caf\xe9')
        with open(os.path.join(temp, 'outside.py'), 'w', encoding='utf-8') as handle:
            handle.write('x = 1\n')
        with open(os.path.join(root, 'crlf.py'), 'wb') as handle:
            handle.write(b'a = 1\r\nb = 2\r\nassert a + b == 3\r\n')
        before = tree_digest(root)

        def case(name, old, new, file='calc.py'):
            return {'name': name, 'file': file, 'old': old, 'new': new}

        code, report = run_cases(root, [case('bỏ cộng', 'return a + b', 'return a')], command, 30)
        check('bước có kiểm → đỏ, thoát 0', code == 0 and report[0].startswith('ĐỎ'))

        # a broken first case then an uncovered one: green on the second proves cases don't see each other
        code, report = run_cases(root, [case('bỏ cộng', 'return a + b', 'return a'),
                                        case('đổi chữ in', "print('ok')", "print('ko')")], command, 30)
        check('ca không bắt được → xanh, thoát 1', code == 1 and report[1].startswith('XANH'))
        check('ca sau không thấy đột biến của ca trước', report[0].startswith('ĐỎ') and report[-1] == 'đỏ 1/2')

        code, report = run_cases(root, [case('hai dòng CRLF', 'a = 1\nb = 2', 'a = 1\nb = 5', file='crlf.py')],
                                 ['{python}', '-X', 'utf8', '-I', '{root}/crlf.py'], 30)
        check('old nhiều dòng khớp file CRLF', code == 0 and report[0].startswith('ĐỎ'))

        code, report = run_cases(root, [case('a', 'return a + b', 'return a')], ['khong-co-lenh-nay-xyz'], 30)
        check('lệnh kiểm không chạy được → thoát 2', code == 2 and report[0].startswith('LỖI'))

        code, report = run_cases(root, [case('treo', 'return max(0, x)', 'while True: pass')], command, 2)
        check('quá giờ → đỏ có ghi', code == 0 and 'quá giờ' in report[0])

        check('gốc không đổi sau các lần chạy', tree_digest(root) == before)

        bad = [
            ('old không có', [case('a', 'không có', 'x')]),
            ('old hai lần', [case('a', 'return', 'x')]),
            ('tên trùng', [case('a', 'return a + b', 'x'), case('a', 'return max(0, x)', 'y')]),
            ('thiếu khoá', [{'name': 'a', 'file': 'calc.py', 'old': 'return a + b'}]),
            ('không thấy file', [case('a', 'x', 'y', file='khong.py')]),
            ('old trùng new', [case('a', 'return a + b', 'return a + b')]),
            ('danh sách rỗng', []),
            ('ca không phải object', ['calc.py']),
            ('đường dẫn tuyệt đối', [case('a', 'return a + b', 'x', file=os.path.join(root, 'calc.py'))]),
            ('đường dẫn ra ngoài gốc', [case('a', 'x', 'y', file='../outside.py')]),
            ('file không phải UTF-8', [case('a', 'x', 'y', file='latin.txt')]),
        ]
        for label, cases in bad:
            code, report = run_cases(root, cases, command, 30)
            check(f'dữ liệu hỏng: {label} → thoát 2', code == 2 and report[0].startswith('LỖI'))

        write_text(os.path.join(root, 'calc.py'), SAMPLE.replace('return a + b', 'return a - b'))
        code, report = run_cases(root, [case('bỏ trừ', 'return a - b', 'return a')], command, 30)
        check('bản nguyên vẹn đã đỏ → thoát 2', code == 2 and report[0].startswith('NGUYÊN VẸN ĐÃ ĐỎ'))
        write_text(os.path.join(root, 'calc.py'), SAMPLE)

        cases_path = os.path.join(temp, 'cases.json')
        with open(cases_path, 'w', encoding='utf-8-sig') as handle:
            json.dump([case('bỏ kẹp', 'return max(0, x)', 'return x')], handle, ensure_ascii=False)

        def cli(*tail, env=None):
            return subprocess.run([sys.executable, '-X', 'utf8', '-I', os.path.abspath(__file__), 'run', '--root', root,
                                   *tail], capture_output=True, text=True, encoding='utf-8', env=env)
        ran = cli('--cases', cases_path, '--', *command)
        check('lệnh run qua CLI, file ca có BOM', ran.returncode == 0 and ran.stdout.strip().endswith('đỏ 1/1'))
        check('CLI thiếu lệnh kiểm → thoát 2', cli('--cases', cases_path).returncode == 2)
        check('CLI file ca hỏng → thoát 2', cli('--cases', os.path.join(root, 'latin.txt'), '--', *command).returncode == 2)

        # --sealed: một "dịch vụ ngoài" giả nằm trên PATH của máy; probe gọi nó nếu tìm thấy, rồi in proxy https nó thấy
        bin_dir, marker = os.path.join(temp, 'bin'), os.path.join(temp, 'called.txt')
        os.makedirs(bin_dir)
        if os.name == 'nt':
            write_text(os.path.join(bin_dir, 'fakeprov.bat'), f'@echo x> "{marker}"\r\n')
        else:
            write_text(os.path.join(bin_dir, 'fakeprov'), f"#!/bin/sh\necho x > '{marker}'\n")
            os.chmod(os.path.join(bin_dir, 'fakeprov'), 0o755)
        write_text(os.path.join(root, 'probe.py'), PROBE)
        probe = ['{python}', '-X', 'utf8', '-I', '{root}/probe.py']
        probe_cases = os.path.join(temp, 'probe.json')
        with open(probe_cases, 'w', encoding='utf-8') as handle:
            json.dump([case('thoát đỏ', 'sys.exit(0)', 'sys.exit(1)', file='probe.py')], handle)
        machine = dict(os.environ, PATH=bin_dir + os.pathsep + os.environ.get('PATH', ''))
        ran = cli('--cases', probe_cases, '--', *probe, env=machine)
        check('đối chứng: không --sealed, lệnh kiểm gọi được chương trình trên PATH máy',
              ran.returncode == 0 and os.path.exists(marker))
        if os.path.exists(marker):
            os.remove(marker)
        ran = cli('--sealed', '--cases', probe_cases, '--', *probe, env=machine)
        check('--sealed: chương trình ngoài thư mục Python không gọi được', ran.returncode == 0 and not os.path.exists(marker))
        red, last = run_command(probe, root, 30, sealed_env()[0])
        check('--sealed: proxy https là cổng chết', not red and last == DEAD_PROXY)
        saved_path = os.environ.get('PATH', '')
        os.environ['PATH'] = machine['PATH']
        try:
            env, error = sealed_env(['fakeprov'])
            red, last = run_command(probe, root, 30, env)
            check('--allow đưa thư mục chương trình vào PATH bịt', error is None and os.path.exists(marker))
            check('--allow chương trình không có → lỗi', sealed_env(['khong-co-lenh-nay-xyz'])[1] is not None)
            # chương trình có trên PATH máy (Windows tìm .exe theo PATH của tiến trình cha) mà ngoài PATH bịt
            outside = 'git' if shutil.which('git') else 'fakeprov'
            code, report = run_cases(root, [case('a', 'return a + b', 'return a')], [outside, '--version'], 30,
                                     sealed_env()[0])
            check('--sealed: lệnh kiểm có trên PATH máy, ngoài PATH bịt → thoát 2', code == 2 and report[0].startswith('LỖI'))
        finally:
            os.environ['PATH'] = saved_path
        ran = cli('--allow', 'git', '--cases', cases_path, '--', *command)
        check('CLI --allow thiếu --sealed → thoát 2', ran.returncode == 2)

    if shutil.which('git'):
        selftest_revert(check)
    else:
        print('bỏ qua revert: máy không có git')
    failed = [label for label, ok in checks if not ok]
    for label in failed:
        print(f'HỎNG: {label}')
    print(f'selftest: {"OK" if not failed else "HỎNG"} ({len(checks) - len(failed)}/{len(checks)} phép kiểm)')
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='cmd', required=True)
    run = commands.add_parser('run', help='bỏ từng bước trên bản sao, chạy lệnh kiểm, mong đỏ')
    revert = commands.add_parser('revert', help='mỗi hàm Python đã sửa so với --base trả về bản cũ trên bản sao, '
                                               'chạy lệnh kiểm, mong đỏ: ca kiểm của bản sửa đỏ trên code chưa sửa')
    run.add_argument('--cases', required=True, help='file JSON danh sách ca')
    revert.add_argument('--base', default='HEAD', help='commit giữ bản chưa sửa; mặc định HEAD')
    revert.add_argument('--file', action='append', default=[], help='chỉ file này (tính từ --root); lặp được')
    revert.add_argument('--emit', help='ghi ca ra file JSON cho lệnh run, không chạy')
    for sub in (run, revert):
        sub.add_argument('--root', required=True, help='thư mục chép ra bản sao; file của ca tính từ đây')
        sub.add_argument('--only', action='append', default=[], metavar='TÊN', help='chỉ ca tên này; lặp được')
        sub.add_argument('--timeout', type=float, default=300, help='giây mỗi lần chạy lệnh; quá giờ tính là đỏ')
        sub.add_argument('--sealed', action='store_true',
                         help='PATH chỉ thư mục Python, proxy HTTP(S) chết: lệnh kiểm không gọi được dịch vụ ngoài')
        sub.add_argument('--allow', action='append', default=[], metavar='TÊN',
                         help='với --sealed: thêm thư mục của chương trình này vào PATH (vd git); lặp được')
        sub.add_argument('command', nargs=argparse.REMAINDER, help='-- rồi lệnh kiểm; {root}, {python} được thay')
    run.set_defaults(handler=cmd_run)
    revert.set_defaults(handler=cmd_revert)
    commands.add_parser('selftest').set_defaults(handler=cmd_selftest)
    args = parser.parse_args()
    sys.exit(args.handler(args))


if __name__ == '__main__':
    main()
