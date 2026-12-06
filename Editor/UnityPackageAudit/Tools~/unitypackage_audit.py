"""Soát một .unitypackage trước khi import: thứ gốc cần kéo theo, phần còn lại so với dự án. Xem docs/Editor/UnityPackageAudit.md.

  unitypackage_audit.py <gói.unitypackage> [--project <thư mục dự án>] [--root <chuỗi trong đường dẫn> …] [--list]
  unitypackage_audit.py <gói> --project <dự án> --root … --map "<thư mục gói>=<thư mục dự án>" … [--write]
  unitypackage_audit.py selftest

Đọc gói ngay trong bộ nhớ (tar.gz), không giải nén ra đĩa; `--map --write` chỉ ghi các file mới của phần gốc cần, giữ guid.
Chỉ cần thư viện chuẩn của Python.
"""
import argparse
import io
import os
import re
import sys
import tarfile
from collections import OrderedDict, defaultdict

GUID_REF = re.compile(rb'guid: ([0-9a-f]{32})')
META_GUID = re.compile(r'^guid: ([0-9a-f]{32})', re.M)
BUILTIN_PREFIX = '0000000000000000'   # guid của tài nguyên dựng sẵn trong Unity (default resources, builtin extra)
ROOT_EXTS = ('.prefab', '.unity')     # mặc định gốc là mọi prefab, scene trong gói: thứ người import thường cần đặt vào màn
YAML_EXTS = ROOT_EXTS + ('.asset', '.mat', '.controller', '.anim', '.overridecontroller')
DOC_FILE_ID = re.compile(rb'^--- !u!\d+ &(-?\d+)', re.M)
EXTERNAL_REF = re.compile(rb'\{fileID: (-?\d+), guid: ([0-9a-f]{32})')


class Entry:
    __slots__ = ('guid', 'path', 'asset', 'meta', 'refs', 'binary')

    def __init__(self, guid):
        self.guid = guid
        self.path = None
        self.asset = None      # bytes; None là thư mục
        self.meta = b''
        self.refs = set()
        self.binary = False

    @property
    def is_dir(self):
        return self.asset is None

    @property
    def size(self):
        return len(self.asset) if self.asset is not None else 0


def read_package(path):
    """{guid: Entry} theo thứ tự đường dẫn. Mỗi guid là một thư mục trong tar: pathname, asset (không có nếu là thư mục), asset.meta."""
    entries = {}
    try:
        tar = tarfile.open(path, 'r:gz')
    except (OSError, tarfile.TarError) as e:
        sys.exit('unitypackage_audit: không đọc được %s (%s)' % (path, e))
    with tar:
        for member in tar.getmembers():
            if not member.isfile():
                continue
            parts = member.name.replace('\\', '/').strip('./').split('/')
            if len(parts) != 2:
                continue
            guid, name = parts
            if name not in ('pathname', 'asset', 'asset.meta'):
                continue
            data = tar.extractfile(member).read()
            e = entries.setdefault(guid, Entry(guid))
            if name == 'pathname':
                e.path = data.decode('utf-8', 'replace').splitlines()[0].strip()
            elif name == 'asset':
                e.asset = data
            else:
                e.meta = data
    for e in entries.values():
        if e.path is None:
            e.path = '(không tên) ' + e.guid
        if e.asset is not None:
            if e.asset[:5] == b'%YAML':
                e.refs |= {g.decode() for g in GUID_REF.findall(e.asset)}
            elif e.path.lower().endswith(ROOT_EXTS + ('.mat', '.asset', '.controller', '.anim', '.overridecontroller')):
                e.binary = True
        # importer của model, sprite atlas… trỏ asset khác trong .meta (externalObjects)
        e.refs |= {g.decode() for g in GUID_REF.findall(e.meta)} - {e.guid}
        e.refs.discard(e.guid)
    return OrderedDict(sorted(entries.items(), key=lambda kv: kv[1].path.lower()))


