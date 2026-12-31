"""RAM của máy đi đâu khi cộng mọi tiến trình vẫn thiếu, và lệnh nào làm Windows rò bộ nhớ nhân.
Xem docs/Editor/MemoryAudit.md.

  memory_audit.py report [--top 8] [--tag <nhãn>]       RAM, commit, tiến trình, pool nhân theo nhãn; chỉ đọc
  memory_audit.py leak   [--runs 10] -- <lệnh>          chạy lệnh nhiều lần, nhãn pool nào tăng theo số lần chạy
  memory_audit.py repro                                 mở file qua thư mục nối trong AppData có còn rò không
  memory_audit.py scan   [<thư mục> ...]                môi trường Python, mục PATH nào chạy qua thư mục nối đó
  memory_audit.py selftest

Mã thoát: 0 sạch · 1 thấy rò hay thấy chỗ sẽ rò · 2 dùng sai, không kết luận được, hay lệnh được đo tự nó hỏng.
Chỉ Windows x64, chỉ thư viện chuẩn, không cần quyền quản trị.
"""
import argparse
import concurrent.futures
import contextlib
import ctypes
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time
import traceback

GIB, MIB, KIB = 1 << 30, 1 << 20, 1 << 10
POOL_TAGS, PROCESSES = 22, 5  # lớp của NtQuerySystemInformation
TAG_ROW = struct.Struct('<4sIIIQIIQ')  # SYSTEM_POOLTAG x64: nhãn, paged (cấp, trả, đệm, byte), non-paged (cấp, trả, byte)
POOL_ALARM = 2 * GIB  # máy đang tốt giữ dưới 1 GB pool non-paged
STEADY = 0.3  # số khối mỗi lần chạy của các vòng lệch nhau quá mức này thì không phải do lệnh
SMALL = 256  # byte mỗi lần chạy: dưới mức này thì một triệu lần chạy chưa mất 250 MB, in ra mà không tính là rò
FILES = 40  # số file `repro` mở qua mỗi đường, mỗi vòng


class Usage(Exception):
    """Dùng sai hay không kết luận được: in ra stderr, thoát 2."""


# ---------------------------------------------------------------- đọc số của Windows

def system_info(kind):
    """(bản chép vùng nhớ Windows điền, địa chỉ gốc của nó)."""
    size = 4 * MIB
    while True:
        buf, need = ctypes.create_string_buffer(size), ctypes.c_ulong()
        status = ctypes.windll.ntdll.NtQuerySystemInformation(kind, buf, size, ctypes.byref(need)) & 0xFFFFFFFF
        if status == 0:
            return buf.raw, ctypes.addressof(buf)
        if status != 0xC0000004:  # STATUS_INFO_LENGTH_MISMATCH: vùng nhớ nhỏ quá
            raise Usage(f'NtQuerySystemInformation({kind}) trả 0x{status:08X}')
        size *= 2


def parse_pool(raw):
    """{(nhãn, 'nonpaged' | 'paged'): (số khối đang sống, số byte)}. Bộ đếm là số 32 bit quay vòng: máy chạy lâu thì số lần
    cấp đã qua 2^32 mà số lần trả chưa, nên hiệu phải lấy theo modulo."""
    out = {}
    for i in range(struct.unpack_from('<I', raw, 0)[0]):
        tag, pa, pf, _, pb, na, nf, nb = TAG_ROW.unpack_from(raw, 8 + i * TAG_ROW.size)
        name = tag.decode('latin1').rstrip('\0 ')
        for kind, allocs, frees, used in (('paged', pa, pf, pb), ('nonpaged', na, nf, nb)):
            if allocs:
                out[name, kind] = ((allocs - frees) & 0xFFFFFFFF, used)
    return out


def pool():
    return parse_pool(system_info(POOL_TAGS)[0])


def processes():
    """{pid: (tên, byte private)}."""
    raw, base = system_info(PROCESSES)
    at, out = 0, {}
    while True:
        step, = struct.unpack_from('<I', raw, at)
        length, pointer = struct.unpack_from('<H6xQ', raw, at + 56)  # tên: con trỏ tuyệt đối vào chính vùng nhớ đã nhận
        pid, = struct.unpack_from('<Q', raw, at + 80)
        private, = struct.unpack_from('<Q', raw, at + 200)
        name = raw[pointer - base:pointer - base + length].decode('utf-16-le', 'replace') if pointer else 'System'
        out[pid] = (name, private)
        if not step:
            return out
        at += step


