"""Đối chứng cho phép kiểm: bỏ từng bước của code trên bản sao, chạy lệnh kiểm, mong đỏ.

  python mutate_check.py run --root <thư mục> --cases <cases.json> [--timeout <giây>] [--sealed [--allow <tên>]...]
                            [--show <regex>] [--workers <n>] -- <lệnh kiểm>...
      Chạy lệnh trên bản nguyên vẹn của <thư mục> (phải xanh), rồi mỗi ca mượn một bản sao trong hồ tối đa --workers
      bản sao (slot0..): thay đúng một đoạn `old` bằng `new` trong `file`, chạy lại lệnh với PYTHONDONTWRITEBYTECODE=1,
      khôi phục nguyên byte và dọn file phát sinh. {root} trong lệnh = bản sao, {python} = Python đang chạy tool;
      lệnh chạy với thư mục hiện tại là bản sao. Thoát 0: mọi ca đỏ · 1: có ca xanh · 2: dữ liệu ca
      hỏng hoặc bản nguyên vẹn đã đỏ.
      --sealed: lệnh chạy với PATH chỉ thư mục Python (cộng thư mục của từng chương trình --allow) và proxy HTTP(S)
      trỏ vào cổng chết, để bản đột biến bỏ mất chốt chặn không gọi được dịch vụ ngoài trên máy.
      Cột lý do: dòng cuối của stdout, kèm dòng cuối của stderr khi có; ca đỏ mà stderr có traceback không phải của
      `assert` thì mở bằng `ném lỗi`, đếm riêng ở dòng tổng. --show: thay bằng các dòng output khớp regex (dòng báo lỗi).
      --workers: số ca chạy cùng lúc (mặc định theo số nhân và RAM trống, trần 4), mỗi ca vẫn một bản sao riêng, thứ tự in không đổi.
  python mutate_check.py revert --root <repo> [--base HEAD] [--file <f>]... [--only <tên>]... [--emit <cases.json>]
                               [--timeout] [--sealed [--allow <tên>]...] [--show <regex>] [--workers <n>]
                               -- <lệnh kiểm>...
      Phép kiểm đỏ-trước của một đợt sửa: mỗi hàm Python đã đổi so với --base thành một ca trả hàm đó về bản cũ;
      lệnh kiểm phải đỏ ở mọi ca. Ca xanh: bản sửa chưa có ca kiểm nào bắt, hoặc hàm chỉ đổi cách viết.
  python mutate_check.py effect --root <thư mục> --cases <cases.json> [--only <tên>]... [--timeout] [--workers <n>]
                               [--sealed [--allow <tên>]...] -- <lệnh đo>...
      Hỏi về bước, không hỏi về phép kiểm: lệnh đo in mỗi vật thật một dòng ra stdout; mỗi ca bỏ một bước rồi đo lại, báo
      dòng nào đổi, số cũ → số mới. Thoát 0: bước nào bỏ cũng đổi số · 1: có bước bỏ đi không đổi dòng nào · 2: lệnh đo
      hỏng, không in gì, hay hai lượt trên bản nguyên vẹn đã khác nhau.
  python mutate_check.py selftest

cases.json: [{"name": "...", "file": "<đường dẫn trong thư mục>", "old": "<đoạn có đúng một lần>", "new": "..."}]
"""
import argparse
import ast
import contextlib
import glob
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from itertools import zip_longest

CASE_KEYS = ('name', 'file', 'old', 'new')
COPY_IGNORE = shutil.ignore_patterns('.git', '__pycache__', '*.meta', '.venv', 'venv', 'node_modules',
                                     'models', '*.part', '.agent-state', 'Library', 'Temp')
DEAD_PROXY = 'http://127.0.0.1:9'  # cổng discard: kết nối bị từ chối ngay, không chờ hết giờ
INTACT_TAIL = 40  # số dòng cuối mỗi luồng in ra khi bản nguyên vẹn đỏ: lượt đỏ chập chờn chạy lại có thể xanh, mất bằng chứng
SHOW_LIMIT = 5  # số dòng khớp --show, hay dòng đổi của `effect`, in cho một ca; phần còn lại thành số đếm, để ca đỏ cả loạt không tràn báo cáo
CRASHED = 'ném lỗi · '  # đầu lý do của ca đỏ mà lệnh kiểm chết giữa chừng: phép kiểm sau chỗ đó không chạy
# hỏi về bước trước, không bảo viết lại ca: ca xanh hay là bước thừa
GREEN = 'XANH (bước này còn cần không? chạy lệnh `effect` trên dữ liệu thật, gồm cả đầu vào nó canh: không số nào đổi → xoá bước lẫn ca; có đổi → vật đó là ca còn thiếu)'
COPIES = 'mutate_check_'  # đầu tên thư mục giữ bản sao của một lượt
OWNER = 'owner'  # dấu chủ trong thư mục đó: có chữ mà không ai giữ khoá là lượt đã chết


def git_shell(git):
    """[thư mục giữ `sh` của Git cho Windows], rỗng khi `git` không phải bản đó. `git clone` tự gọi `sh`: thiếu nó trên
    PATH thì git sập 0xC0000005 mà stderr trống. Thư mục này chỉ có `bash`, `sh`, `git`."""
    folder = os.path.dirname(git)
    near = [os.path.join(up, 'bin') for up in (os.path.dirname(folder), os.path.dirname(os.path.dirname(folder)))]
    return [path for path in near if os.path.isfile(os.path.join(path, 'sh.exe'))][:1]