def index_project(root):
    """(guid → đường dẫn tương đối, tập đường dẫn) từ mọi .meta trong Assets/, Packages/ và Library/PackageCache/ (package
    cài từ registry: shader URP, UGUI… chỉ có ở đó; thiếu nó thì tham chiếu tới package bị báo THIẾU)."""
    by_guid = {}
    paths = set()
    for top in ('Assets', 'Packages', os.path.join('Library', 'PackageCache')):
        base = os.path.join(root, top)
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if not d.endswith('~') and not d.startswith('.')]
            for f in filenames:
                if not f.endswith('.meta'):
                    continue
                full = os.path.join(dirpath, f)
                rel = os.path.relpath(full[:-5], root).replace('\\', '/')
                paths.add(rel)
                try:
                    with open(full, encoding='utf-8', errors='replace') as fh:
                        m = META_GUID.search(fh.read(400))
                except OSError:
                    continue
                if m:
                    by_guid[m.group(1)] = rel
    return by_guid, paths


def doc_file_ids(data):
    return {m.decode() for m in DOC_FILE_ID.findall(data)}


def broken_refs(project, entries, status, by_guid):
    """Mục khác bản dạng YAML: {guid: (số fileID trùng, số fileID bản dự án, [(file dự án, fileID)])}.
    Gãy là chỗ file dự án trỏ `{fileID: X, guid: G}` mà X có trong bản đang dùng, không có trong bản gói: override của
    prefab lồng, ô tham chiếu object con. Hoạ sĩ xuất lại prefab có thể đổi hết fileID dù giữ guid; import đè thì những
    chỗ đó rơi im lặng. fileID không phải doc (100100000 của m_SourcePrefab) không bao giờ tính là gãy."""
    changed = {}
    for g, e in entries.items():
        if status[g][0] != 'khác bản' or e.is_dir or e.asset[:5] != b'%YAML':
            continue
        try:
            with open(os.path.join(project, by_guid[g]), 'rb') as fh:
                ours = doc_file_ids(fh.read())
        except OSError:
            continue
        changed[g] = (ours, doc_file_ids(e.asset))
    if not changed:
        return {}
    hits = defaultdict(list)
    wanted = [g.encode() for g in changed]
    for dirpath, dirnames, filenames in os.walk(os.path.join(project, 'Assets')):
        dirnames[:] = [d for d in dirnames if not d.endswith('~') and not d.startswith('.')]
        for f in filenames:
            if not f.lower().endswith(YAML_EXTS):
                continue
            full = os.path.join(dirpath, f)
            try:
                with open(full, 'rb') as fh:
                    data = fh.read()
            except OSError:
                continue
            if not any(w in data for w in wanted):
                continue
            rel = os.path.relpath(full, project).replace(os.sep, '/')
            for fid, g in set(EXTERNAL_REF.findall(data)):
                g, fid = g.decode(), fid.decode()
                if g in changed and rel != by_guid[g]:
                    ours, theirs = changed[g]
                    if fid in ours - theirs:
                        hits[g].append((rel, fid))
    return {g: (len(ours & theirs), len(ours), sorted(hits[g])) for g, (ours, theirs) in changed.items()}


def same_name_elsewhere(e, state, names):
    """Prefab, scene mới (guid chưa có) mà dự án có file cùng tên: import thành bản thứ hai, chỗ đang dùng vẫn trỏ bản cũ."""
    if state[0] != 'mới' or e.is_dir or not e.path.lower().endswith(ROOT_EXTS):
        return []
    return [p for p in names.get(e.path.rsplit('/', 1)[-1].lower(), []) if p != e.path]


def same_bytes(a, b):
    return a.replace(b'\r\n', b'\n') == b.replace(b'\r\n', b'\n')


def classify(e, project, by_guid, paths):
    """(nhãn, đường dẫn trong dự án nếu khác đường dẫn trong gói). Nhãn: mới · giống · khác bản · trùng đường dẫn khác guid.
    Unity import theo guid: asset đã có guid đó được ghi đè ở chỗ của nó trong dự án, dù gói đặt ở đường dẫn khác."""
    if project is None:
        return 'mới', None
    where = by_guid.get(e.guid)
    if where is None:
        return ('trùng đường dẫn khác guid', e.path) if e.path in paths else ('mới', None)
    moved = where if where != e.path else None
    full = os.path.join(project, where)
    if e.is_dir or os.path.isdir(full):
        return 'giống', moved
    try:
        with open(full, 'rb') as fh:
            ours = fh.read()
    except OSError:
        return 'khác bản', moved
    return ('giống' if same_bytes(ours, e.asset) else 'khác bản'), moved