class PerformanceInfo(ctypes.Structure):
    _fields_ = [('size', ctypes.c_ulong)] + [(name, ctypes.c_size_t) for name in (
        'commit', 'commit_limit', 'commit_peak', 'physical', 'available', 'cache', 'kernel', 'paged', 'nonpaged',
        'page')] + [(name, ctypes.c_ulong) for name in ('handles', 'processes', 'threads')]


def memory():
    """Số byte: commit, commit_limit, physical, available, paged, nonpaged."""
    info = PerformanceInfo(size=ctypes.sizeof(PerformanceInfo))
    if not ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(info), info.size):
        raise Usage('GetPerformanceInfo không trả số')
    return {k: getattr(info, k) * info.page for k in ('commit', 'commit_limit', 'physical', 'available', 'paged', 'nonpaged')}


def redirected():
    """Thư mục thật mà AppData của tiến trình này trỏ tới khi app đóng gói (MSIX) mở nó, '' khi là AppData thường. Tạo thử một
    thư mục vì chỉ thứ ghi mới bị chuyển hướng."""
    probe = os.path.join(os.environ['APPDATA'], f'memory-audit-{os.getpid()}')
    os.mkdir(probe)
    try:
        real = os.path.realpath(probe)
        return '' if os.path.normcase(real) == os.path.normcase(probe) else os.path.dirname(real)
    finally:
        os.rmdir(probe)


def where_run(moved):
    import winreg
    version = sys.getwindowsversion()
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows NT\CurrentVersion') as key:
        revision = winreg.QueryValueEx(key, 'UBR')[0]
    return (f'Windows {version.major}.{version.build}.{revision} · '
            + (f'tiến trình bị app chuyển hướng AppData → {moved}' if moved else 'tiến trình thường, AppData không bị chuyển hướng'))


# ---------------------------------------------------------------- report

def account(mem, private):
    """Chia commit của máy: tiến trình, hai pool nhân, phần còn lại (driver, vùng nhớ dùng chung)."""
    return {'tiến trình': private, 'pool non-paged': mem['nonpaged'], 'pool paged': mem['paged'],
            'còn lại': mem['commit'] - private - mem['nonpaged'] - mem['paged']}


def cmd_report(args):
    mem, table, tags = memory(), processes(), pool()
    if args.tag:
        rows = [(kind, *tags[name, kind]) for name, kind in tags if name == args.tag]
        for kind, live, used in rows:
            print(f'{args.tag} {kind}: {live:,} khối, {used / MIB:.1f} MB')
        if not rows:
            raise Usage(f'không có nhãn {args.tag}; nhãn phân biệt hoa thường')
        return 0
    uptime = ctypes.windll.kernel32.GetTickCount64
    uptime.restype = ctypes.c_ulonglong
    print(f'máy bật {uptime() / 3.6e6:.1f} giờ · RAM trống {mem["available"] / GIB:.1f} / {mem["physical"] / GIB:.1f} GB · '
          f'commit {mem["commit"] / GIB:.1f} / {mem["commit_limit"] / GIB:.1f} GB')
    shares = account(mem, sum(private for _, private in table.values()))
    print('commit chia ra: ' + ' · '.join(f'{name} {size / GIB:.2f} GB' for name, size in shares.items()))
    groups = {}
    for name, private in table.values():
        count, total = groups.get(name, (0, 0))
        groups[name] = (count + 1, total + private)
    print('\ntiến trình (private, gộp theo tên):')
    for name, (count, total) in sorted(groups.items(), key=lambda kv: -kv[1][1])[:args.top]:
        print(f'  {total / GIB:7.2f} GB  {name} ×{count}')
    print('\npool nhân theo nhãn:')
    for (name, kind), (live, used) in sorted(tags.items(), key=lambda kv: -kv[1][1])[:args.top]:
        print(f'  {used / MIB:9.1f} MB  {live:>12,} khối  {name:<4}  {kind}')
    if mem['nonpaged'] < POOL_ALARM:
        print(f'\npool non-paged {mem["nonpaged"] / GIB:.2f} GB, dưới mức báo {POOL_ALARM / GIB:.0f} GB: RAM thiếu thì tìm ở phần lớn nhất của commit')
        return 0
    name = max((k for k in tags if k[1] == 'nonpaged'), key=lambda k: tags[k][1])[0]
    print(f'\nRÒ: pool non-paged {mem["nonpaged"] / GIB:.1f} GB, nhiều nhất nhãn {name}. Không tiến trình nào giữ phần này; '
          'tìm lệnh gây ra bằng `leak`, phần đã mất chỉ khởi động lại máy mới trả')
    return 1


