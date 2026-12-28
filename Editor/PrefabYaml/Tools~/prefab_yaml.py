"""Ghép và kiểm prefab Unity ở mức YAML, không cần Unity: chép cây object giữa hai prefab, xoá cây, đổi field, kiểm cây.

CLI:
  prefab_yaml.py check  <prefab>...
  prefab_yaml.py graft  <dst> <src> <src_object> <dst_parent> [--index N]   ghi đè dst tại chỗ rồi check
  prefab_yaml.py remove <prefab> <object>                                   ghi đè tại chỗ rồi check
  prefab_yaml.py copy   <dst> <src> --class <!u!> [--class …]               chép component theo tên GameObject, giữ fileID dst
  prefab_yaml.py overrides <prefab|scene>... [--base HEAD]                   override của PrefabInstance mất, đổi, thêm so với mốc git
  prefab_yaml.py path   <prefab|scene> <object>...                          đường dẫn Hierarchy của mọi object mang tên đó
  prefab_yaml.py rects <prefab> [--root-size W H]   chỉ đọc: cỡ, vị trí rect theo % khung gốc và % cha
  prefab_yaml.py material <mat>...                  chỉ đọc: m_Floats, m_Colors, guid shader
  prefab_yaml.py particles <prefab>                 chỉ đọc: số liệu ParticleSystem
  prefab_yaml.py clip <anim>...                     chỉ đọc: sample rate, độ dài, thời điểm khoá mỗi curve
  prefab_yaml.py selftest                           kiểm copy, overrides, path và các lệnh đọc (fixture Tests/PrefabYaml~)

<object> là tên GameObject (duy nhất trong prefab) hoặc tên PrefabInstance lồng (m_Name override).
Ghép kèm sửa field thì import module này trong một script ngắn: Prefab, check (chi tiết ở docs/Editor/PrefabYaml.md).
Mã thoát: 0 sạch · 1 check báo lỗi · 2 dùng sai hoặc tên không tìm thấy.
"""
import argparse
import os
import re
import subprocess
import sys

HEADER = re.compile(r'^--- !u!(\d+) &(-?\d+)( stripped)?$', re.M)
TRANSFORM_CLASSES = ('4', '224')  # Transform, RectTransform


def yaml_scalar(raw):
    """Giá trị vô hướng như Unity ghi: tên bắt đầu bằng ký tự đặc biệt (`*`, `[`) được bọc nháy."""
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    if len(raw) >= 2 and raw[0] == raw[-1] == '"':
        return raw[1:-1].replace('\\"', '"').replace('\\\\', '\\')
    return raw


class Doc:
    def __init__(self, cls, fid, stripped, body):
        self.cls, self.fid, self.stripped, self.body = cls, fid, stripped, body

    def text(self):
        return f"--- !u!{self.cls} &{self.fid}{' stripped' if self.stripped else ''}\n{self.body}"