def closure(entries, roots):
    """Mọi guid trong gói mà gốc kéo theo (gồm gốc), và tập guid được trỏ tới nhưng không có trong gói."""
    need, outside = set(), set()
    stack = list(roots)
    while stack:
        g = stack.pop()
        if g in need:
            continue
        need.add(g)
        for r in entries[g].refs:
            if r in entries:
                stack.append(r)
            else:
                outside.add(r)
    # thư mục cha của file cần cũng phải có khi import
    dirs = {e.path: g for g, e in entries.items() if e.is_dir}
    for g in list(need):
        p = entries[g].path
        while '/' in p:
            p = p.rsplit('/', 1)[0]
            if p in dirs:
                need.add(dirs[p])
    return need, outside


def human(n):
    for unit in ('B', 'KB', 'MB', 'GB'):
        if n < 1024 or unit == 'GB':
            return ('%d %s' % (n, unit)) if unit == 'B' else ('%.1f %s' % (n, unit))
        n /= 1024.0


def group_key(path):
    parts = path.split('/')
    return '/'.join(parts[:2]) + '/' if len(parts) > 2 else path


def audit(package, project, root_filters, list_all, out=print):
    entries = read_package(package)
    by_guid, paths = index_project(project) if project else ({}, set())
    files = [e for e in entries.values() if not e.is_dir]
    out('gói: %s · %d mục (%d thư mục, %d file, %s)' % (
        os.path.basename(package), len(entries), len(entries) - len(files), len(files), human(sum(e.size for e in files))))
    if project:
        out('dự án: %s · %d asset có .meta' % (project, len(by_guid)))
    else:
        out('dự án: không đưa --project, mọi mục coi là mới')

    if root_filters:
        roots = [g for g, e in entries.items() if not e.is_dir and any(f.lower() in e.path.lower() for f in root_filters)]
        if not roots:
            sys.exit('unitypackage_audit: không mục nào khớp --root %s' % ', '.join(root_filters))
    else:
        roots = [g for g, e in entries.items() if e.path.lower().endswith(ROOT_EXTS)]
    out('gốc (%d): %s' % (len(roots), ', '.join(entries[g].path for g in roots) if roots else 'không có prefab, scene; đặt --root'))

    status = {g: classify(e, project, by_guid, paths) for g, e in entries.items()}
    broken = broken_refs(project, entries, status, by_guid) if project else {}
    names = defaultdict(list)
    for p in paths:
        if p.lower().endswith(ROOT_EXTS):
            names[p.rsplit('/', 1)[-1].lower()].append(p)
    need, outside = closure(entries, roots)
    need_files = [entries[g] for g in entries if g in need and not entries[g].is_dir]
    out('')
    out('cần cho gốc: %d file, %s — tick đúng các dòng này khi import' % (len(need_files), human(sum(e.size for e in need_files))))
    for e in need_files:
        st, where = status[e.guid]
        tail = (' → dự án đặt ở %s' % where) if where else ''
        flag = '  nhị phân, không đọc được tham chiếu' if e.binary else ''
        if e.guid in broken:
            shared, total, hits = broken[e.guid]
            flag += '  fileID trùng %d/%d' % (shared, total) + ('  GÃY %d tham chiếu' % len(hits) if hits else '')
        twins = same_name_elsewhere(e, status[e.guid], names)
        if twins:
            flag += '  dự án có cùng tên ở %s: import thành bản thứ hai' % ', '.join(twins[:2])
        out('  %-26s %9s  %s%s%s' % (st, human(e.size), e.path, tail, flag))
    gone = [g for g in entries if g in broken and broken[g][2]]
    if gone:
        out('import đè làm gãy tham chiếu của dự án (bản gói không còn fileID mà file dự án đang trỏ):')
        for g in gone:
            users = defaultdict(int)
            for rel, _ in broken[g][2]:
                users[rel] += 1
            out('  %s ← %s' % (by_guid[g], ', '.join('%s (%d chỗ)' % kv for kv in sorted(users.items()))))
        out('  → bỏ tick; chép phần đổi vào bản đang có (docs/Editor/PrefabYaml.md › copy), hoặc import rồi gán lại từng chỗ')

    builtin = {g for g in outside if g.startswith(BUILTIN_PREFIX)}
    in_project = {g for g in outside - builtin if g in by_guid}
    missing = outside - builtin - in_project
    out('gốc trỏ ra ngoài gói: dự án đã có %d · dựng sẵn của Unity %d · không thấy ở đâu %d' % (len(in_project), len(builtin), len(missing)))
    for g in sorted(in_project, key=lambda g: by_guid[g]):
        out('  dự án có  %s' % by_guid[g])
    for g in sorted(missing):
        users = [entries[x].path for x in need if g in entries[x].refs]
        out('  THIẾU     guid %s, trỏ từ %s' % (g, ', '.join(users[:3])))

    rest = [e for e in files if e.guid not in need]
    out('')
    out('không cần cho gốc: %d file, %s' % (len(rest), human(sum(e.size for e in rest))))
    groups = defaultdict(lambda: defaultdict(int))
    for e in rest:
        groups[group_key(e.path)][status[e.guid][0]] += 1
    for key in sorted(groups):
        counts = groups[key]
        out('  %-44s %s' % (key, ' · '.join('%s %d' % (k, counts[k]) for k in sorted(counts))))

    risky = [e for e in rest if status[e.guid][0] in ('khác bản', 'trùng đường dẫn khác guid')]
    if risky:
        out('')
        out('import cả gói sẽ chạm %d file dự án đang có mà gốc không cần:' % len(risky))
        shown = risky if list_all else risky[:15]
        for e in shown:
            st, where = status[e.guid]
            out('  %-26s %s%s' % (st, e.path, (' (dự án: %s)' % where) if where else ''))
        if len(shown) < len(risky):
            out('  … %d file nữa, thêm --list để in hết' % (len(risky) - len(shown)))
    if list_all:
        out('')
        out('mọi file không cần cho gốc:')
        for e in rest:
            out('  %-26s %9s  %s' % (status[e.guid][0], human(e.size), e.path))
    return dict(entries=entries, status=status, need=need, missing=missing, in_project=in_project, builtin=builtin,
                broken=broken, by_guid=by_guid, paths=paths)