# ---------------------------------------------------------------- leak

def verdict(rounds, held):
    """({nhãn rò: số khối mỗi lần chạy}, {nhãn chưa rõ: số khối mỗi lần chạy}), từ nhiều vòng đo. `rounds`: [(số lần chạy, {nhãn:
    khối tăng ở lượt đối chứng}, {nhãn: khối tăng lúc chạy})]; `held`: {nhãn: khối còn lại sau khi chờ}. Rò là đủ bốn điều, trên
    số đã trừ lượt đối chứng: mỗi lần chạy thêm chừng một khối trở lên, đều giữa các vòng dù số lần chạy khác nhau, lớn hơn phần
    tự tăng của máy, và không trả lại sau khi chờ. Chưa rõ là vòng nào cũng tăng và không trả lại, nhưng máy đang tự tăng cùng
    nhãn đó hay số không đều: có thể có rò nằm dưới nhiễu."""
    found, unsure = {}, {}
    for tag in set().union(*(run for _, _, run in rounds)):
        raw = [run.get(tag, 0) / n for n, _, run in rounds]
        net = [(run.get(tag, 0) - calm.get(tag, 0)) / n for n, calm, run in rounds]
        if min(raw) < 0.8 or held.get(tag, 0) < 0.8 * sum(run.get(tag, 0) for _, _, run in rounds):
            continue
        steady = max(net) - min(net) <= STEADY * max(net)
        above = all(own >= 0.5 * whole for own, whole in zip(net, raw))
        if min(net) >= 0.8 and steady and above:
            found[tag] = sum(rate * n for rate, (n, _, _) in zip(net, rounds)) / sum(n for n, _, _ in rounds)
        else:
            unsure[tag] = sum(raw) / len(raw)
    return found, unsure


def growth(before, after):
    return {k: live - before.get(k, (0, 0))[0] for k, (live, _) in after.items() if live != before.get(k, (0, 0))[0]}


def run_times(command, n):
    began = time.perf_counter()
    for _ in range(n):
        try:
            done = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        except OSError as error:
            raise Usage(f'không chạy được {command[0]}: {error}') from None
        if done.returncode:
            tail = done.stderr.decode('utf-8', 'replace').strip().splitlines()[-1:] or ['(không in gì ra stderr)']
            raise Usage(f'lệnh tự nó hỏng nên không đo: thoát mã {done.returncode}, {tail[0]}')
    return time.perf_counter() - began