class Prefab:
    def __init__(self, text):
        heads = list(HEADER.finditer(text))
        self.preamble = text[:heads[0].start()]
        self.docs = []
        for i, h in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            body = text[h.end() + 1:end]
            self.docs.append(Doc(h.group(1), h.group(2), bool(h.group(3)), body))
        self.by = {d.fid: d for d in self.docs}

    @classmethod
    def load(cls, path):
        with open(path, encoding='utf-8') as f:
            return cls(f.read())

    def save(self, path):
        # Unity ghi YAML bằng LF trên mọi nền tảng.
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(self.text())

    def text(self):
        return self.preamble + ''.join(d.text() for d in self.docs)

    # ---- tra cứu
    def go_named(self, name):
        hits = [d for d in self.docs if d.cls == '1' and re.search(r'^  m_Name: ' + re.escape(name) + r'$', d.body, re.M)]
        assert len(hits) == 1, f"'{name}': {len(hits)} GameObject"
        return hits[0]

    def instance_named(self, name):
        hits = [d for d in self.docs if d.cls == '1001'
                and re.search(r'propertyPath: m_Name\n\s+value: ' + re.escape(name) + r'\n', d.body)]
        assert len(hits) == 1, f"instance '{name}': {len(hits)}"
        return hits[0]

    def stripped_of(self, instance, cls=TRANSFORM_CLASSES):
        """Doc stripped (mặc định là transform gốc) mà PrefabInstance `instance` sinh ra trong prefab này."""
        marker = f'm_PrefabInstance: {{fileID: {instance.fid}}}'
        hits = [d for d in self.docs if d.stripped and d.cls in cls and marker in d.body]
        assert hits, f'instance {instance.fid}: không có doc stripped lớp {cls}'
        return hits[0]

    def transform_named(self, name):
        """Transform của GameObject tên `name`, hoặc transform gốc của PrefabInstance lồng tên `name`."""
        gos = [d for d in self.docs if d.cls == '1' and re.search(r'^  m_Name: ' + re.escape(name) + r'$', d.body, re.M)]
        if len(gos) == 1:
            return self.transform_of(gos[0])
        assert not gos, f"'{name}': {len(gos)} GameObject"
        instances = [d for d in self.docs if d.cls == '1001'
                     and re.search(r'propertyPath: m_Name\n\s+value: ' + re.escape(name) + r'\n', d.body)]
        assert len(instances) == 1, f"'{name}': {len(instances)} PrefabInstance, 0 GameObject"
        return self.stripped_of(instances[0])

    def transform_of(self, go):
        for c in re.findall(r'component: \{fileID: (-?\d+)\}', go.body):
            if self.by[c].cls in TRANSFORM_CLASSES:
                return self.by[c]
        raise AssertionError(f'no transform for {go.fid}')

    def component_of(self, go, cls):
        """Component đầu tiên lớp `cls` (số !u!, vd '212' SpriteRenderer, '114' MonoBehaviour) của GameObject."""
        return next(self.by[c] for c in re.findall(r'component: \{fileID: (-?\d+)\}', go.body) if self.by[c].cls == cls)

    def name_of(self, tr):
        """Tên hiện ở Hierarchy của transform; transform stripped lấy m_Name override của instance (không có thì guid prefab)."""
        if not tr.stripped:
            go = self.by[re.search(r'm_GameObject: \{fileID: (-?\d+)\}', tr.body).group(1)]
            return yaml_scalar(re.search(r'^  m_Name: (.*)$', go.body, re.M).group(1))
        pi = self.by[re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', tr.body).group(1)]
        m = re.search(r'propertyPath: m_Name\n\s+value: (.*)\n', pi.body)
        name = yaml_scalar(m.group(1)) if m else '<prefab ' + re.search(r'm_SourcePrefab: \{[^}]*guid: (\w{8})', pi.body).group(1) + '>'
        # instance có nhiều doc stripped khi file thêm object dưới con của nó; tên con nằm ở prefab nguồn, không có ở đây
        roots = [d for d in self.docs if d.stripped and d.cls in TRANSFORM_CLASSES and f'm_PrefabInstance: {{fileID: {pi.fid}}}' in d.body]
        return name if len(roots) == 1 else f'{name}/?&{tr.fid}'

    def path_of(self, tr):
        names = []
        while tr is not None:
            names.append(self.name_of(tr))
            tr = self.parent_of(tr)
        return '/'.join(reversed(names))

    def transforms_matching(self, name):
        """Mọi transform có tên `name`: của GameObject, và transform gốc của PrefabInstance lồng đặt m_Name bằng `name`."""
        hits = [d for d in self.docs if d.cls in TRANSFORM_CLASSES and not d.stripped and self.name_of(d) == name]
        for pi in self.docs:
            m = pi.cls == '1001' and re.search(r'propertyPath: m_Name\n\s+value: (.*)\n', pi.body)
            if m and yaml_scalar(m.group(1)) == name:
                hits.append(self.stripped_of(pi))
        return hits

    def children(self, tr):
        m = re.search(r'  m_Children:\n((?:  - \{fileID: -?\d+\}\n)*)', tr.body)
        return re.findall(r'fileID: (-?\d+)', m.group(1)) if m else []

    def father(self, tr):
        return re.search(r'  m_Father: \{fileID: (-?\d+)\}', tr.body).group(1)

    def subtree(self, tr):
        """fileID của transform tr, GameObject, component, và cả cây con (kể cả nested PrefabInstance)."""
        ids = []
        if tr.stripped:
            pi = re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', tr.body).group(1)
            ids.append(pi)
            ids += [d.fid for d in self.docs if d.stripped and f'm_PrefabInstance: {{fileID: {pi}}}' in d.body]
            for d in self.docs:
                if d.cls == '1001' and d.fid != pi:
                    p = re.search(r'm_TransformParent: \{fileID: (-?\d+)\}', d.body).group(1)
                    if p in ids:
                        raise AssertionError('nested instance trong instance: chưa hỗ trợ')
            return ids
        go = self.by[re.search(r'm_GameObject: \{fileID: (-?\d+)\}', tr.body).group(1)]
        ids.append(go.fid)
        ids += re.findall(r'component: \{fileID: (-?\d+)\}', go.body)
        for c in self.children(tr):
            ids += self.subtree(self.by[c])
        return ids

    # ---- sửa
    def set_children(self, tr, kids):
        block = '  m_Children:' + ('\n' + '\n'.join(f'  - {{fileID: {k}}}' for k in kids) if kids else ' []')
        tr.body, n = re.subn(r'  m_Children:(?: \[\])?\n(?:  - \{fileID: -?\d+\}\n)*', block + '\n', tr.body, count=1)
        assert n == 1

    def set_father(self, tr, father):
        if tr.stripped:
            pi = self.by[re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', tr.body).group(1)]
            pi.body, n = re.subn(r'm_TransformParent: \{fileID: -?\d+\}', f'm_TransformParent: {{fileID: {father}}}', pi.body)
        else:
            tr.body, n = re.subn(r'  m_Father: \{fileID: -?\d+\}', f'  m_Father: {{fileID: {father}}}', tr.body)
        assert n == 1

    def parent_of(self, tr):
        if tr.stripped:
            pi = self.by[re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', tr.body).group(1)]
            return self.by.get(re.search(r'm_TransformParent: \{fileID: (-?\d+)\}', pi.body).group(1))
        return self.by.get(self.father(tr))

    def remove_subtree(self, tr):
        ids = set(self.subtree(tr))
        parent = self.parent_of(tr)
        if parent is not None:
            self.set_children(parent, [k for k in self.children(parent) if k != tr.fid])
        self.docs = [d for d in self.docs if d.fid not in ids]
        self.by = {d.fid: d for d in self.docs}
        return ids

    def graft(self, src, src_tr, dst_parent_tr, index=None):
        """Chép cây src_tr của prefab src vào dưới dst_parent_tr, giữ fileID."""
        ids = src.subtree(src_tr)
        clash = [i for i in ids if i in self.by]
        assert not clash, f'fileID trùng: {clash}'
        anchor = self.docs.index(dst_parent_tr) + 1
        copies = [Doc(src.by[i].cls, i, src.by[i].stripped, src.by[i].body) for i in ids]
        self.docs[anchor:anchor] = copies
        self.by = {d.fid: d for d in self.docs}
        root = self.by[src_tr.fid]
        self.set_father(root, dst_parent_tr.fid)
        kids = self.children(dst_parent_tr)
        kids.insert(len(kids) if index is None else index, root.fid)
        self.set_children(dst_parent_tr, kids)
        return ids

    def replace_doc(self, src, fid):
        assert fid in self.by and fid in src.by
        self.by[fid].body = src.by[fid].body

    def components_by_name(self, classes):
        """{(tên GameObject, lớp, thứ tự trong lớp): doc} cho component lớp `classes`, cùng {tên: GameObject}. Tên trùng thì ném."""
        gos, comps = {}, {}
        for go in (d for d in self.docs if d.cls == '1'):
            name = re.search(r'^  m_Name: (.*)$', go.body, re.M).group(1)
            assert name not in gos, f"tên GameObject '{name}' trùng: ghép theo tên không chắc"
            gos[name] = go
            seen = {}
            for c in re.findall(r'component: \{fileID: (-?\d+)\}', go.body):
                d = self.by[c]
                if d.cls in classes:
                    comps[(name, d.cls, seen.get(d.cls, 0))] = d
                    seen[d.cls] = seen.get(d.cls, 0) + 1
        return gos, comps

    def copy_components(self, src, classes):
        """Chép body component lớp `classes` từ src sang prefab này, ghép theo tên GameObject, giữ fileID của prefab này.
        Dùng khi hoạ sĩ xuất lại prefab đổi hết fileID: import đè làm rơi override và ô tham chiếu của prefab lồng nó.
        fileID nội bộ trong body (m_GameObject, component khác của cùng cây) đổi sang fileID tương ứng; ref không ghép được thì ném."""
        dst_gos, dst_comps = self.components_by_name(classes)
        src_gos, src_comps = src.components_by_name(classes)
        fid_map = {src_gos[n].fid: dst_gos[n].fid for n in src_gos if n in dst_gos}
        fid_map.update({src_comps[k].fid: dst_comps[k].fid for k in src_comps if k in dst_comps})
        copied = []
        for key in sorted(k for k in src_comps if k in dst_comps):
            def remap(m):
                fid = m.group(1)
                assert fid == '0' or fid in fid_map, f"{key[0]}: body trỏ fileID {fid} không ghép được theo tên"
                return f'{{fileID: {fid_map.get(fid, fid)}}}'
            dst_comps[key].body = re.sub(r'\{fileID: (-?\d+)\}', remap, src_comps[key].body)
            copied.append(key)
        return copied, sorted(set(src_comps) - set(dst_comps)), sorted(set(dst_comps) - set(src_comps))

    @staticmethod
    def _key_line(key):
        """Regex dòng 'key: …'. Key kèm thụt lề thì khớp đúng mức thụt đó (chọn tầng); key trần khớp mọi mức thụt."""
        name = key.lstrip(' ')
        indent = re.escape(key[:len(key) - len(name)]) if name != key else r'[ \t]*'
        return r'^(' + indent + r')' + re.escape(name) + r': .*'

    def set_line(self, doc, key, value):
        """Đổi dòng 'key: ...' đầu tiên trong doc."""
        name = key.lstrip(' ')
        doc.body, n = re.subn(self._key_line(key) + '$', lambda m: f'{m.group(1)}{name}: {value}', doc.body,
                              count=1, flags=re.M)
        assert n == 1, f'{key}: {n}'

    def delete_line(self, doc, key):
        doc.body, n = re.subn(self._key_line(key) + r'\n', '', doc.body, count=1, flags=re.M)
        assert n == 1, f'{key}: {n}'

    def insert_after(self, doc, key, lines):
        m = re.search(self._key_line(key) + r'\n', doc.body, re.M)
        assert m, key
        doc.body = doc.body[:m.end()] + ''.join(line + '\n' for line in lines) + doc.body[m.end():]


def check(p, label):
    """fileID không trùng · m_Children ↔ m_Father khớp · mọi {fileID: X} không kèm guid trỏ vào doc có thật."""
    errors = []
    seen = set()
    for d in p.docs:
        if d.fid in seen:
            errors.append(f'trùng fileID {d.fid}')
        seen.add(d.fid)
    for d in p.docs:
        if d.cls in TRANSFORM_CLASSES and not d.stripped:
            for c in p.children(d):
                if c not in p.by:
                    errors.append(f'{d.fid} có con {c} không tồn tại')
                    continue
                cd = p.by[c]
                if cd.stripped:
                    pi = p.by[re.search(r'm_PrefabInstance: \{fileID: (-?\d+)\}', cd.body).group(1)]
                    par = re.search(r'm_TransformParent: \{fileID: (-?\d+)\}', pi.body).group(1)
                else:
                    par = p.father(cd)
                if par != d.fid:
                    errors.append(f'con {c} của {d.fid} lại khai cha {par}')
            f = p.father(d)
            if f != '0' and (f not in p.by or d.fid not in p.children(p.by[f])):
                errors.append(f'{d.fid} khai cha {f} nhưng cha không liệt kê nó')
    for d in p.docs:
        for ref in re.findall(r'\{fileID: (-?\d+)\}', d.body):
            if ref != '0' and ref not in p.by:
                errors.append(f'{d.fid} trỏ fileID {ref} không có')
    for d in p.docs:
        if d.cls == '1001':
            par = re.search(r'm_TransformParent: \{fileID: (-?\d+)\}', d.body).group(1)
            if par != '0' and par not in p.by:
                errors.append(f'instance {d.fid} gắn vào {par} không có')
    print(f'[{label}] {len(p.docs)} doc, {len(errors)} lỗi')
    for e in errors[:20]:
        print('  ', e)
    return not errors


# value dài Unity gập sang dòng sau, thụt sâu hơn khoá.
MOD_ENTRY = re.compile(r'^    - target: (\{[^}]*\})\n      propertyPath: ([^\n]*)\n      value:([^\n]*(?:\n {8,}[^\n]*)*)\n'
                       r'      objectReference: (\{[^}]*\})', re.M)


def overrides_of(p):
    """{(instance, target, propertyPath): (value, objectReference)} của mọi PrefabInstance; instance gọi bằng m_Name override nếu có."""
    found = {}
    for d in p.docs:
        if d.cls != '1001':
            continue
        entries = MOD_ENTRY.findall(d.body)
        names = [v.strip() for _, path, v, _ in entries if path == 'm_Name']
        who = f'{names[0]} &{d.fid}' if names else f'&{d.fid}'
        for target, path, value, ref in entries:
            found[(who, target, path)] = (' '.join(value.split()), ref)
    return found


def override_changes(old_text, new_text):
    """So override theo tập khoá, không theo diff dòng: dời chỗ, đổi thứ tự không tính; trả (mất, đổi, thêm)."""
    old = overrides_of(Prefab(old_text.replace('\r\n', '\n')))
    new = overrides_of(Prefab(new_text.replace('\r\n', '\n')))
    lost = sorted((k, old[k]) for k in old.keys() - new.keys())
    changed = sorted((k, old[k], new[k]) for k in old.keys() & new.keys() if old[k] != new[k])
    added = sorted((k, new[k]) for k in new.keys() - old.keys())
    return lost, changed, added


def overrides(path, base):
    folder, name = os.path.split(os.path.abspath(path))
    shown = subprocess.run(['git', 'show', f'{base}:./{name}'], cwd=folder, capture_output=True)
    old_text = shown.stdout.decode('utf-8') if shown.returncode == 0 else '%YAML 1.1\n--- !u!1 &0\n'
    with open(path, encoding='utf-8') as f:
        lost, changed, added = override_changes(old_text, f.read())
    short = lambda t: re.sub(r'guid: (\w{8})\w*', r'\1', t)
    print(f'[{path}] so với {base}: {len(lost)} mất · {len(changed)} đổi · {len(added)} thêm')
    for (who, target, prop), (value, ref) in lost:
        print(f'  - {who} {short(target)} {prop} = {value or short(ref)}')
    for (who, target, prop), was, now in changed:
        print(f'  ~ {who} {short(target)} {prop}: {was[0] or short(was[1])} → {now[0] or short(now[1])}')
    for (who, target, prop), (value, ref) in added:
        print(f'  + {who} {short(target)} {prop} = {value or short(ref)}')
    return not lost


# ---- đọc số liệu (rects, material, particles, clip): chỉ đọc, hàm trả dữ liệu, CLI in
MISSING = '—'
CURVE_LISTS = ('m_FloatCurves', 'm_PositionCurves', 'm_ScaleCurves', 'm_EulerCurves', 'm_RotationCurves')
# LayoutGroup nào cũng có m_ChildAlignment; fitter khác 0 (Unconstrained, None) là đang đặt cỡ.
LAYOUT_GROUP = r'^  m_ChildAlignment:'
SIZE_FITTER = r'^  m_(?:HorizontalFit|VerticalFit): [12]$|^  m_AspectMode: [1-4]$'
FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'Tests', 'PrefabYaml~')


def field(body, key, indent='  '):
    """Giá trị dòng '{indent}key: …' đầu tiên đúng mức thụt, hoặc None."""
    m = re.search('^' + indent + re.escape(key) + r':[ ]?(.*)$', body, re.M)
    return m.group(1).strip() if m else None


def section(body, key, indent='  '):
    """Thân khối '{indent}key:': các dòng thụt sâu hơn và mục '- ' cùng mức; '' khi không có khối."""
    m = re.search('^' + indent + re.escape(key) + r':[^\n]*\n((?:' + indent + r'[ -][^\n]*\n)*)', body, re.M)
    return m.group(1) if m else ''


def list_items(block, indent):
    """Tách khối danh sách thành từng mục bắt đầu bằng '{indent}- '."""
    starts = [m.start() for m in re.finditer('^' + indent + '- ', block, re.M)]
    return [block[a:b] for a, b in zip(starts, starts[1:] + [len(block)])]


def inline_map(text):
    """'{x: 0, y: 0.5}' → {'x': 0.0, 'y': 0.5}."""
    return {k: float(v) for k, v in re.findall(r'(\w+): ([^,}]+)', text)}


def vec2(body, key):
    v = inline_map(field(body, key))
    return v['x'], v['y']


def show(value):
    return MISSING if value is None else value


def num(value):
    return MISSING if value is None else f'{round(value, 1):g}'


def pct(part, whole):
    return 100 * part / whole if whole else None


def components(p, tr):
    """Các doc component của GameObject mang transform tr (không stripped)."""
    go = p.by[re.search(r'm_GameObject: \{fileID: (-?\d+)\}', tr.body).group(1)]
    return [p.by[c] for c in re.findall(r'component: \{fileID: (-?\d+)\}', go.body)]


def layout_driven(p, tr):
    """True khi LayoutGroup của cha, hoặc ContentSizeFitter, AspectRatioFitter của chính nó đặt rect: YAML giữ số cũ."""
    parent = p.parent_of(tr)
    above = components(p, parent) if parent is not None else []
    return (any(re.search(LAYOUT_GROUP, d.body, re.M) for d in above)
            or any(re.search(SIZE_FITTER, d.body, re.M) for d in components(p, tr)))


def frame_size(p, root_size=None):
    """((w, h), nguồn) của khung gốc: --root-size, rồi CanvasScaler m_ReferenceResolution; (None, …) thì dùng sizeDelta gốc.
    CanvasScaler không co theo màn (m_UiScaleMode khác 1) vẫn lưu m_ReferenceResolution, thường là 800×600 mặc định, mà không dùng."""
    if root_size:
        return tuple(root_size), '--root-size'
    for d in p.docs:
        if field(d.body, 'm_ReferenceResolution') and field(d.body, 'm_UiScaleMode') == '1':
            return vec2(d.body, 'm_ReferenceResolution'), 'CanvasScaler m_ReferenceResolution'
    return None, 'sizeDelta của từng gốc'


def place_rect(body, parent_w, parent_h):
    """(trái, dưới, rộng, cao) trong toạ độ cha, gốc ở góc dưới trái. Bỏ qua scale và xoay."""
    amin, amax = vec2(body, 'm_AnchorMin'), vec2(body, 'm_AnchorMax')
    size_delta, pivot, offset = vec2(body, 'm_SizeDelta'), vec2(body, 'm_Pivot'), vec2(body, 'm_AnchoredPosition')
    out = []
    for i, parent in enumerate((parent_w, parent_h)):
        span = (amax[i] - amin[i]) * parent
        size = span + size_delta[i]
        pivot_at = amin[i] * parent + span * pivot[i] + offset[i]
        out.append((pivot_at - size * pivot[i], size))
    return out[0][0], out[1][0], out[0][1], out[1][1]


def walk_rects(p, tr, parent_box, frame, prefix, rows, top=False, scale=(1, 1)):
    """Thêm vào rows một dòng cho tr rồi đệ quy con; parent_box = (trái, dưới, rộng, cao) của cha trong toạ độ khung.
    `scale` cộng dồn từ gốc rect; cỡ và tâm không nhân nó, để đọc được đúng số ghi trong prefab."""
    path = f'{prefix}/{p.name_of(tr)}' if prefix else p.name_of(tr)
    if tr.stripped or tr.cls != '224':
        rows.append({'path': path, 'kind': 'nested' if tr.stripped else 'transform'})
        return
    left, bottom, pw, ph = parent_box
    if top and any(d.cls == '223' for d in components(p, tr)):  # Canvas gốc: Unity đặt rect bằng khung, YAML giữ cỡ lúc lưu
        x, y, w, h = 0, 0, frame[0], frame[1]
    else:
        x, y, w, h = place_rect(tr.body, pw, ph)
        own = inline_map(field(tr.body, 'm_LocalScale'))
        scale = (scale[0] * own['x'], scale[1] * own['y'])
    box = (left + x, bottom + y, w, h)
    rows.append({'path': path, 'kind': 'rect', 'size': (w, h), 'frame': frame, 'parent': (pw, ph),
                 'center': (box[0] + w / 2, frame[1] - box[1] - h / 2), 'parent_center': (x + w / 2, ph - y - h / 2),
                 'anchors': (vec2(tr.body, 'm_AnchorMin'), vec2(tr.body, 'm_AnchorMax')),
                 'pivot': vec2(tr.body, 'm_Pivot'), 'driven': layout_driven(p, tr), 'scale': scale})
    for c in p.children(tr):
        walk_rects(p, p.by[c], box, frame, path, rows, scale=scale)


def rect_rows(p, root_size=None):
    """(nguồn khung, dòng): mỗi GameObject dưới mọi RectTransform gốc một dòng; tâm đo từ góc trên trái."""
    frame, source = frame_size(p, root_size)
    rows = []
    for root in [d for d in p.docs if d.cls == '224' and not d.stripped]:
        parent = p.parent_of(root)
        if parent is not None and (parent.cls == '224' or parent.stripped):  # con thêm vào instance lồng: cha không đọc được
            continue
        own = frame or vec2(root.body, 'm_SizeDelta')
        prefix = p.path_of(parent) if parent is not None else ''
        walk_rects(p, root, (0, 0, own[0], own[1]), own, prefix, rows, top=True)
    return source, rows


def rect_line(row):
    if row['kind'] != 'rect':
        return row['path'] + ('  (nested, not resolved)' if row['kind'] == 'nested' else '  (Transform, không có rect)')
    (w, h), (fw, fh), (pw, ph) = row['size'], row['frame'], row['parent']
    (cx, cy), (px, py) = row['center'], row['parent_center']
    (amin, amax), pivot = row['anchors'], row['pivot']
    return (f"{row['path']}  {num(w)}×{num(h)} px · khung {num(pct(w, fw))}%×{num(pct(h, fh))}% · "
            f"cha {num(pct(w, pw))}%×{num(pct(h, ph))}% · tâm/khung {num(pct(cx, fw))}%,{num(pct(cy, fh))}% · "
            f"tâm/cha {num(pct(px, pw))}%,{num(pct(py, ph))}% · neo ({amin[0]:g},{amin[1]:g})-({amax[0]:g},{amax[1]:g})"
            f" pivot ({pivot[0]:g},{pivot[1]:g})" + (' · layout điều khiển' if row['driven'] else '')
            + (f" · scale {row['scale'][0]:.3g}×{row['scale'][1]:.3g} chưa nhân" if any(abs(s - 1) > 0.005 for s in row['scale']) else ''))


def rect_lines(p, root_size=None):
    source, rows = rect_rows(p, root_size)
    frames = {r['frame'] for r in rows if r['kind'] == 'rect'}
    head = f"khung gốc: {', '.join(f'{num(w)}×{num(h)}' for w, h in sorted(frames)) or MISSING} ({source})"
    return [head] + [rect_line(r) for r in rows]


def material_props(p):
    """{'name', 'shader' guid, 'floats' [(tên, chuỗi)], 'colors' [(tên, (r, g, b, a))]} của Material đầu tiên."""
    body = next(d for d in p.docs if d.cls == '21').body
    saved = section(body, 'm_SavedProperties')
    shader = re.search(r'^  m_Shader: \{fileID: -?\d+, guid: (\w+)', body, re.M)
    floats = re.findall(r'^    - (\w+): ([^{\n]+)$', section(saved, 'm_Floats', '    '), re.M)
    colors = re.findall(r'^    - (\w+): (\{.*\})$', section(saved, 'm_Colors', '    '), re.M)
    return {'name': field(body, 'm_Name'), 'shader': shader.group(1) if shader else None,
            'floats': [(n, v.strip()) for n, v in floats],
            'colors': [(n, tuple(inline_map(v)[k] for k in 'rgba')) for n, v in colors]}


def hex_color(rgba):
    """#rrggbbaa; kênh HDR ngoài 0..1 bị kẹp, số thô in kèm."""
    return '#' + ''.join(f'{round(min(max(c, 0), 1) * 255):02x}' for c in rgba)


def material_lines(p):
    props = material_props(p)
    lines = [f"{props['name']}  shader guid {show(props['shader'])}", f"m_Floats ({len(props['floats'])}):"]
    lines += [f'  {n} = {v}' for n, v in props['floats']] or [f'  {MISSING}']
    lines.append(f"m_Colors ({len(props['colors'])}):")
    lines += [f"  {n} = {hex_color(c)} ({', '.join(format(x, '.9g') for x in c)})" for n, c in props['colors']] or [f'  {MISSING}']
    return lines


def minmax(block):
    """MinMaxCurve thành chuỗi: hằng → scalar; hai hằng (state 3) → 'min–max'; đường cong → 'curve×scalar'."""
    state = re.search(r'^\s*minMaxState: (\d+)', block, re.M)
    scalar = re.search(r'^\s*scalar: (\S+)', block, re.M)
    if not state or not scalar:
        return MISSING
    if state.group(1) == '0':
        return scalar.group(1)
    if state.group(1) == '3':
        low = re.search(r'^\s*minScalar: (\S+)', block, re.M)
        return f"{low.group(1) if low else MISSING}–{scalar.group(1)}"
    return f"{'curve' if state.group(1) == '1' else '2 curve'}×{scalar.group(1)}"


def renderer_material(p, go):
    """guid vật liệu đầu tiên của ParticleSystemRenderer cùng GameObject, hoặc None."""
    # Một GameObject chỉ có một Renderer, nên m_Materials nào trên nó cũng là của ParticleSystemRenderer.
    bodies = ''.join(p.by[c].body for c in re.findall(r'component: \{fileID: (-?\d+)\}', go.body))
    m = re.search(r'^  m_Materials:\n  - \{fileID: -?\d+, guid: (\w+)', bodies, re.M)
    return m.group(1) if m else None


def particle_rows(p):
    """Một dict mỗi ParticleSystem khai trực tiếp (không stripped): đường dẫn và các số khởi tạo, phát."""
    rows = []
    for d in p.docs:
        if d.cls != '198' or d.stripped:
            continue
        go = p.by[re.search(r'm_GameObject: \{fileID: (-?\d+)\}', d.body).group(1)]
        # Các field này chỉ có một chỗ ở mức thụt 4 (trong InitialModule, EmissionModule): đọc thẳng từ doc.
        bursts = [(show(field(item, 'time', '      ')), minmax(section(item, 'countCurve', '      ')))
                  for item in list_items(section(d.body, 'm_Bursts', '    '), '    ')]
        rows.append({'path': p.path_of(p.transform_of(go)),
                     'duration': show(field(d.body, 'lengthInSec')), 'looping': show(field(d.body, 'looping')),
                     'startLifetime': minmax(section(d.body, 'startLifetime', '    ')),
                     'startSize': minmax(section(d.body, 'startSize', '    ')),
                     'startSpeed': minmax(section(d.body, 'startSpeed', '    ')),
                     'maxParticles': show(field(d.body, 'maxNumParticles', '    ')),
                     'rateOverTime': minmax(section(d.body, 'rateOverTime', '    ')),
                     'bursts': bursts, 'material': show(renderer_material(p, go))})
    return rows


def particle_line(row):
    bursts = ', '.join(f'{t}s×{n}' for t, n in row['bursts']) or MISSING
    return (f"{row['path']}  thời lượng {row['duration']}s · lặp {row['looping']} · sống {row['startLifetime']} · "
            f"cỡ {row['startSize']} · tốc {row['startSpeed']} · tối đa {row['maxParticles']} · "
            f"rate {row['rateOverTime']} · burst {bursts} · vật liệu {row['material']}")


def clip_rows(p):
    """Một dict mỗi AnimationClip: sample rate, start/stop, và mỗi curve (danh sách, path, attribute, thời điểm khoá)."""
    rows = []
    for d in p.docs:
        if d.cls != '74':
            continue
        curves = [(key, field(item, 'path', '    '), field(item, 'attribute', '    '),
                   re.findall(r'^ {8}time: (\S+)', item, re.M))
                  for key in CURVE_LISTS for item in list_items(section(d.body, key), '  ')]
        rows.append({'name': field(d.body, 'm_Name'), 'sampleRate': show(field(d.body, 'm_SampleRate')),
                     'start': show(field(d.body, 'm_StartTime', '    ')),
                     'stop': show(field(d.body, 'm_StopTime', '    ')), 'curves': curves})
    return rows


def clip_lines(row):
    lines = [f"{row['name']}  sample rate {row['sampleRate']} · {row['start']}–{row['stop']}s · {len(row['curves'])} curve"]
    for key, path, attribute, times in row['curves']:
        lines.append(f"  {key} {path or '(gốc)'}{' ' + attribute if attribute else ''}: khoá {', '.join(times)}")
    return lines


def selftest():
    """copy: ghép theo tên, đổi fileID nội bộ sang bản đích, giữ fileID đích, báo phần lệch, ném khi ref không ghép được.
    overrides: mất, đổi, thêm theo khoá; đổi thứ tự không báo.
    path: đường dẫn Hierarchy.
    rects, material, particles, clip: lệnh đọc trên fixture Tests/PrefabYaml~ có đáp án."""
    dst_text = ('%YAML 1.1\n--- !u!1 &10\nGameObject:\n  m_Component:\n  - component: {fileID: 11}\n  - component: {fileID: 12}\n'
                '  m_Name: Fx\n--- !u!4 &11\nTransform:\n  m_GameObject: {fileID: 10}\n  m_Children: []\n  m_Father: {fileID: 0}\n'
                '--- !u!198 &12\nParticleSystem:\n  m_GameObject: {fileID: 10}\n  startDelay: 0.5\n')
    src_text = ('%YAML 1.1\n--- !u!1 &20\nGameObject:\n  m_Component:\n  - component: {fileID: 21}\n  - component: {fileID: 22}\n'
                '  m_Name: Fx\n--- !u!4 &21\nTransform:\n  m_GameObject: {fileID: 20}\n  m_Children:\n  - {fileID: 24}\n  m_Father: {fileID: 0}\n'
                '--- !u!198 &22\nParticleSystem:\n  m_GameObject: {fileID: 20}\n  startDelay: 0.1\n  material: {fileID: 2100000, guid: ab, type: 2}\n'
                '--- !u!1 &23\nGameObject:\n  m_Component:\n  - component: {fileID: 24}\n  - component: {fileID: 25}\n  m_Name: Extra\n'
                '--- !u!4 &24\nTransform:\n  m_GameObject: {fileID: 23}\n  m_Children: []\n  m_Father: {fileID: 21}\n'
                '--- !u!198 &25\nParticleSystem:\n  m_GameObject: {fileID: 23}\n  startDelay: 0\n')
    fails = []

    def expect(cond, msg):
        print(('  ok   ' if cond else '  SAI  ') + msg)
        if not cond:
            fails.append(msg)

    dst, src = Prefab(dst_text), Prefab(src_text)
    copied, only_src, only_dst = dst.copy_components(src, {'198'})
    body = dst.by['12'].body
    expect(copied == [('Fx', '198', 0)], f'ghép theo tên GameObject ({copied})')
    expect('startDelay: 0.1' in body and 'guid: ab' in body, 'body lấy từ src, giữ ref có guid')
    expect('m_GameObject: {fileID: 10}' in body and '12' in dst.by and '22' not in dst.by, 'fileID nội bộ đổi sang bản đích, fileID đích giữ')
    expect(only_src == [('Extra', '198', 0)] and not only_dst, f'object chỉ có ở src được báo, không chép ({only_src})')
    bad = Prefab(src_text.replace('startDelay: 0.1', 'subEmitter: {fileID: 25}'))
    try:
        Prefab(dst_text).copy_components(bad, {'198'})
        expect(False, 'ref nội bộ không ghép được thì ném')
    except AssertionError:
        expect(True, 'ref nội bộ không ghép được thì ném')

    def instance(*mods):
        lines = ''.join(f'    - target: {{fileID: {t}, guid: abcdef1234, type: 3}}\n      propertyPath: {p}\n      value: {v}\n'
                        f'      objectReference: {{fileID: 0}}\n' for t, p, v in mods)
        return f'%YAML 1.1\n--- !u!1001 &50\nPrefabInstance:\n  m_Modification:\n    m_Modifications:\n{lines}    m_RemovedComponents: []\n'
    old = instance((1, 'm_Name', 'Btn'), (2, 'tracking', 1), (3, 'm_Sprite', ''))
    new = instance((3, 'm_Sprite', ''), (1, 'm_Name', 'Btn'), (2, 'tracking', 0), (4, 'placement', 'shop'))
    lost, changed, added = override_changes(old, new)
    expect(not lost, f'đổi thứ tự không tính là mất ({lost})')
    expect([k[2] for k, _, _ in changed] == ['tracking'] and [k[2] for k, _ in added] == ['placement'], 'đổi, thêm theo khoá')
    lost, _, _ = override_changes(new, old)
    expect([k for k, _ in lost] == [('Btn &50', '{fileID: 4, guid: abcdef1234, type: 3}', 'placement')], f'override bỏ đi báo mất ({lost})')

    def node(go, tr, name, father, kids=()):
        children = ''.join(f'\n  - {{fileID: {k}}}' for k in kids) or ' []'
        return (f'--- !u!1 &{go}\nGameObject:\n  m_Component:\n  - component: {{fileID: {tr}}}\n  m_Name: {name}\n'
                f'--- !u!224 &{tr}\nRectTransform:\n  m_GameObject: {{fileID: {go}}}\n  m_Children:{children}\n  m_Father: {{fileID: {father}}}\n')
    scene = Prefab('%YAML 1.1\n' + node(1, 2, 'Canvas', 0, [4]) + node(3, 4, "'*Safe''s*'", 2, [6, 51]) + node(5, 6, 'txtLevel', 4)
                   + '--- !u!1001 &50\nPrefabInstance:\n  m_Modification:\n    m_TransformParent: {fileID: 4}\n    m_Modifications:\n'
                     '    - target: {fileID: 9, guid: abcdef1234, type: 3}\n      propertyPath: m_Name\n      value: btnPause\n'
                     '  m_SourcePrefab: {fileID: 100100000, guid: abcdef1234, type: 3}\n'
                     '--- !u!224 &51 stripped\nRectTransform:\n  m_CorrespondingSourceObject: {fileID: 9, guid: abcdef1234, type: 3}\n'
                     '  m_PrefabInstance: {fileID: 50}\n')
    paths = [scene.path_of(t) for n in ('txtLevel', 'btnPause') for t in scene.transforms_matching(n)]
    expect(paths == ["Canvas/*Safe's*/txtLevel", "Canvas/*Safe's*/btnPause"], f'path: tên bỏ nháy, gốc prefab lồng theo m_Name ({paths})')
    expect(scene.transforms_matching('Safe') == [], 'path: tên khớp nguyên, không khớp một phần')
    def close(a, b):
        return a is not None and b is not None and all(abs(x - y) < 0.05 for x, y in zip(a, b))

    def fixture(name):
        with open(os.path.join(FIXTURES, name), encoding='utf-8') as f:
            return f.read()

    popup = fixture('popup.prefab')
    source, rows = rect_rows(Prefab(popup))
    by = {r['path']: r for r in rows}
    expect(source == 'CanvasScaler m_ReferenceResolution' and by['Popup']['frame'] == (1080, 1920),
           'rects: khung lấy từ m_ReferenceResolution')
    expect(close(by['Popup']['size'], (1080, 1920)), 'rects: Canvas gốc bằng khung, không theo sizeDelta lúc lưu')
    expect(close(by['Popup/Dim']['size'], (1080, 1920)), 'rects: neo giãn hết cha')
    panel, title = by['Popup/Panel'], by['Popup/Panel/Title']
    expect(close(panel['size'], (800, 600)) and close(panel['center'], (540, 860)),
           'rects: neo giữa, cỡ sizeDelta, tâm theo anchoredPosition')
    expect(close(title['size'], (700, 120)), 'rects: neo giãn ngang, sizeDelta âm trừ vào cha')
    expect(close(title['center'], (540, 660)) and close(title['parent_center'], (400, 100)),
           'rects: tâm theo pivot, neo và vị trí cha cộng dồn')
    expect(close(by['Popup/Panel/Holder/Star']['size'], (64, 64)) and by['Popup/Panel/Holder']['size'] == (0, 0),
           'rects: holder cỡ 0, con vẫn tính')
    expect(by['Popup/Panel/PlayButton']['kind'] == 'nested' and by['Popup/Panel/Sparkle']['kind'] == 'transform'
           and by['Popup/Panel/<prefab 3e3af559>']['kind'] == 'nested',
           'rects: PrefabInstance lồng theo tên override, không có thì <prefab guid>; Transform thường không có rect')
    expect(not any('Overlay' in r['path'] for r in rows), 'rects: con thêm vào instance lồng không liệt kê')
    expect([r['path'] for r in rows if r.get('driven')] == ['Popup/Dim', 'Popup/Panel/Title', 'Popup/Panel/Holder/Star'],
           'rects: cờ layout: LayoutGroup của cha, ContentSizeFitter, AspectRatioFitter của chính nó')
    expect(close(by['World/HudCanvas']['size'], (1080, 1920)) and close(by['World/HudCanvas/Bar']['size'], (1080, 200)),
           'rects: Canvas dưới Transform thường là gốc rect, đường dẫn từ gốc prefab')
    lines = rect_lines(Prefab(popup))
    expect(lines[0] == 'khung gốc: 1080×1920 (CanvasScaler m_ReferenceResolution)'
           and 'Popup/Panel/Title  700×120 px · khung 64.8%×6.2% · cha 87.5%×20% · tâm/khung 50%,34.4% · '
               'tâm/cha 50%,16.7% · neo (0,1)-(1,1) pivot (0.5,1) · layout điều khiển' in lines
           and 'Popup/Panel/Holder/Star  64×64 px · khung 5.9%×3.3% · cha —%×—% · tâm/khung 50%,55.2% · '
               'tâm/cha —%,—% · neo (0.5,0.5)-(0.5,0.5) pivot (0.5,0.5) · layout điều khiển' in lines
           and 'Popup/Panel/PlayButton  (nested, not resolved)' in lines
           and 'Popup/Panel/Sparkle  (Transform, không có rect)' in lines, 'rects: dòng in, % cha chia 0 in —')
    expect(rect_lines(Prefab(fixture('burst.prefab'))) == ['khung gốc: — (sizeDelta của từng gốc)'],
           'rects: prefab không có rect chỉ in dòng khung')
    # Panel scale 1.5×0.5, Star scale 2: Star vẽ ở 3×1; Canvas gốc lưu scale 0 vì Unity tự đặt lúc chạy
    scaled = Prefab(popup)
    for name, value in (('Popup', '{x: 0, y: 0, z: 0}'), ('Panel', '{x: 1.5, y: 0.5, z: 1}'), ('Star', '{x: 2, y: 2, z: 2}')):
        scaled.set_line(scaled.transform_named(name), 'm_LocalScale', value)
    by = {r['path']: r for r in rect_rows(scaled)[1]}
    expect([by[p]['scale'] for p in ('Popup', 'Popup/Dim', 'Popup/Panel/Title', 'Popup/Panel/Holder/Star')]
           == [(1, 1), (1, 1), (1.5, 0.5), (3, 1)], 'rects: scale cộng dồn từ gốc rect, Canvas gốc tính là 1')
    expect(close(by['Popup/Panel/Holder/Star']['size'], (64, 64)), 'rects: cỡ giữ số prefab ghi, không nhân scale')
    expect([line.endswith(' · scale 3×1 chưa nhân') for line in rect_lines(scaled) if '/Star' in line] == [True]
           and not any('scale' in line for line in lines), 'rects: dòng in nêu scale khi khác 1, bằng 1 thì không')
    source, _ = rect_rows(Prefab(popup.replace('m_UiScaleMode: 1', 'm_UiScaleMode: 0')))
    expect(source == 'sizeDelta của từng gốc', 'rects: CanvasScaler không co theo màn thì độ phân giải nó lưu không là khung')
    source, rows = rect_rows(Prefab(popup), (1170, 2532))
    expect(source == '--root-size' and close(rows[0]['size'], (1170, 2532)), 'rects: --root-size thắng CanvasScaler')
    plain = popup.replace('--- !u!223 ', '--- !u!225 ').replace('m_ReferenceResolution', 'm_Other')
    source, rows = rect_rows(Prefab(plain))
    by = {r['path']: r for r in rows}
    expect(source == 'sizeDelta của từng gốc' and close(by['Popup/Dim']['size'], (750, 1334))
           and by['Popup/Dim']['frame'] == (750, 1334),
           'rects: không CanvasScaler thì khung là sizeDelta gốc')
    source, rows = rect_rows(Prefab(plain), (1080, 1920))
    expect(close(rows[0]['size'], (750, 1334)), 'rects: gốc không Canvas tính theo neo như mọi rect')

    props = material_props(Prefab(fixture('text.mat')))
    floats = dict(props['floats'])
    expect(props['shader'] == 'cf6a5af8ebf21a341b8b41a7e7f633df', 'material: guid shader')
    expect(len(floats) == 6 and floats.get('_OutlineWidth') == '0.2' and floats.get('_UnderlayOffsetY') == '-0.5'
           and '_Stencil' not in floats, 'material: đủ m_Floats, không lẫn m_Ints')
    colors = dict(props['colors'])
    expect(len(colors) == 3 and colors.get('_OutlineColor') == (0.2, 0.1, 0.05, 1.0), 'material: m_Colors số thô')
    expect(hex_color(colors['_FaceColor']) == '#ff8000ff' and hex_color(colors['_GlowColor']) == '#ff00ff80',
           'material: #rrggbbaa, kênh HDR bị kẹp')
    lines = material_lines(Prefab(fixture('text.mat')))
    expect(lines[:3] == ['Title SDF Outline  shader guid cf6a5af8ebf21a341b8b41a7e7f633df', 'm_Floats (6):',
                         '  _FaceDilate = 0.1'] and '  _GlowColor = #ff00ff80 (2, 0, 1, 0.5)' in lines
           and '  _OutlineColor = #331a0dff (0.2, 0.1, 0.05, 1)' in lines, 'material: dòng in tên = giá trị')
    broken = fixture('text.mat').replace('m_Shader: {fileID: 4800000, guid: cf6a5af8ebf21a341b8b41a7e7f633df, type: 3}',
                                         'm_Shader: {fileID: 0}').replace('    m_Floats:\n', '    m_Floats: []\n    m_Old:\n')
    lines = material_lines(Prefab(broken))
    expect(lines[:3] == ['Title SDF Outline  shader guid —', 'm_Floats (0):', '  —'],
           'material: shader mất (fileID 0), m_Floats rỗng in —')

    rows = {r['path']: r for r in particle_rows(Prefab(fixture('burst.prefab')))}
    burst, glow = rows.get('Burst', {}), rows.get('Burst/Glow', {})
    expect(sorted(rows) == ['Burst', 'Burst/Glow'], 'particles: một dòng mỗi ParticleSystem không stripped, theo đường dẫn')
    expect(burst.get('duration') == '0.5' and burst.get('looping') == '0' and burst.get('maxParticles') == '50',
           'particles: thời lượng, lặp, tối đa')
    expect(burst.get('startLifetime') == '0.25' and burst.get('startSize') == '2–3' and burst.get('startSpeed') == 'curve×3'
           and burst.get('rateOverTime') == '2 curve×10', 'particles: hằng, hai hằng, một và hai đường cong')
    expect(burst.get('bursts') == [('0.05', '60'), ('0.1', '20–30')], 'particles: từng burst (thời điểm, số)')
    expect(burst.get('material') == '42f03dc01c95e44478fb8d03611190ab' and glow.get('material') == MISSING,
           'particles: vật liệu renderer cùng GameObject')
    expect(glow.get('startSpeed') == MISSING and glow.get('rateOverTime') == MISSING and glow.get('bursts') == []
           and glow.get('startLifetime') == '2' and glow.get('startSize') == '—–1', 'particles: field thiếu in —')
    expect(particle_line(burst) == 'Burst  thời lượng 0.5s · lặp 0 · sống 0.25 · cỡ 2–3 · tốc curve×3 · tối đa 50 · '
           'rate 2 curve×10 · burst 0.05s×60, 0.1s×20–30 · vật liệu 42f03dc01c95e44478fb8d03611190ab' if burst else False,
           'particles: dòng in')
    expect(particle_rows(Prefab(popup)) == [] and clip_rows(Prefab(popup)) == [],
           'particles, clip: file không có ParticleSystem, AnimationClip thì không dòng nào')

    clips = clip_rows(Prefab(fixture('pop.anim')))
    clip = clips[0] if clips else {}
    expect(clip.get('sampleRate') == '30' and clip.get('start') == '0' and clip.get('stop') == '0.5',
           'clip: sample rate, start, stop')
    expect(clip.get('curves') == [
        ('m_FloatCurves', 'Icon/Glow', 'm_Color.a', ['0', '0.5']), ('m_FloatCurves', 'Badge', 'm_IsActive', ['0']),
        ('m_PositionCurves', 'Icon', None, ['0', '0.2']), ('m_ScaleCurves', '', None, ['0', '0.1', '0.5']),
        ('m_EulerCurves', 'Icon', None, ['0', '0.25']), ('m_RotationCurves', 'Badge', None, ['0', '0.3'])],
        'clip: mỗi curve path, attribute, thời điểm khoá; bỏ m_EditorCurves')
    expect(clip_lines(clip)[:5] == ['pop  sample rate 30 · 0–0.5s · 6 curve', '  m_FloatCurves Icon/Glow m_Color.a: khoá 0, 0.5',
                                    '  m_FloatCurves Badge m_IsActive: khoá 0', '  m_PositionCurves Icon: khoá 0, 0.2',
                                    '  m_ScaleCurves (gốc): khoá 0, 0.1, 0.5'] if clip else False,
           'clip: dòng in, path rỗng in (gốc)')

    print('selftest: ' + ('mọi phép kiểm khớp' if not fails else f'{len(fails)} phép kiểm sai'))
    return 1 if fails else 0


def read_command(a):
    """Chạy một lệnh chỉ đọc, in dòng; file không đọc được thì mã 2."""
    try:
        if a.cmd == 'rects':
            lines = rect_lines(Prefab.load(a.prefab), a.root_size)
        elif a.cmd == 'particles':
            lines = [particle_line(r) for r in particle_rows(Prefab.load(a.prefab))] or ['không có ParticleSystem']
        elif a.cmd == 'material':
            lines = [line for path in a.mats for line in [f'[{path}]'] + material_lines(Prefab.load(path))]
        else:
            lines = [line for path in a.anims for row in clip_rows(Prefab.load(path))
                     for line in [f'[{path}]'] + clip_lines(row)]
    except (OSError, IndexError, StopIteration, AttributeError) as e:  # không mở được, không có header YAML, không có doc Material
        print(f'[prefab_yaml]: {type(e).__name__}: {e}', file=sys.stderr)
        return 2
    print('\n'.join(lines))
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('check')
    c.add_argument('prefabs', nargs='+')
    g = sub.add_parser('graft')
    g.add_argument('dst')
    g.add_argument('src')
    g.add_argument('src_object')
    g.add_argument('dst_parent')
    g.add_argument('--index', type=int, help='vị trí trong m_Children của dst_parent; mặc định cuối')
    r = sub.add_parser('remove')
    r.add_argument('prefab')
    r.add_argument('object')
    cp = sub.add_parser('copy')
    cp.add_argument('dst')
    cp.add_argument('src')
    cp.add_argument('--class', dest='classes', action='append', required=True, help="lớp !u! của component, vd 198; lặp cờ")
    o = sub.add_parser('overrides')
    o.add_argument('files', nargs='+')
    o.add_argument('--base', default='HEAD', help='mốc git để so; mặc định HEAD')
    pa = sub.add_parser('path')
    pa.add_argument('file')
    pa.add_argument('names', nargs='+')
    rc = sub.add_parser('rects', help='chỉ đọc: cỡ, tâm mỗi rect theo px, %% khung gốc, %% cha')
    rc.add_argument('prefab')
    rc.add_argument('--root-size', nargs=2, type=float, metavar=('W', 'H'), help='khung gốc; mặc định CanvasScaler')
    sub.add_parser('material', help='chỉ đọc: m_Floats, m_Colors, guid shader').add_argument('mats', nargs='+')
    sub.add_parser('particles', help='chỉ đọc: số liệu mỗi ParticleSystem').add_argument('prefab')
    sub.add_parser('clip', help='chỉ đọc: sample rate, độ dài, khoá mỗi curve').add_argument('anims', nargs='+')
    sub.add_parser('selftest', help='kiểm copy, overrides, path và các lệnh đọc trên fixture Tests/PrefabYaml~')
    a = ap.parse_args(argv)

    try:
        if a.cmd == 'selftest':
            return selftest()
        if a.cmd in ('rects', 'material', 'particles', 'clip'):
            return read_command(a)
        if a.cmd == 'path':
            p = Prefab.load(a.file)
            found = True
            for name in a.names:
                hits = p.transforms_matching(name)
                found &= bool(hits)
                for tr in hits or []:
                    print(p.path_of(tr) + (' [prefab]' if tr.stripped else ''))
                if not hits:
                    print(f'{name}: không có (object nằm trong prefab lồng thì tra ở prefab nguồn)', file=sys.stderr)
            return 0 if found else 2
        if a.cmd == 'overrides':
            return 0 if all([overrides(f, a.base) for f in a.files]) else 1
        if a.cmd == 'check':
            return 0 if all([check(Prefab.load(f), f) for f in a.prefabs]) else 1
        if a.cmd == 'copy':
            dst, src = Prefab.load(a.dst), Prefab.load(a.src)
            copied, only_src, only_dst = dst.copy_components(src, set(a.classes))
            dst.save(a.dst)
            for key in copied:
                print(f'copy {key[0]} !u!{key[1]}#{key[2]}')
            for key in only_src:
                print(f'  chỉ có ở src, bỏ qua: {key[0]} !u!{key[1]}#{key[2]}')
            for key in only_dst:
                print(f'  chỉ có ở dst, giữ nguyên: {key[0]} !u!{key[1]}#{key[2]}')
            return 0 if check(Prefab.load(a.dst), a.dst) else 1
        if a.cmd == 'graft':
            dst, src = Prefab.load(a.dst), Prefab.load(a.src)
            ids = dst.graft(src, src.transform_named(a.src_object), dst.transform_named(a.dst_parent), a.index)
            dst.save(a.dst)
            print(f'graft {a.src_object} → {a.dst_parent}: {len(ids)} doc')
            return 0 if check(Prefab.load(a.dst), a.dst) else 1
        p = Prefab.load(a.prefab)
        ids = p.remove_subtree(p.transform_named(a.object))
        p.save(a.prefab)
        print(f'remove {a.object}: {len(ids)} doc')
        return 0 if check(Prefab.load(a.prefab), a.prefab) else 1
    except AssertionError as e:
        print(f'[prefab_yaml]: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