# ---------------------------------------------------------------- place

def parse_maps(specs):
    """['<tiền tố trong gói>=<tiền tố trong dự án>', …] → [(gói, dự án)], tiền tố dài trước để khớp sâu nhất."""
    maps = []
    for s in specs:
        if '=' not in s:
            sys.exit('unitypackage_audit: --map cần dạng <tiền tố gói>=<tiền tố dự án>, nhận "%s"' % s)
        a, b = (x.strip().strip('/') for x in s.split('=', 1))
        maps.append((a, b))
    return sorted(maps, key=lambda m: -len(m[0]))


def map_path(path, maps):
    for a, b in maps:
        if path == a or path.startswith(a + '/'):
            return b + path[len(a):]
    return None


def safe_target(project, rel):
    """Đường dẫn tuyệt đối trong project/Assets, hoặc None khi rel thoát ra ngoài (.., đường dẫn tuyệt đối)."""
    if os.path.isabs(rel) or '..' in rel.replace('\\', '/').split('/'):
        return None
    base = os.path.realpath(os.path.join(project, 'Assets'))
    full = os.path.realpath(os.path.join(project, rel))
    return full if full.startswith(base + os.sep) else None


def place(report, project, maps, write, out=print):
    """Ghi phần gốc cần ra dự án theo --map, giữ guid của gói (.meta đi kèm), không qua hộp thoại import.
    Chỉ ghi mục `mới`; mục `giống` bỏ qua vì dự án đã có cùng guid. Mọi nhãn khác, THIẾU, đích đã có file thì dừng trước khi
    ghi byte nào: gói là dữ liệu ngoài, ghi một nửa rồi dừng còn tệ hơn không ghi."""
    entries, status, by_guid, paths = report['entries'], report['status'], report['by_guid'], report['paths']
    plan, problems = [], []
    if report['missing']:
        problems.append('gốc trỏ %d guid không có trong gói lẫn dự án (THIẾU ở trên)' % len(report['missing']))
    for g in entries:
        if g not in report['need'] or entries[g].is_dir:
            continue
        e = entries[g]
        st, where = status[g]
        if st == 'giống':
            out('  bỏ qua  dự án đã có  %s' % (where or e.path))
            continue
        # trùng đường dẫn khác guid: guid chưa có, chỉ đường dẫn gốc của gói vướng; đích sau --map được soát riêng ở dưới
        if st not in ('mới', 'trùng đường dẫn khác guid'):
            problems.append('%s: %s' % (st, e.path))
            continue
        if not e.meta:
            problems.append('gói thiếu .meta: %s' % e.path)
            continue
        if g in report['broken'] and report['broken'][g][2]:
            problems.append('gãy tham chiếu: %s' % e.path)
            continue
        rel = map_path(e.path, maps)
        if rel is None:
            problems.append('không --map nào khớp %s' % e.path)
            continue
        full = safe_target(project, rel)
        if full is None:
            problems.append('đích ra ngoài Assets/: %s → %s' % (e.path, rel))
            continue
        if os.path.exists(full) or os.path.exists(full + '.meta') or rel in paths:
            problems.append('đích đã có file: %s' % rel)
            continue
        plan.append((e, rel, full))
    dests = [rel.lower() for _, rel, _ in plan]
    if len(set(dests)) != len(dests):
        problems.append('hai mục gói ghi vào cùng một đích')
    out('')
    out('đặt vào dự án: %d file%s' % (len(plan), '' if write else ' (chạy thử; thêm --write để ghi)'))
    for e, rel, _ in plan:
        out('  %s  ←  %s' % (rel, e.path))
    if problems:
        out('không ghi gì, %d chỗ phải xử lý trước:' % len(problems))
        for p in problems:
            out('  ' + p)
        return False
    if write:
        for e, rel, full in plan:
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, 'wb') as fh:
                fh.write(e.asset)
            with open(full + '.meta', 'wb') as fh:
                fh.write(e.meta)
        out('đã ghi %d file kèm .meta; quay lại Editor để Unity import (thư mục mới tự sinh .meta)' % len(plan))
    return True