def cmd_leak(args):
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command or args.runs < 1:
        raise Usage('leak cần `-- <lệnh>` và --runs từ 1')
    command = [shutil.which(command[0]) or command[0], *command[1:]]
    print(where_run(redirected()))
    print(f'đo lệnh: {subprocess.list2cmdline(command)}')
    each = run_times(command, 1)  # lượt nháp: file, DLL vào cache rồi mới đo
    print(f'đo chừng {4 * args.runs * each + sum(min(n * args.runs * each, 5) for n in (1, 2, 1)) + 3:.0f} giây')
    first, rounds = pool(), []
    for n in (args.runs, 2 * args.runs, args.runs):
        rest = min(n * each, 5.0)
        start = pool()
        time.sleep(rest)
        calm = pool()
        took = run_times(command, n)
        rounds.append((n, {k: v * took / rest for k, v in growth(start, calm).items()}, growth(calm, pool())))
    time.sleep(3)
    last = pool()
    found, unsure = verdict(rounds, growth(first, last))
    runs, red = sum(n for n, _, _ in rounds), False

    def size_of(tag, rate):
        live, used = last[tag]
        return rate * used / max(live, 1)

    for tag, rate in sorted(found.items(), key=lambda kv: -kv[1]):
        size = size_of(tag, rate)
        red |= size >= SMALL
        print(f'{"RÒ " if size >= SMALL else "nhỏ"} {tag[0]:<4} {tag[1]:<8} {rate:8.1f} khối, {size / KIB:7.1f} KB mỗi lần chạy · '
              f'10.000 lần chạy mất {size * 10000 / MIB:,.0f} MB')
    hidden = sorted(((size_of(tag, rate), tag[0]) for tag, rate in unsure.items()), reverse=True)
    hidden = ', '.join(f'{name} {size / KIB:.1f} KB' for size, name in hidden if size >= SMALL)
    if hidden:
        print(f'?   máy đang tự tăng các nhãn này; lệnh có rò ở đó thì nhiều nhất từng này mỗi lần chạy: {hidden}')
    if hidden and not red:
        raise Usage('chưa kết luận được: dừng việc khác của máy hay tăng --runs rồi đo lại')
    print(f'{"có rò" if red else "sạch"}: đo trên {runs} lần chạy')
    return 1 if red else 0


# ---------------------------------------------------------------- repro

def leak_zones(env):
    """[(thư mục, các thư mục con không tính)]: nơi một thư mục nối làm rò. App chuyển hướng AppData trừ `Local\\Temp`."""
    local = env.get('LOCALAPPDATA', '')
    return [(p, skip) for p, skip in ((env.get('APPDATA', ''), ()), (local, (os.path.join(local, 'Temp'),))) if p]


@contextlib.contextmanager
def junction(where, target):
    import _winapi
    path = os.path.join(where, f'memory-audit-{os.getpid()}')
    _winapi.CreateJunction(target, path)
    try:
        yield path
    finally:
        os.rmdir(path)  # gỡ thư mục nối, không chạm đích


def cmd_repro(_):
    moved = redirected()
    print(where_run(moved))
    names = [f'{i}.txt' for i in range(FILES)]

    def opened(base):
        """{nhãn: khối tăng} sau khi mở mọi file một lần qua đường `base`."""
        before = pool()
        for name in names:
            with open(os.path.join(base, name), 'rb') as handle:
                handle.read()
        return growth(before, pool())

    leaks, noisy = [], []
    with tempfile.TemporaryDirectory(prefix='memory-audit-') as real:
        for name in names:
            with open(os.path.join(real, name), 'w', encoding='utf-8') as handle:
                handle.write(name)
        opened(real)
        for label, where in (('AppData\\Roaming', os.environ['APPDATA']), ('AppData\\Local', os.environ['LOCALAPPDATA']),
                             ('AppData\\Local\\Temp', tempfile.gettempdir()), ('thư mục người dùng', os.path.expanduser('~'))):
            with junction(where, real) as path:
                first = pool()
                rounds = [(FILES, opened(real), opened(path)) for _ in range(5)]
                found, unsure = verdict(rounds, growth(first, pool()))
            leaks += [label] if found else []
            noisy += [label] if unsure and not found else []
            print(f'  {"RÒ  " if found else "?   " if unsure else "sạch"}  thư mục nối ở {label:<20}'
                  + ''.join(f' {rate:.1f} khối {tag[0]} mỗi lần mở' for tag, rate in found.items()))
    if leaks:
        print('còn rò: giữ cách né')
        return 1
    if noisy:
        raise Usage(f'chưa kết luận được vì máy đang bận ({", ".join(noisy)}): dừng việc khác rồi chạy lại')
    if not moved:
        raise Usage('chưa kết luận được gì: AppData của tiến trình này không bị chuyển hướng, chạy lại từ trong app cần kiểm')
    print('hết rò ở bản này: gỡ cách né và bài học kèm nó')
    return 0


# ---------------------------------------------------------------- scan

def is_link(path):
    """Thư mục nối hay symlink."""
    try:
        return os.lstat(path).st_reparse_tag in (stat.IO_REPARSE_TAG_MOUNT_POINT, stat.IO_REPARSE_TAG_SYMLINK)
    except (OSError, ValueError):
        return False


