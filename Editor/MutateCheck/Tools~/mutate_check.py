"""Đối chứng cho phép kiểm: bỏ từng bước của code trên bản sao, chạy lệnh kiểm, mong đỏ.

  python mutate_check.py run --root <thư mục> --cases <cases.json> [--timeout <giây>] [--sealed [--allow <tên>]...]
                            -- <lệnh kiểm>...
      Chạy lệnh trên một bản sao nguyên vẹn của <thư mục> (phải xanh), rồi mỗi ca trên một bản sao mới: thay đúng một
      đoạn `old` bằng `new` trong `file`, chạy lại lệnh. {root} trong lệnh = bản sao, {python} = Python đang chạy tool;
      lệnh chạy với thư mục hiện tại là bản sao. Thoát 0: mọi ca đỏ · 1: có ca xanh · 2: dữ liệu ca
      hỏng hoặc bản nguyên vẹn đã đỏ.
      --sealed: lệnh chạy với PATH chỉ thư mục Python (cộng thư mục của từng chương trình --allow) và proxy HTTP(S)
      trỏ vào cổng chết, để bản đột biến bỏ mất chốt chặn không gọi được dịch vụ ngoài trên máy.
  python mutate_check.py selftest

cases.json: [{"name": "...", "file": "<đường dẫn trong thư mục>", "old": "<đoạn có đúng một lần>", "new": "..."}]
"""
import argparse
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


def cmd_run(args):
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        print('LỖI | thiếu lệnh kiểm sau --')
        return 2
    env = None
    if args.allow and not args.sealed:
        print('LỖI | --allow chỉ đi cùng --sealed')
        return 2
    if args.sealed:
        env, error = sealed_env(args.allow)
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
    code, report = run_cases(os.path.abspath(args.root), cases, command, args.timeout, env)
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

    failed = [label for label, ok in checks if not ok]
    for label in failed:
        print(f'HỎNG: {label}')
    print(f'selftest: {"OK" if not failed else "HỎNG"} ({len(checks) - len(failed)}/{len(checks)} phép kiểm)')
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='cmd', required=True)
    run = commands.add_parser('run', help='bỏ từng bước trên bản sao, chạy lệnh kiểm, mong đỏ')
    run.add_argument('--root', required=True, help='thư mục chép ra bản sao; file của ca tính từ đây')
    run.add_argument('--cases', required=True, help='file JSON danh sách ca')
    run.add_argument('--timeout', type=float, default=300, help='giây mỗi lần chạy lệnh; quá giờ tính là đỏ')
    run.add_argument('--sealed', action='store_true',
                     help='PATH chỉ thư mục Python, proxy HTTP(S) chết: lệnh kiểm không gọi được dịch vụ ngoài')
    run.add_argument('--allow', action='append', default=[], metavar='TÊN',
                     help='với --sealed: thêm thư mục của chương trình này vào PATH (vd git); lặp được')
    run.add_argument('command', nargs=argparse.REMAINDER, help='-- rồi lệnh kiểm; {root}, {python} được thay')
    run.set_defaults(handler=cmd_run)
    commands.add_parser('selftest').set_defaults(handler=cmd_selftest)
    args = parser.parse_args()
    sys.exit(args.handler(args))


if __name__ == '__main__':
    main()