# ---------------------------------------------------------------- selftest

def selftest():
    import tempfile
    tmp = tempfile.mkdtemp(prefix='unitypackage_audit_')
    proj = os.path.join(tmp, 'proj')

    def guid(n):
        return ('%032x' % n)

    def write_project(rel, data, g):
        full = os.path.join(proj, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'wb') as fh:
            fh.write(data)
        with open(full + '.meta', 'w', encoding='utf-8') as fh:
            fh.write('fileFormatVersion: 2\nguid: %s\n' % g)

    def yaml(*refs):
        body = b'%YAML 1.1\n--- !u!1 &1\n'
        for r in refs:
            body += b'  m_Ref: {fileID: 2100000, guid: ' + r.encode() + b', type: 2}\n'
        return body

    g_prefab, g_mat, g_tex, g_script, g_same, g_diff, g_new, g_dir, g_lib = (guid(i) for i in range(1, 10))
    g_old, g_use, g_twin_ours, g_twin_pkg = (guid(i) for i in range(10, 14))
    g_registry = 'ab' * 16
    builtin = '0000000000000000f000000000000000'
    # dự án: script của thư viện có sẵn, một file thư viện giống, một file khác bản, một file trùng đường dẫn khác guid
    write_project('Assets/Lib/Runtime/Comp.cs', b'class Comp {}\r\n', g_script)
    write_project('Assets/Lib/Runtime/Same.cs', b'class Same {}\r\n', g_same)
    write_project('Assets/Lib/Runtime/Diff.cs', b'class Diff { int v = 2; }\n', g_diff)
    write_project('Assets/Lib/Readme.txt', b'cu', guid(99))
    write_project('Assets/MyFX/glow.png', b'\x89PNG....', g_tex)
    write_project('Library/PackageCache/com.vendor.fx@1.0.0/Shaders/Lit.shader', b'Shader "Lit" {}', g_registry)
    # prefab đang dùng mà hoạ sĩ xuất lại đổi hết fileID; prefab dự án lồng nó giữ override trỏ fileID 11 và m_SourcePrefab
    write_project('Assets/MyFX/Old.prefab', b'%YAML 1.1\n--- !u!1 &10\n  m_Name: Old\n--- !u!198 &11\n  looping: 1\n', g_old)
    write_project('Assets/Game/Use.prefab', ('%%YAML 1.1\n--- !u!1001 &1\n    - target: {fileID: 11, guid: %s, type: 3}\n'
                                             '  m_SourcePrefab: {fileID: 100100000, guid: %s, type: 3}\n' % (g_old, g_old)).encode(), g_use)
    write_project('Assets/MyFX/Twin.prefab', b'%YAML 1.1\n--- !u!1 &1\n', g_twin_ours)

    pkg = [
        (g_dir, 'Assets/FX', None),
        (g_prefab, 'Assets/FX/Win.prefab', yaml(g_mat, g_script, builtin, g_registry)),
        (g_mat, 'Assets/FX/Glow.mat', yaml(g_tex)),
        (g_tex, 'Assets/FX/glow.png', b'\x89PNG....'),
        (g_script, 'Assets/Lib/Runtime/Comp.cs', b'class Comp {}\n'),
        (g_same, 'Assets/Lib/Runtime/Same.cs', b'class Same {}\n'),
        (g_diff, 'Assets/Lib/Runtime/Diff.cs', b'class Diff { int v = 1; }\n'),
        (g_new, 'Assets/Lib/Examples/Demo.cs', b'class Demo {}\n'),
        (g_lib, 'Assets/Lib/Readme.txt', b'moi'),
        (g_old, 'Assets/FX/Old.prefab', b'%YAML 1.1\n--- !u!1 &20\n  m_Name: Old\n--- !u!198 &21\n  looping: 0\n'),
        (g_twin_pkg, 'Assets/FX/Twin.prefab', b'%YAML 1.1\n--- !u!1 &1\n  m_Name: Twin\n'),
    ]
    package = os.path.join(tmp, 'fx.unitypackage')
    with tarfile.open(package, 'w:gz') as tar:
        def add(name, data):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        for g, path, data in pkg:
            add('%s/pathname' % g, (path + '\n00').encode())
            add('%s/asset.meta' % g, ('fileFormatVersion: 2\nguid: %s\n' % g).encode())
            if data is not None:
                add('%s/asset' % g, data)

    lines = []
    r = audit(package, proj, [], False, out=lines.append)
    st = {r['entries'][g].path: s for g, (s, _) in r['status'].items()}
    need = {r['entries'][g].path for g in r['need']}
    fails = []

    def check(cond, msg):
        print('  %s %s' % ('ok  ' if cond else 'SAI ', msg))
        if not cond:
            fails.append(msg)

    check(need == {'Assets/FX', 'Assets/FX/Win.prefab', 'Assets/FX/Glow.mat', 'Assets/FX/glow.png', 'Assets/Lib/Runtime/Comp.cs',
                   'Assets/FX/Old.prefab', 'Assets/FX/Twin.prefab'},
          'gốc kéo theo prefab, material, texture, script và thư mục cha (%s)' % ', '.join(sorted(need)))
    check(st['Assets/Lib/Runtime/Comp.cs'] == 'giống', 'script khác mỗi CRLF là giống (%s)' % st['Assets/Lib/Runtime/Comp.cs'])
    check(st['Assets/Lib/Runtime/Diff.cs'] == 'khác bản', 'file thư viện khác nội dung là khác bản (%s)' % st['Assets/Lib/Runtime/Diff.cs'])
    check(st['Assets/Lib/Examples/Demo.cs'] == 'mới', 'file chưa có là mới (%s)' % st['Assets/Lib/Examples/Demo.cs'])
    check(st['Assets/Lib/Readme.txt'] == 'trùng đường dẫn khác guid', 'cùng đường dẫn khác guid (%s)' % st['Assets/Lib/Readme.txt'])
    check(r['builtin'] == {builtin} and not r['missing'], 'guid dựng sẵn không tính là thiếu')
    check(g_registry in r['in_project'], 'asset của package trong Library/PackageCache là dự án đã có')
    tex = r['status'][g_tex]
    check(tex == ('giống', 'Assets/MyFX/glow.png'), 'file đã dời chỗ trong dự án vẫn so nội dung, báo chỗ mới (%s)' % (tex,))
    check(any('khác bản' in l and 'Diff.cs' in l for l in lines), 'cảnh báo file khác bản ngoài gốc')
    check(r['broken'].get(g_old) == (0, 2, [('Assets/Game/Use.prefab', '11')]),
          'prefab khác bản đổi hết fileID: 0/2 trùng, gãy override fileID 11, m_SourcePrefab không tính (%s)' % (r['broken'].get(g_old),))
    check(any('GÃY 1 tham chiếu' in l and 'Old.prefab' in l for l in lines) and any('Use.prefab (1 chỗ)' in l for l in lines),
          'dòng prefab gãy và file dự án bị gãy được in')
    check(any('Twin.prefab' in l and 'cùng tên ở Assets/MyFX/Twin.prefab' in l for l in lines),
          'prefab mới trùng tên prefab dự án khác guid được báo')
    check(not any('cùng tên' in l for l in lines if '/Win.prefab' in l), 'prefab mới không trùng tên thì không báo')
    r2 = audit(package, proj, ['Glow.mat'], False, out=lambda *_: None)
    need2 = {r2['entries'][g].path for g in r2['need']}
    check(need2 == {'Assets/FX', 'Assets/FX/Glow.mat', 'Assets/FX/glow.png'}, '--root chọn gốc theo chuỗi (%s)' % ', '.join(sorted(need2)))

    # place: Win.prefab kéo theo Glow.mat (mới), glow.png và Comp.cs (giống: dự án đã có cùng guid)
    quiet = lambda *_: None
    def placed(rel):
        return os.path.exists(os.path.join(proj, rel))
    def run_place(roots, maps, write):
        return place(audit(package, proj, roots, False, out=quiet), proj, parse_maps(maps), write, out=quiet)
    check(not run_place([], ['Assets/FX=Assets/Game/FX'], True) and not placed('Assets/Game/FX/Win.prefab'),
          'gốc kéo theo mục khác bản thì không ghi file nào')
    check(run_place(['Win.prefab'], ['Assets/FX=Assets/Game/FX'], False) and not placed('Assets/Game/FX'),
          'thiếu --write chỉ in kế hoạch, không ghi')
    check(not run_place(['Win.prefab'], ['Assets/Nope=Assets/X'], True), 'mục mới không --map nào khớp thì dừng')
    check(not run_place(['Win.prefab'], ['Assets/FX=../escape'], True) and not os.path.exists(os.path.join(tmp, 'escape')),
          'đích ra ngoài Assets/ thì dừng')
    write_project('Assets/Game/FX2/Win.prefab', b'cu', guid(50))
    check(not run_place(['Win.prefab'], ['Assets/FX=Assets/Game/FX2'], True) and not placed('Assets/Game/FX2/Glow.mat'),
          'một đích đã có file thì không ghi cả mục khác')
    ok = run_place(['Win.prefab'], ['Assets/FX=Assets/Game/FX'], True)
    with open(os.path.join(proj, 'Assets/Game/FX/Glow.mat.meta'), encoding='utf-8') as fh:
        meta_ok = ('guid: %s' % g_mat) in fh.read()
    check(ok and placed('Assets/Game/FX/Win.prefab') and meta_ok and not placed('Assets/Game/FX/glow.png'),
          'ghi mục mới theo --map, .meta giữ guid gói, mục giống bỏ qua')
    check(run_place(['Win.prefab'], ['Assets/FX=Assets/Game/FX'], True), 'chạy lại sau khi đặt: mọi mục đã giống, không lỗi')
    if fails:
        sys.exit('selftest: %d phép kiểm sai' % len(fails))
    print('selftest: mọi phép kiểm khớp đáp án dựng sẵn')