def inside(path, folder):
    path, folder = (os.path.normcase(os.path.abspath(p)).rstrip('\\') for p in (path, folder))
    return path == folder or path.startswith(folder + '\\')


def leaky_link(path, zones, hops=16):
    """Thư mục nối đầu tiên nằm trong vùng rò trên đường đi của `path`, theo cả đích của các thư mục nối ngoài vùng; '' khi
    không có."""
    at, chain = os.path.abspath(path), []
    while os.path.dirname(at) != at:
        chain.append(at)
        at = os.path.dirname(at)
    for part in reversed(chain):
        if not is_link(part):
            continue
        if any(inside(part, zone) and not any(inside(part, s) for s in skip) for zone, skip in zones):
            return part
        target = os.path.join(os.path.dirname(part), os.readlink(part).removeprefix('\\\\?\\'))
        return leaky_link(os.path.join(target, os.path.relpath(path, part)), zones, hops - 1) if hops else ''
    return ''


def list_folder(folder):
    """(thư mục con thật, file pyvenv.cfg) ngay trong một thư mục; không đi vào `.git` và thư mục nối."""
    dirs, found = [], []
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return dirs, found
    for entry in entries:
        with contextlib.suppress(OSError):  # một mục hỏng không làm mất các mục còn lại
            if entry.name == 'pyvenv.cfg' and entry.is_file():
                found.append(entry.path)
            elif entry.name != '.git' and entry.is_dir(follow_symlinks=False) \
                    and entry.stat(follow_symlinks=False).st_reparse_tag != stat.IO_REPARSE_TAG_MOUNT_POINT:
                dirs.append(entry.path)
    return dirs, found


def walk(roots):
    """(số thư mục đã xem, các file pyvenv.cfg). Đi hết độ sâu: môi trường của một model hay nằm sâu hơn năm, sáu tầng."""
    seen, configs, level = 0, [], [os.path.abspath(r) for r in roots]
    with concurrent.futures.ThreadPoolExecutor(8) as crew:
        while level:
            seen += len(level)
            below = []
            for dirs, found in crew.map(list_folder, level):
                below += dirs
                configs += found
            level = below
    return seen, sorted(set(configs))


def interpreters(config):
    """Các đường dẫn tới Python gốc của một môi trường: dòng `home`, và đường ghi cứng trong python.exe mồi của uv, thứ thắng
    `home` khi hai bên khác nhau."""
    out = []
    with open(config, encoding='utf-8', errors='replace') as handle:
        out += [value.strip() for key, _, value in (line.partition('=') for line in handle) if key.strip().lower() == 'home']
    starter = os.path.join(os.path.dirname(config), 'Scripts', 'python.exe')
    with contextlib.suppress(OSError), open(starter, 'rb') as handle:
        out += [m.decode('utf-8', 'replace') for m in re.findall(rb'[A-Za-z]:\\[^\0-\x1f<>"|?*]{1,400}?\\pythonw?\.exe', handle.read(4 * MIB))]
    return out


def scan(roots, path_dirs, zones):
    """([(loại, chỗ, thư mục nối)], số thư mục đã xem, số môi trường, các chỗ không đọc được)."""
    seen, configs = walk(roots)
    hits, unread = [], []

    def look(kind, where, paths):
        try:
            link = next(filter(None, (leaky_link(p, zones) for p in paths())), '')
        except OSError as error:
            unread.append(f'{where}: {error}')
        else:
            hits.extend([(kind, where, link)] if link else [])

    for config in configs:
        look('môi trường Python', os.path.dirname(config), lambda: [config, *interpreters(config)])
    for folder in filter(None, dict.fromkeys(path_dirs)):
        look('PATH', folder, lambda: [folder])
    return hits, seen, len(configs), unread


def cmd_scan(args):
    roots = args.roots or [os.getcwd(), *(zone for zone, _ in leak_zones(os.environ))]
    for root in roots:
        if not os.path.isdir(root):
            raise Usage(f'không thấy thư mục {root}')
    hits, seen, count, unread = scan(roots, os.environ.get('PATH', '').split(os.pathsep), leak_zones(os.environ))
    for kind, where, link in hits:
        print(f'SẼ RÒ  {kind}: {where}\n         qua {link} → {os.path.realpath(link)}')
    for where in unread:
        print(f'?       không đọc được {where}')
    print(f'{len(hits)} chỗ đi qua thư mục nối trong AppData · đã xem {seen:,} thư mục, {count} môi trường Python')
    return 1 if hits else 2 if unread else 0