def sealed_env(allow=()):
    """Môi trường bịt: PATH chỉ thư mục Python đang chạy tool và thư mục của từng chương trình `allow` (tìm trên PATH
    của máy), `git` kèm `sh` của nó; proxy HTTP(S) chết. Trả (env, lỗi); lỗi khác None khi một chương trình `allow`
    không có trên máy."""
    folders = [os.path.dirname(sys.executable)]
    for name in allow:
        found = shutil.which(name)
        if found is None:
            return None, f'--allow {name}: không thấy trên PATH của máy'
        folders.append(os.path.dirname(found))
        if os.path.basename(found).lower() == 'git.exe':
            folders += git_shell(found)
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


def reason_of(stdout, stderr, returncode, show=None):
    """Lý do của một lượt chạy. Mặc định: dòng cuối của stdout, kèm dòng cuối của stderr khi có. Hai luồng đọc riêng:
    phép kiểm báo lỗi ở stdout còn chương trình nó gọi ghi cảnh báo ra stderr, nối hai luồng rồi lấy một dòng cuối thì
    mọi ca mang cùng dòng cảnh báo đó; exception không ai bắt thì chỉ có ở stderr. `show` (regex đã compile): các dòng
    khớp, stdout trước."""
    out, err = stdout.strip().splitlines(), stderr.strip().splitlines()
    parts = [out[-1].strip()] if out else []
    if err:
        parts.append(('stderr: ' if out else '') + err[-1].strip())
    last = ' · '.join(parts) or f'mã thoát {returncode}'
    if show is None:
        return last
    hits = [line.strip() for line in out + err if show.search(line)]
    if not hits:
        return f'không dòng nào khớp --show · {last}'
    more = len(hits) - SHOW_LIMIT
    return ' ¦ '.join(hits[:SHOW_LIMIT]) + (f' ¦ (+{more} dòng khớp)' if more > 0 else '')


def crashed(stderr):
    """Lệnh kiểm chết vì exception; `AssertionError` là phép kiểm viết bằng `assert` tự báo, không tính."""
    return 'Traceback (most recent call last):' in stderr and not re.search(r'^AssertionError\b', stderr, re.M)


def is_reparse(path):
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return os.path.islink(path) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)


def unlink_reparse(path):
    with contextlib.suppress(OSError):
        try:
            os.rmdir(path)
        except OSError:
            os.unlink(path)


def remove_tree(path):
    """Xoá cây tạm kể cả file chỉ đọc trên Windows; gặp junction hay symlink thì gỡ liên kết, không đi vào đích."""
    if not os.path.lexists(path):
        return
    if is_reparse(path):
        unlink_reparse(path)
        return
    for dirpath, dirnames, _ in os.walk(path):
        kept = []
        for name in dirnames:
            sub = os.path.join(dirpath, name)
            if is_reparse(sub):
                unlink_reparse(sub)
            else:
                kept.append(name)
        dirnames[:] = kept

    def clear(func, target, _):
        with contextlib.suppress(OSError):
            os.chmod(target, 0o700)
            func(target)

    with contextlib.suppress(OSError):
        shutil.rmtree(path, onerror=clear)


def available_ram_gib():
    """RAM vật lý còn trống (GiB); None khi hệ điều hành không báo được."""
    if os.name == 'nt':
        import ctypes

        class MemoryStatusEx(ctypes.Structure):
            _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong),
                        ('total_phys', ctypes.c_ulonglong), ('avail_phys', ctypes.c_ulonglong),
                        ('total_page', ctypes.c_ulonglong), ('avail_page', ctypes.c_ulonglong),
                        ('total_virt', ctypes.c_ulonglong), ('avail_virt', ctypes.c_ulonglong),
                        ('avail_ext', ctypes.c_ulonglong)]

        status = MemoryStatusEx(length=ctypes.sizeof(MemoryStatusEx))
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return status.avail_phys / (1 << 30)
    elif os.path.isfile('/proc/meminfo'):
        with contextlib.suppress(OSError), open('/proc/meminfo', encoding='utf-8') as handle:
            for line in handle:
                if line.startswith('MemAvailable:'):
                    return int(line.split()[1]) / (1 << 20)
    return None


