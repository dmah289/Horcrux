"""Ghép và kiểm prefab Unity ở mức YAML, không cần Unity: chép cây object giữa hai prefab, xoá cây, đổi field, kiểm cây.

CLI:
  prefab_yaml.py check  <prefab>...
  prefab_yaml.py graft  <dst> <src> <src_object> <dst_parent> [--index N]   ghi đè dst tại chỗ rồi check
  prefab_yaml.py remove <prefab> <object>                                   ghi đè tại chỗ rồi check
  prefab_yaml.py copy   <dst> <src> --class <!u!> [--class …]               chép component theo tên GameObject, giữ fileID dst
  prefab_yaml.py overrides <prefab|scene>... [--base HEAD]                   override của PrefabInstance mất, đổi, thêm so với mốc git
  prefab_yaml.py path   <prefab|scene> <object>...                          đường dẫn Hierarchy của mọi object mang tên đó
  prefab_yaml.py selftest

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

    def set_line(self, doc, key, value):
        """Đổi dòng 'key: ...' đầu tiên (key có thể có thụt lề) trong doc."""
        doc.body, n = re.subn(r'^(\s*)' + re.escape(key) + r': .*$', lambda m: f'{m.group(1)}{key}: {value}', doc.body,
                              count=1, flags=re.M)
        assert n == 1, f'{key}: {n}'

    def delete_line(self, doc, key):
        doc.body, n = re.subn(r'^\s*' + re.escape(key) + r': .*\n', '', doc.body, count=1, flags=re.M)
        assert n == 1, f'{key}: {n}'

    def insert_after(self, doc, key, lines):
        m = re.search(r'^\s*' + re.escape(key) + r': .*\n', doc.body, re.M)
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


def selftest():
    """copy: ghép theo tên, đổi fileID nội bộ sang bản đích, giữ fileID đích, báo phần lệch, ném khi ref không ghép được.
    overrides: mất, đổi, thêm theo khoá; đổi thứ tự không báo."""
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
    print('selftest: ' + ('mọi phép kiểm khớp' if not fails else f'{len(fails)} phép kiểm sai'))
    return 1 if fails else 0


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
    sub.add_parser('selftest')
    a = ap.parse_args(argv)

    try:
        if a.cmd == 'selftest':
            return selftest()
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