# ---------------------------------------------------------------- selftest

def cmd_selftest(_):
    done = []

    def check(name, ok):
        done.append(bool(ok))
        if not ok:
            print(f'FAIL {name}')

    rows = [(b'NtFC', 0, 0, 0, 0, 10, 4, 6 * 340), (b'Wrap', 0, 0, 0, 0, 5, 0xFFFFFFFE, 7 * 16), (b'Pg  ', 9, 2, 0, 700, 0, 0, 0)]
    got = parse_pool(struct.pack('<I4x', len(rows)) + b''.join(TAG_ROW.pack(*row) for row in rows))
    check('pool: khối đang sống là cấp trừ trả', got['NtFC', 'nonpaged'] == (6, 2040))
    check('pool: bộ đếm 32 bit quay vòng', got['Wrap', 'nonpaged'] == (7, 112))
    check('pool: nhãn có dấu cách, chỉ ghi loại có cấp', got['Pg', 'paged'] == (7, 700) and ('Pg', 'nonpaged') not in got)

    tag = ('T', 'nonpaged')

    def judged(runs, calm=(0, 0, 0), held=None):
        """'rò', 'chưa rõ' hay 'sạch', kèm số khối mỗi lần chạy khi rò."""
        rounds = [(n, {tag: c}, {tag: r}) for n, c, r in zip((10, 20, 10), calm, runs)]
        found, unsure = verdict(rounds, {tag: sum(runs) if held is None else held})
        return ('rò', found[tag]) if found else ('chưa rõ' if unsure else 'sạch', 0)

    check('rò: tăng đúng theo số lần chạy', judged((2180, 4360, 2180)) == ('rò', 218.0))
    check('rò: đúng một khối mỗi lần', judged((10, 20, 10)) == ('rò', 1.0))
    check('rò: máy tự tăng cùng nhãn thì trừ phần đó', judged((1100, 2200, 1100), calm=(300, 600, 300)) == ('rò', 80.0))
    check('chưa rõ: máy tự tăng nhiều hơn lệnh', judged((1100, 2200, 1100), calm=(800, 1500, 700))[0] == 'chưa rõ')
    check('chưa rõ: máy tự tăng, lệnh không góp gì', judged((800, 1600, 800), calm=(800, 1600, 800))[0] == 'chưa rõ')
    check('chưa rõ: tăng theo vòng, không theo số lần chạy', judged((300, 300, 300))[0] == 'chưa rõ')
    check('sạch: dưới một khối mỗi lần', judged((7, 14, 7))[0] == 'sạch')
    check('sạch: trả lại sau khi chờ', judged((2180, 4360, 2180), held=40)[0] == 'sạch')
    check('sạch: chỉ tăng ở một vòng', verdict([(10, {}, {tag: 50}), (20, {}, {}), (10, {}, {})], {tag: 50}) == ({}, {}))
    check('commit chia đủ, không mất phần nào', sum(account({'commit': 100, 'nonpaged': 30, 'paged': 5}, 40).values()) == 100)

    with tempfile.TemporaryDirectory(prefix='memory-audit-') as top:
        import _winapi
        roaming, local, work = (os.path.join(top, n) for n in ('Roaming', 'Local', 'work'))
        zones = leak_zones({'APPDATA': roaming, 'LOCALAPPDATA': local})
        links = {}
        for name, folder in (('roaming', roaming), ('local', local), ('temp', os.path.join(local, 'Temp')), ('out', work)):
            os.makedirs(os.path.join(folder, 'py-3.1.2'))
            links[name] = os.path.join(folder, 'py-3.1')
            _winapi.CreateJunction(os.path.join(folder, 'py-3.1.2'), links[name])
        links['chain'] = os.path.join(work, 'chain')
        _winapi.CreateJunction(links['roaming'], links['chain'])
        real = os.path.join(roaming, 'py-3.1.2')
        deep = os.path.join(work, *'abcdefgh')
        os.makedirs(os.path.join(work, 'odd', 'pyvenv.cfg'))
        for name, home in {**links, 'real': real, 'starter': real}.items():
            os.makedirs(os.path.join(deep, name, 'Scripts'))
            with open(os.path.join(deep, name, 'pyvenv.cfg'), 'w', encoding='utf-8') as handle:
                handle.write(f'version = 3.1\nhome = {home}\n')
        with open(os.path.join(deep, 'starter', 'Scripts', 'python.exe'), 'wb') as handle:
            handle.write(b'MZ\0' + os.path.join(links['roaming'], 'python.exe').encode() + b'<?xml')
        hits, _, count, unread = scan([work], [links['local'], real, ''], zones)
        check('scan: đủ môi trường nằm sâu, không đi vào thư mục nối, bỏ thư mục trùng tên pyvenv.cfg', (count, unread) == (7, []))
        check('scan: đúng môi trường qua thư mục nối trong Roaming, Local, kể cả nối tiếp từ ngoài vào; sửa tay `home` mà '
              'python.exe còn đường cũ vẫn bắt',
              {os.path.basename(w) for k, w, _ in hits if k != 'PATH'} == {'roaming', 'local', 'chain', 'starter'})
        check('scan: mục PATH qua thư mục nối, bỏ mục trống', [w for k, w, _ in hits if k == 'PATH'] == [links['local']])
        check('scan: nêu đúng thư mục nối', all(link in (links['roaming'], links['local']) for _, _, link in hits))
        check('thư mục tên bắt đầu giống vùng rò không tính', not inside(roaming + '2', roaming))
        for link in links.values():
            os.rmdir(link)
        check('gỡ thư mục nối, đích còn nguyên', os.path.isdir(real))

    name, private = processes()[os.getpid()]
    check('tiến trình: tên và private của chính nó', name.lower().startswith('py') and MIB < private < 4 * GIB)
    mem = memory()
    check('máy: số có nghĩa', 0 < mem['available'] < mem['physical'] and mem['nonpaged'] < mem['commit'] <= mem['commit_limit'])
    check('máy: tổng pool theo nhãn khớp cỡ pool của máy',
          0.3 < sum(used for (_, kind), (_, used) in pool().items() if kind == 'nonpaged') / mem['nonpaged'] < 1.5)
    print(f'selftest {sum(done)}/{len(done)}')
    return 0 if all(done) else 1


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='name', required=True)
    sub = commands.add_parser('report', help='RAM của máy đi đâu')
    sub.add_argument('--top', type=int, default=8)
    sub.add_argument('--tag', help='chỉ in số khối, số MB của một nhãn')
    sub.set_defaults(handler=cmd_report)
    sub = commands.add_parser('leak', help='lệnh này có làm Windows rò bộ nhớ nhân không')
    sub.add_argument('--runs', type=int, default=10, help='số lần chạy của vòng đầu; ba vòng là 1, 2, 1 lần số này')
    sub.add_argument('command', nargs=argparse.REMAINDER, help='-- rồi lệnh cần đo')
    sub.set_defaults(handler=cmd_leak)
    commands.add_parser('repro', help='mở file qua thư mục nối trong AppData có còn rò không').set_defaults(handler=cmd_repro)
    sub = commands.add_parser('scan', help='môi trường Python, mục PATH nào đi qua thư mục nối đó')
    sub.add_argument('roots', nargs='*', help='mặc định: thư mục hiện tại và hai thư mục AppData')
    sub.set_defaults(handler=cmd_scan)
    commands.add_parser('selftest').set_defaults(handler=cmd_selftest)
    args = parser.parse_args()
    if os.name != 'nt' or ctypes.sizeof(ctypes.c_void_p) != 8:
        print('chỉ chạy trên Windows x64', file=sys.stderr)
        return 2
    try:
        return args.handler(args)
    except Usage as error:
        print(error, file=sys.stderr)
        return 2
    except Exception:  # noqa: BLE001 — Python tự thoát 1 khi hỏng, trùng mã "thấy rò"
        traceback.print_exc()
        return 2


if __name__ == '__main__':
    sys.exit(main())