def ram_workers(cap=4, per_worker_gib=2.0):
    """Số worker vừa theo nửa số nhân vừa theo RAM vật lý trống: tối thiểu 1, tối đa `cap`."""
    avail = available_ram_gib()
    by_ram = cap if avail is None else (int(avail // per_worker_gib) or 1)
    return max(1, min(cap, (os.cpu_count() or 2) // 2, by_ram))


def execute(command, copy_root, timeout, env=None):
    """Kết quả của một lượt chạy trên bản sao, None khi quá giờ. Có `env` thì chương trình đầu của lệnh cũng
    tìm trên PATH của nó: Windows tìm chương trình theo PATH của tiến trình cha, không theo `env`. Thư mục tạm của lệnh là
    một thư mục riêng cạnh bản sao: bản đột biến chết giữa chừng không để rác lại máy, hai ca không thấy file tạm của nhau,
    lệnh quét thư mục cha của thư mục tạm nó tạo không quét cả thư mục tạm của máy."""
    argv = [part.replace('{root}', copy_root).replace('{python}', sys.executable) for part in command]
    if env is not None:
        found = shutil.which(argv[0], path=env['PATH'])
        if found is None:
            raise FileNotFoundError(f'{argv[0]} không có trên PATH bịt')
        argv[0] = found
    scratch = tempfile.mkdtemp(prefix='tmp-', dir=os.path.dirname(copy_root))
    try:
        env = {**(os.environ if env is None else env), 'PYTHONDONTWRITEBYTECODE': '1',
               **dict.fromkeys(('TMP', 'TEMP', 'TMPDIR'), scratch)}
        try:
            return subprocess.run(argv, cwd=copy_root, capture_output=True, text=True, encoding='utf-8',
                                  errors='replace', timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            return None
    finally:
        remove_tree(scratch)


def run_command(command, copy_root, timeout, env=None, show=None, tail=0):
    """Trả (đỏ?, lý do theo `reason_of`); quá giờ tính là đỏ, có ghi rõ."""
    result = execute(command, copy_root, timeout, env)
    if result is None:
        return True, f'quá giờ {timeout} s'
    red = result.returncode != 0
    crash = CRASHED if red and crashed(result.stderr) else ''
    reason = crash + reason_of(result.stdout, result.stderr, result.returncode, show)
    if tail and red:
        for stream in (result.stdout, result.stderr):
            reason += ''.join(f'\n    {line}' for line in stream.strip().splitlines()[-tail:])
    return red, reason


def hold(handle):
    """Giữ khoá của hệ điều hành trên file tới khi đóng nó hay tiến trình chết; OSError khi nơi khác đang giữ."""
    if os.name == 'nt':
        import msvcrt
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)


def discard(temp):
    """Xoá bản sao trước, dấu chủ sau cùng: còn file bị giữ hay bị giết giữa chừng thì dấu còn đó cho lượt sau dọn nốt."""
    def unlock(func, path, _):  # Windows không xoá file chỉ đọc, như object git mà lệnh kiểm tạo
        if func in (os.unlink, os.rmdir):
            with contextlib.suppress(OSError):
                os.chmod(path, 0o700)
                func(path)

    with contextlib.suppress(OSError):  # lượt khác có thể đang dọn cùng thư mục
        for name in os.listdir(temp):
            if name != OWNER:
                shutil.rmtree(os.path.join(temp, name), onerror=unlock)
        if os.listdir(temp) == [OWNER]:
            shutil.rmtree(temp, onerror=unlock)


def sweep():
    """Dọn bản sao của những lượt đã chết. Còn khoá: đang chạy. Dấu chủ trống: vừa mở, chưa kịp giữ khoá."""
    for mark in glob.glob(os.path.join(glob.escape(tempfile.gettempdir()), COPIES + '*', OWNER)):
        try:
            if os.path.getsize(mark) == 0:
                continue
            with open(mark, 'rb', buffering=0) as owner:
                hold(owner)
        except OSError:
            continue
        discard(os.path.dirname(mark))


@contextlib.contextmanager
def copies_folder(root):
    """Thư mục giữ bản sao của một lượt, xoá khi xong; lượt bị giết thì lượt sau dọn (`sweep`)."""
    sweep()
    temp = tempfile.mkdtemp(prefix=COPIES)
    try:
        with open(os.path.join(temp, OWNER), 'xb', buffering=0) as owner:
            hold(owner)
            owner.write(os.path.abspath(root).encode('utf-8'))  # sau khi giữ khoá: có chữ nghĩa là khoá đã từng được giữ
            yield temp
    finally:
        discard(temp)


def apply_case(copy_root, case):
    if case:
        path = os.path.join(copy_root, case['file'])
        write_text(path, read_text(path).replace(case['old'], case['new'], 1))


class WorkerSlot:
    """Một bản sao tái sử dụng của `root`: giữ manifest `(size, mtime_ns)` và byte gốc để dọn sạch sau mỗi ca."""

    def __init__(self, root, temp, index):
        self.source = root
        # keeps the folder name: a command that finds its files by `<name>/...` works on the copy as it does in place
        self.root = os.path.join(temp, f'slot{index}', os.path.basename(os.path.abspath(root)))
        shutil.copytree(root, self.root, ignore=COPY_IGNORE)
        self.files, self.dirs, self.originals = {}, {''}, {}
        self._index_dir(self.root, '')

    def _index_dir(self, folder, rel_dir):
        with os.scandir(folder) as entries:
            for entry in entries:
                rel = entry.name if not rel_dir else os.path.join(rel_dir, entry.name)
                st = entry.stat(follow_symlinks=False)
                if entry.is_symlink() or bool(getattr(st, 'st_file_attributes', 0) & 0x400):
                    continue
                if entry.is_dir(follow_symlinks=False):
                    self.dirs.add(rel)
                    self._index_dir(entry.path, rel)
                else:
                    self.files[rel] = (st.st_size, st.st_mtime_ns)

    def cache_original(self, rel):
        if rel not in self.originals:
            with open(os.path.join(self.source, rel), 'rb') as handle:
                self.originals[rel] = handle.read()
        return self.originals[rel]

    def restore_file(self, rel):
        full = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        data = self.cache_original(rel)
        try:
            with open(full, 'wb') as handle:
                handle.write(data)
        except PermissionError:
            os.chmod(full, 0o700)
            with open(full, 'wb') as handle:
                handle.write(data)
        st = os.lstat(full)
        self.files[rel] = (st.st_size, st.st_mtime_ns)

    def _clean_dir(self, folder, rel_dir, mutated, seen):
        with os.scandir(folder) as entries:
            for entry in entries:
                rel = entry.name if not rel_dir else os.path.join(rel_dir, entry.name)
                st = entry.stat(follow_symlinks=False)
                if entry.is_symlink() or bool(getattr(st, 'st_file_attributes', 0) & 0x400):
                    if rel not in self.files and rel not in self.dirs:
                        unlink_reparse(entry.path)
                elif entry.is_dir(follow_symlinks=False):
                    if rel not in self.dirs:
                        remove_tree(entry.path)
                    else:
                        self._clean_dir(entry.path, rel, mutated, seen)
                elif rel not in self.files:
                    try:
                        os.unlink(entry.path)
                    except PermissionError:
                        os.chmod(entry.path, 0o700)
                        os.unlink(entry.path)
                else:
                    seen.add(rel)
                    if rel != mutated and (st.st_size, st.st_mtime_ns) != self.files[rel]:
                        self.restore_file(rel)

    def reset(self, mutated=None):
        seen = set()
        if os.path.isdir(self.root):
            self._clean_dir(self.root, '', mutated, seen)
        for rel_dir in self.dirs:
            if rel_dir:
                os.makedirs(os.path.join(self.root, rel_dir), exist_ok=True)
        for rel in ({mutated} if mutated else set()) | (self.files.keys() - seen):
            self.restore_file(rel)


class SlotPool:
    """Hồ tối đa `limit` bản sao (`O(workers)` trên đĩa), cấp qua `SimpleQueue`."""

    def __init__(self, root, temp, limit):
        self.root, self.temp, self.limit = root, temp, max(1, limit)
        self.free = queue.SimpleQueue()
        self.created = 0
        self.lock = threading.Lock()

    @contextlib.contextmanager
    def use(self, case=None):
        try:
            slot = self.free.get_nowait()
        except queue.Empty:
            with self.lock:
                if self.created < self.limit:
                    index = self.created
                    self.created += 1
                else:
                    index = None
            if index is not None:
                try:
                    slot = WorkerSlot(self.root, self.temp, index)
                except BaseException:
                    with self.lock:
                        self.created -= 1
                    raise
            else:
                slot = self.free.get()
        target = os.path.normpath(case['file']) if case else None
        if target:
            slot.cache_original(target)
        try:
            apply_case(slot.root, case)
            yield slot.root
        finally:
            slot.reset(target)
            self.free.put(slot)


def run_cases(root, cases, command, timeout, env=None, show=None, workers=1):
    """Trả (mã thoát, các dòng báo cáo); không bao giờ sửa thư mục gốc. `env`: môi trường của lệnh kiểm (`sealed_env`).
    `workers` ca chạy cùng lúc trên hồ tối đa `min(workers, len(cases))` bản sao; báo cáo theo thứ tự ca."""
    errors = case_errors(root, cases)
    if errors:
        return 2, [f'LỖI | {error}' for error in errors]
    with copies_folder(root) as temp:
        slots = SlotPool(root, temp, min(workers, len(cases)))
        try:
            with slots.use() as intact_root:
                red, last = run_command(command, intact_root, timeout, env, show, INTACT_TAIL)
        except OSError as error:
            return 2, [f'LỖI | không chạy được lệnh kiểm: {error}']
        if red:
            return 2, [f'NGUYÊN VẸN ĐÃ ĐỎ | {last}']

        def run_case(number):
            with slots.use(cases[number - 1]) as copy_root:
                return run_command(command, copy_root, timeout, env, show)

        # luồng chỉ chờ tiến trình con của lệnh kiểm; map trả kết quả theo thứ tự ca
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(run_case, range(1, len(cases) + 1)))
        report, green = [], 0
        for case, (red, last) in zip(cases, results):
            green += not red
            report.append(f'{"ĐỎ" if red else GREEN} | {case["name"]} | {last}')
        died = sum(red and last.startswith(CRASHED) for red, last in results)
        report.append(f'đỏ {len(cases) - green}/{len(cases)}' + (f' · {died} ca đỏ vì ném lỗi' if died else ''))
        return (1 if green else 0), report


def moved_lines(before, after):
    """[(dòng cũ, dòng mới)] những dòng khác nhau theo vị trí; bên thiếu dòng thì là None."""
    return [pair for pair in zip_longest(before, after) if pair[0] != pair[1]]


def run_effect(root, cases, command, timeout, env=None, workers=1):
    """Trả (mã thoát, các dòng báo cáo): bỏ từng bước thì dòng nào của lệnh đo đổi. Bản nguyên vẹn đo hai lượt trước:
    lệnh đo tự nó chập chờn thì ca nào cũng thành 'đổi'."""
    errors = case_errors(root, cases)
    if errors:
        return 2, [f'LỖI | {error}' for error in errors]

    def broken(result):
        if result is None:
            return f'quá giờ {timeout} s'
        return reason_of(result.stdout, result.stderr, result.returncode) if result.returncode else ''

    with copies_folder(root) as temp:
        slots = SlotPool(root, temp, min(workers, max(2, len(cases))))

        def measure(case):
            with slots.use(case) as copy_root:
                return execute(command, copy_root, timeout, env)

        try:
            with ThreadPoolExecutor(max_workers=min(workers, 2)) as pool:
                first, second = pool.map(measure, (None, None))
            before = first.stdout.splitlines() if first else []
            why = broken(first) or broken(second) or ('' if before else 'lệnh đo không in dòng nào ra stdout')
            if why:
                return 2, [f'NGUYÊN VẸN ĐO HỎNG | {why}']
            shaky = moved_lines(before, second.stdout.splitlines())
            if shaky:
                return 2, [f'LỆNH ĐO CHẬP CHỜN | hai lượt trên bản nguyên vẹn khác nhau {len(shaky)}/{len(before)} dòng | '
                           f'{shaky[0][0]} → {shaky[0][1]}']
            with ThreadPoolExecutor(max_workers=workers) as pool:
                outcomes = list(pool.map(measure, cases))
        except OSError as error:
            return 2, [f'LỖI | không chạy được lệnh đo: {error}']
    report, idle = [], 0
    for case, result in zip(cases, outcomes):
        if broken(result):
            report.append(f'ĐO HỎNG | {case["name"]} | {broken(result)}')
            continue
        moved = moved_lines(before, result.stdout.splitlines())
        if not moved:
            idle += 1
            report.append(f'KHÔNG ĐỔI DÒNG NÀO | {case["name"]} | {len(before)} dòng')
            continue
        more = len(moved) - SHOW_LIMIT
        report.append(f'ĐỔI {len(moved)}/{len(before)} | {case["name"]} | ' + ' ¦ '.join(f'{a} → {b}' for a, b in moved[:SHOW_LIMIT])
                      + (f' ¦ (+{more} dòng)' if more > 0 else ''))
    report.append(f'bỏ đi không đổi dòng nào: {idle}/{len(cases)} bước')
    return (1 if idle else 0), report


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
    """Trả (lệnh, tham số còn lại của `run_cases`, lỗi) chung cho run và revert."""
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not command:
        return None, None, 'thiếu lệnh kiểm sau --'
    if args.allow and not args.sealed:
        return None, None, '--allow chỉ đi cùng --sealed'
    if args.workers < 1:
        return None, None, '--workers phải từ 1'
    options = {'timeout': args.timeout, 'env': None, 'workers': args.workers}
    if args.show:
        try:
            options['show'] = re.compile(args.show)
        except re.error as error:
            return None, None, f'--show không phải regex: {error}'
    if args.sealed:
        options['env'], error = sealed_env(args.allow)
        if error:
            return None, None, error
    return command, options, None


def cmd_run(args):
    """`run` và `effect`: cùng file ca, khác câu hỏi (`args.runner`)."""
    command, options, error = command_and_env(args)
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
    code, report = args.runner(os.path.abspath(args.root), cases, command, **options)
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
    command, options, error = command_and_env(args)
    if error:
        print(f'LỖI | {error}')
        return 2
    code, report = run_cases(root, cases, command, **options)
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


# phép kiểm báo lỗi ở stdout, còn chương trình nó gọi ghi cùng một dòng ra stderr ở mọi lượt, cả lượt xanh
NOISY = '''import sys
A = 1
B = 1
print('✓ khởi động')
if A != 1:
    print('✗ bước A')
if B != 1:
    print('✗ bước B')
print('tổng kết')
sys.stderr.write('cảnh báo chung\\n')
sys.exit(0 if A == 1 and B == 1 else 1)
'''

# danh sách rỗng thì chết ở `ran[0]`; phần tử khác thì phép kiểm tự báo; ECHO chỉ in một traceback bắt được rồi vẫn xanh
CRASHY = '''import sys, traceback
ran = ['a']
ECHO = 0
if ECHO:
    try:
        1 / 0
    except ZeroDivisionError:
        traceback.print_exc()
if ran[0] != 'a':
    print('✗ a')
    sys.exit(1)
print('xong')
assert not ran[1:], 'thừa'
'''

# hai ca chỉ đỏ khi chạy cùng lúc: mỗi ca đặt một dấu ở thư mục chung rồi chờ dấu của ca kia; ca A xong sau ca B
MEET = '''import os, sys, time
A = 0
B = 0
shared, wait = sys.argv[1], float(sys.argv[2])
name = ('A' if A else '') + ('B' if B else '')
if not name:
    sys.exit(0)
mine = os.path.join(shared, name)
open(mine, 'w').close()
deadline = time.monotonic() + wait
while len(os.listdir(shared)) < 2 and time.monotonic() < deadline:
    time.sleep(0.05)
if len(os.listdir(shared)) < 2:
    os.remove(mine)
    print('không gặp')
    sys.exit(0)
if A:
    time.sleep(0.5)
print('gặp ' + name)
sys.exit(1)
'''


GAUGE = '''FLOOR = 1
SPARE = 1
for n in range(7):
    print(f'vật {n}: {max(FLOOR, n + 3)}')
'''


def selftest_report(check):
    """Cột lý do (hai luồng đọc riêng, --show) và --workers (chạy cùng lúc thật, thứ tự in theo ca, bản sao riêng)."""
    check('lý do: chỉ stdout → dòng cuối stdout', reason_of('a\nb\n', '', 1) == 'b')
    check('lý do: chỉ stderr → dòng cuối stderr', reason_of('', 'x\ny\n', 1) == 'y')
    check('lý do: cả hai → dòng cuối stdout rồi dòng cuối stderr có nhãn', reason_of('a\n', 'x\ny\n', 1) == 'a · stderr: y')
    check('lý do: không output → mã thoát', reason_of('', ' \n', 3) == 'mã thoát 3')
    mark = re.compile('^✗')
    check('--show: các dòng khớp ở cả hai luồng, stdout trước', reason_of('✗ a\nb\n', '✗ c\n', 1, mark) == '✗ a ¦ ✗ c')
    many = ''.join(f'✗ {n}\n' for n in range(SHOW_LIMIT + 2))
    check('--show: quá trần thì đếm phần còn lại',
          reason_of(many, '', 1, mark) == ' ¦ '.join(f'✗ {n}' for n in range(SHOW_LIMIT)) + ' ¦ (+2 dòng khớp)')
    check('--show: không dòng nào khớp thì nói rõ, kèm lý do mặc định',
          reason_of('a\n', '', 1, mark) == 'không dòng nào khớp --show · a')
    with tempfile.TemporaryDirectory() as temp:
        root = os.path.join(temp, 'src')
        os.makedirs(root)
        write_text(os.path.join(root, 'noisy.py'), NOISY)
        write_text(os.path.join(root, 'meet.py'), MEET)

        def case(name, old, new, file):
            return {'name': name, 'file': file, 'old': old, 'new': new}

        def reasons(report):
            return [line.split(' | ', 2)[2] for line in report[:-1]]

        noisy = [case('bỏ A', 'A = 1', 'A = 2', 'noisy.py'), case('bỏ B', 'B = 1', 'B = 2', 'noisy.py')]
        command = ['{python}', '-X', 'utf8', '-I', '{root}/noisy.py']
        code, report = run_cases(root, noisy, command, 30)
        check('phép kiểm ghi stderr: lý do vẫn mang dòng cuối stdout',
              code == 0 and reasons(report) == ['tổng kết · stderr: cảnh báo chung'] * 2)
        code, report = run_cases(root, noisy, command, 30, show=mark)
        check('--show: mỗi ca mang dòng báo lỗi của riêng nó', code == 0 and reasons(report) == ['✗ bước A', '✗ bước B'])

        write_text(os.path.join(root, 'crashy.py'), CRASHY)
        crashy = [case('rỗng', "ran = ['a']", 'ran = []', 'crashy.py'), case('khác', "ran = ['a']", "ran = ['b']", 'crashy.py'),
                  case('chỉ in', 'ECHO = 0', 'ECHO = 1', 'crashy.py'), case('assert', "ran = ['a']", "ran = ['a', 'b']", 'crashy.py')]
        crash_command = ['{python}', '-X', 'utf8', '-I', '{root}/crashy.py']
        code, report = run_cases(root, crashy, crash_command, 30)
        check('ném lỗi: ca đỏ vì exception mang nhãn; phép kiểm tự báo (cả bằng assert), ca xanh có traceback thì không; tổng đếm riêng',
              code == 1 and reasons(report) == ['ném lỗi · IndexError: list index out of range', '✗ a',
                                                'xong · stderr: ZeroDivisionError: division by zero',
                                                'xong · stderr: AssertionError: thừa']
              and report[-1] == 'đỏ 3/4 · 1 ca đỏ vì ném lỗi')
        code, report = run_cases(root, crashy[:1], crash_command, 30, show=mark)
        check('ném lỗi: nhãn đứng trước cả khi --show không khớp dòng nào', code == 0 and reasons(report) == [
            'ném lỗi · không dòng nào khớp --show · IndexError: list index out of range'])

        write_text(os.path.join(root, 'gauge.py'), GAUGE)
        steps = [case('đổi một vật', 'FLOOR = 1', 'FLOOR = 4', 'gauge.py'), case('bước thừa', 'SPARE = 1', 'SPARE = 2', 'gauge.py'),
                 case('đo chết', 'FLOOR = 1', 'FLOOR = None', 'gauge.py'), case('mất một vật', 'range(7)', 'range(6)', 'gauge.py'),
                 case('đổi cả', 'FLOOR = 1', 'FLOOR = 40', 'gauge.py')]
        gauge = ['{python}', '-X', 'utf8', '-I', '{root}/gauge.py']
        code, report = run_effect(root, steps, gauge, 30, workers=2)
        check('effect: dòng đổi kèm số cũ, mới; bước thừa nói rõ, thoát 1; lệnh đo chết không tính là đổi; vật mất là một dòng đổi',
              code == 1 and report[:2] == ['ĐỔI 1/7 | đổi một vật | vật 0: 3 → vật 0: 4', 'KHÔNG ĐỔI DÒNG NÀO | bước thừa | 7 dòng']
              and report[2].startswith('ĐO HỎNG | đo chết | ') and report[3] == 'ĐỔI 1/7 | mất một vật | vật 6: 9 → None'
              and report[5] == 'bỏ đi không đổi dòng nào: 1/5 bước')
        check('effect: quá trần thì đếm phần còn lại', report[4].count(' → ') == SHOW_LIMIT and report[4].endswith(' ¦ (+2 dòng)'))
        check('effect: bước nào bỏ cũng đổi số → thoát 0', run_effect(root, steps[:1], gauge, 30)[0] == 0)
        for label, text, start in (('hai lượt nguyên vẹn khác nhau', 'import os\nprint(os.getpid())\n', 'LỆNH ĐO CHẬP CHỜN'),
                                   ('không in gì', 'pass\n', 'NGUYÊN VẸN ĐO HỎNG'),
                                   ('bản nguyên vẹn đo hỏng', "print('1')\nraise SystemExit(3)\n", 'NGUYÊN VẸN ĐO HỎNG')):
            write_text(os.path.join(root, 'odd.py'), text)
            code, report = run_effect(root, steps[:1], ['{python}', '-X', 'utf8', '-I', '{root}/odd.py'], 30)
            check(f'effect: {label} → thoát 2', code == 2 and len(report) == 1 and report[0].startswith(start))

        code, report = run_cases(root, noisy[:1], ['{python}', '-I', '-c', 'import os, sys; sys.exit(os.path.basename(os.getcwd()) != "src")'], 30)
        check('bản sao mang tên thư mục được chép', code == 1)

        meet = [case('ca A', 'A = 0', 'A = 1', 'meet.py'), case('ca B', 'B = 0', 'B = 1', 'meet.py')]

        def meet_run(folder, wait, workers):
            shared = os.path.join(temp, folder)
            os.makedirs(shared)
            return run_cases(root, meet, ['{python}', '-X', 'utf8', '-I', '{root}/meet.py', shared, str(wait)], 60,
                             workers=workers)
        code, report = meet_run('seq', 1, 1)
        check('đối chứng: --workers 1 thì hai ca không chạy cùng lúc', code == 1 and reasons(report) == ['không gặp'] * 2)
        code, report = meet_run('par', 20, 2)
        check('--workers 2: hai ca chạy cùng lúc, mỗi ca một bản sao, in theo thứ tự ca dù ca sau xong trước',
              code == 0 and report == ['ĐỎ | ca A | gặp A', 'ĐỎ | ca B | gặp B', 'đỏ 2/2'])

        def cli(cases, flags, command, mode='run'):
            cases_path = os.path.join(temp, 'cases.json')
            with open(cases_path, 'w', encoding='utf-8') as handle:
                json.dump(cases, handle, ensure_ascii=False)
            return subprocess.run([sys.executable, '-X', 'utf8', '-I', os.path.abspath(__file__), mode, '--root', root,
                                   '--cases', cases_path, *flags, '--', *command],
                                  capture_output=True, text=True, encoding='utf-8')
        ran = cli(steps, ['--only', 'bước thừa'], gauge, 'effect')
        check('CLI effect tới run_effect', ran.returncode == 1 and ran.stdout.startswith('KHÔNG ĐỔI DÒNG NÀO | bước thừa'))
        ran = cli(noisy, ['--show', '^✗'], command)
        check('CLI --show tới run_cases',
              ran.returncode == 0 and ran.stdout.splitlines() == ['ĐỎ | bỏ A | ✗ bước A', 'ĐỎ | bỏ B | ✗ bước B', 'đỏ 2/2'])
        shared = os.path.join(temp, 'cli')
        os.makedirs(shared)
        ran = cli(meet, ['--workers', '2'], ['{python}', '-X', 'utf8', '-I', '{root}/meet.py', shared, '20'])
        check('CLI --workers tới run_cases', ran.returncode == 0 and ran.stdout.strip().endswith('đỏ 2/2'))
        check('CLI --show không phải regex → thoát 2', cli(noisy, ['--show', '['], command).returncode == 2)
        check('CLI --workers 0 → thoát 2', cli(noisy, ['--workers', '0'], command).returncode == 2)


# một lượt chết giữa chừng: thoát không qua bước dọn nào, để lại một bản sao có file chỉ đọc
DIES = '''import os, sys
sys.path.insert(0, sys.argv[1])
import mutate_check
with mutate_check.copies_folder(sys.argv[2]) as temp:
    os.makedirs(os.path.join(temp, 'case1'))
    path = os.path.join(temp, 'case1', 'kept.txt')
    open(path, 'w').close()
    os.chmod(path, 0o400)
    print(temp, flush=True)
    os._exit(0)
'''


def selftest_copies(check):
    """Bản sao sót lại, trong một thư mục tạm riêng: của lượt đã chết thì mất, của lượt đang chạy hay không rõ chủ thì còn."""
    with tempfile.TemporaryDirectory() as home:
        root, spot = os.path.join(home, 'src'), os.path.join(home, 'tmp')
        unmarked, starting = (os.path.join(spot, COPIES + name) for name in ('unmarked', 'starting'))
        for folder in (root, os.path.join(unmarked, 'case1'), os.path.join(starting, 'case1')):
            os.makedirs(folder)
        write_text(os.path.join(root, 'calc.py'), SAMPLE)
        write_text(os.path.join(starting, OWNER), '')

        def dead_run():
            env = {**os.environ, **dict.fromkeys(('TMP', 'TEMP', 'TMPDIR'), spot)}
            return subprocess.run([sys.executable, '-X', 'utf8', '-I', '-B', '-c', DIES, os.path.dirname(os.path.abspath(__file__)), root],
                                  capture_output=True, text=True, encoding='utf-8', env=env).stdout.strip()

        def kept(folder):
            return os.path.isdir(os.path.join(folder, 'case1'))

        saved, tempfile.tempdir = tempfile.tempdir, spot
        try:
            with copies_folder(root) as live:
                os.makedirs(os.path.join(live, 'case1'))
                dead = dead_run()
                left = kept(dead)
                code, _ = run_cases(root, [{'name': 'a', 'file': 'calc.py', 'old': 'return a + b', 'new': 'return a'}],
                                    ['{python}', '-X', 'utf8', '-I', '{root}/calc.py'], 30)
                check('bản sót của lượt đã chết: lượt sau dọn, cả file chỉ đọc', left and code == 0 and not os.path.exists(dead))
                check('bản của lượt đang chạy: lượt khác không dọn', kept(live))
                check('dấu chủ trống, không có dấu chủ: không dọn', kept(starting) and kept(unmarked))
            check('xong lượt thì thư mục bản sao của nó mất', sorted(os.listdir(spot)) == [COPIES + 'starting', COPIES + 'unmarked'])
            if os.name == 'nt':  # POSIX xoá được file đang mở
                dead = dead_run()
                with open(os.path.join(dead, 'case1', 'kept.txt')):
                    sweep()
                    marked = os.path.isfile(os.path.join(dead, OWNER))
                sweep()
                check('file còn bị giữ lúc dọn: dấu chủ ở lại, lượt sau dọn nốt', marked and not os.path.exists(dead))
        finally:
            tempfile.tempdir = saved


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

        write_text(os.path.join(root, 'litter.py'), 'import os, tempfile\nhere = tempfile.gettempdir()\n'
                   'print(here, len(os.listdir(here)))\ntempfile.mkdtemp()\n')
        code, report = run_cases(root, [case('một', 'return a + b', 'return a'), case('hai', 'return a + b', 'return b')],
                                 ['{python}', '-X', 'utf8', '-I', '{root}/litter.py'], 30)
        spots = [line.rsplit(' | ', 1)[1].rsplit(' ', 1) for line in report[:2]]
        check('mỗi ca một thư mục tạm riêng, trống lúc bắt đầu, mất cùng lượt chạy',
              [count for _, count in spots] == ['0', '0'] and spots[0][0] != spots[1][0]
              and not any(os.path.exists(spot) for spot, _ in spots))

        # tái sử dụng slot: 1 worker chỉ dựng 1 bản sao, không rò file mới, file nền bị sửa/xoá, hay .pyc sang ca sau;
        # COPY_IGNORE bỏ qua thư mục nặng như models, .venv, Library, Temp
        os.makedirs(os.path.join(root, 'models'), exist_ok=True)
        write_text(os.path.join(root, 'models', 'heavy.bin'), 'x')
        write_text(os.path.join(root, 'data.txt'), 'gốc')
        write_text(os.path.join(root, 'slot_probe.py'),
                   "import os, sys\nSLOT = 0\n"
                   "assert not os.path.exists('models'), 'chép nhầm models'\n"
                   "assert not os.path.exists('leaked.txt'), 'rò file mới'\n"
                   "assert not os.path.exists('__pycache__'), 'rò pycache'\n"
                   "assert open('data.txt', encoding='utf-8').read() == 'gốc', 'rò file nền'\n"
                   "assert os.environ.get('PYTHONDONTWRITEBYTECODE') == '1'\n"
                   "open('leaked.txt', 'w').write('1')\n"
                   "os.chmod('leaked.txt', 0o400)\n"
                   "open('data.txt', 'w', encoding='utf-8').write('bẩn') if SLOT == 1 else os.remove('data.txt') if SLOT == 2 else None\n"
                   "slots = [n for n in os.listdir(os.path.dirname(os.path.dirname(os.getcwd()))) if n.startswith('slot')]\n"
                   "print(len(slots))\nsys.exit(1 if SLOT else 0)\n")
        slot_cases = [case(f'slot-{i}', 'SLOT = 0', f'SLOT = {i}', file='slot_probe.py') for i in (1, 2, 3)]
        code, report = run_cases(root, slot_cases, ['{python}', '-X', 'utf8', '-I', '{root}/slot_probe.py'], 30, workers=1)
        check('slot pool: 1 worker tái sử dụng đúng 1 slot, bỏ qua models/, dọn file mới chỉ đọc và khôi phục file nền bị sửa/xoá',
              code == 0 and [line.rsplit(' | ', 1)[1] for line in report[:-1]] == ['1', '1', '1'])
        shutil.rmtree(os.path.join(root, 'models'))
        os.remove(os.path.join(root, 'data.txt'))
        os.remove(os.path.join(root, 'slot_probe.py'))
        check('ram_workers: trong khoảng 1..cap', 1 <= ram_workers() <= 4 and ram_workers(cap=1) == 1)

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
        noisy = ['{python}', '-c', "print('FAIL mid'); print('ok 2'); print('last'); raise SystemExit(1)"]
        code, report = run_cases(root, [case('bỏ trừ', 'return a - b', 'return a')], noisy, 30)
        check('bản nguyên vẹn đã đỏ → in cả dòng FAIL nằm giữa output', code == 2 and '\n    FAIL mid\n' in report[0])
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
            if git := shutil.which('git'):
                source = os.path.join(temp, 'clone-source')
                subprocess.run([git, 'init', '-q', source], capture_output=True)
                cloned = subprocess.run([git, 'clone', '-q', source, os.path.join(temp, 'clone')], capture_output=True,
                                        env=sealed_env(['git'])[0])
                check('--allow git: `git clone` chạy được dưới PATH bịt', cloned.returncode == 0)
            # chương trình có trên PATH máy (Windows tìm .exe theo PATH của tiến trình cha) mà ngoài PATH bịt
            outside = 'git' if shutil.which('git') else 'fakeprov'
            code, report = run_cases(root, [case('a', 'return a + b', 'return a')], [outside, '--version'], 30,
                                     sealed_env()[0])
            check('--sealed: lệnh kiểm có trên PATH máy, ngoài PATH bịt → thoát 2', code == 2 and report[0].startswith('LỖI'))
        finally:
            os.environ['PATH'] = saved_path
        ran = cli('--allow', 'git', '--cases', cases_path, '--', *command)
        check('CLI --allow thiếu --sealed → thoát 2', ran.returncode == 2)

    selftest_report(check)
    selftest_copies(check)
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
    effect = commands.add_parser('effect', help='bỏ từng bước trên bản sao, chạy lệnh đo trên dữ liệu thật, báo dòng nào đổi')
    for sub in (run, effect):
        sub.add_argument('--cases', required=True, help='file JSON danh sách ca')
    revert.add_argument('--base', default='HEAD', help='commit giữ bản chưa sửa; mặc định HEAD')
    revert.add_argument('--file', action='append', default=[], help='chỉ file này (tính từ --root); lặp được')
    revert.add_argument('--emit', help='ghi ca ra file JSON cho lệnh run, không chạy')
    for sub in (run, revert, effect):
        sub.add_argument('--root', required=True, help='thư mục chép ra bản sao; file của ca tính từ đây')
        sub.add_argument('--only', action='append', default=[], metavar='TÊN', help='chỉ ca tên này; lặp được')
        sub.add_argument('--timeout', type=float, default=300, help='giây mỗi lần chạy lệnh; quá giờ tính là đỏ')
        sub.add_argument('--sealed', action='store_true',
                         help='PATH chỉ thư mục Python, proxy HTTP(S) chết: lệnh kiểm không gọi được dịch vụ ngoài')
        sub.add_argument('--allow', action='append', default=[], metavar='TÊN',
                         help='với --sealed: thêm thư mục của chương trình này vào PATH (vd git); lặp được')
        if sub is not effect:
            sub.add_argument('--show', metavar='REGEX',
                             help='cột lý do là các dòng output của lệnh kiểm khớp mẫu này (vd dòng báo lỗi "^HỎNG"), '
                                  'thay cho dòng cuối')
        sub.add_argument('--workers', type=int, default=ram_workers(), metavar='N',
                         help='số ca chạy cùng lúc, mặc định theo số nhân và RAM trống (ram_workers); '
                              'lệnh kiểm dùng chung thứ ngoài {root} thì đặt --workers 1')
        sub.add_argument('command', nargs=argparse.REMAINDER, help='-- rồi lệnh kiểm; {root}, {python} được thay')
    run.set_defaults(handler=cmd_run, runner=run_cases)
    effect.set_defaults(handler=cmd_run, runner=run_effect, show=None)
    revert.set_defaults(handler=cmd_revert)
    commands.add_parser('selftest').set_defaults(handler=cmd_selftest)
    args = parser.parse_args()
    sys.exit(args.handler(args))


if __name__ == '__main__':
    main()