def main():
    if len(sys.argv) == 2 and sys.argv[1] == 'selftest':
        selftest()
        return
    p = argparse.ArgumentParser(description='Soát .unitypackage trước khi import. Xem docs/Editor/UnityPackageAudit.md.')
    p.add_argument('package')
    p.add_argument('--project', default=None, help='thư mục gốc dự án (chứa Assets/); bỏ trống thì chỉ liệt kê gói')
    p.add_argument('--root', action='append', default=[], help='chuỗi nằm trong đường dẫn của gốc cần dùng; lặp cờ cho nhiều gốc. Mặc định mọi prefab, scene')
    p.add_argument('--list', action='store_true', help='in mọi file không cần cho gốc')
    p.add_argument('--map', action='append', default=[],
                   help='<tiền tố gói>=<tiền tố dự án>: đặt phần gốc cần vào dự án theo ánh xạ, giữ guid; lặp cờ cho nhiều thư mục')
    p.add_argument('--write', action='store_true', help='cùng --map: ghi thật; thiếu thì chỉ in kế hoạch')
    a = p.parse_args()
    project = os.path.abspath(a.project) if a.project else None
    if project and not os.path.isdir(os.path.join(project, 'Assets')):
        sys.exit('unitypackage_audit: %s không có thư mục Assets' % project)
    if (a.map or a.write) and not (project and a.map):
        sys.exit('unitypackage_audit: đặt vào dự án cần cả --project và --map')
    report = audit(a.package, project, a.root, a.list)
    if a.map and not place(report, project, parse_maps(a.map), a.write):
        sys.exit(1)


if __name__ == '__main__':
    main()
