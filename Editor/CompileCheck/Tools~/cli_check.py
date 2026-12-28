#!/usr/bin/env python3
"""Đối chiếu mọi lời gọi Unity CLI trong script `Tools~` với lệnh, cờ mà CLI và Editor đang mở thật sự có. Gói điều khiển
Editor đổi tên lệnh hay cờ thì script gọi tên cũ, bỏ output, không xem mã thoát vẫn chạy tiếp và cho kết quả sai; phép
kiểm này nêu đúng dòng gọi. `verify.sh` gọi khi Editor ready; chạy riêng được.

Dùng:
  python -X utf8 -I cli_check.py [--project <gốc project>] [--file <script> ...] [--if-changed <tested-at>]
  python -X utf8 -I cli_check.py --selftest

  --project     gốc project Unity đang mở trong Editor; mặc định thư mục hiện tại. Danh mục lệnh lấy từ Editor đó.
  --file        chỉ xét các script này; bỏ trống thì mọi `.sh`, `.py` git theo dõi dưới một `Tools~/`, kể cả submodule.
  --if-changed  chỉ chạy khi chưa có file mốc này, hoặc có script `Tools~` (`.py`/`.sh`) hay manifest gói đổi từ mốc / chưa commit.
  --selftest    chạy các ca trên danh mục và script dựng sẵn, không gọi CLI.

Lời gọi thuộc cặp tương thích hai đời `com.unity.pipeline` gắn comment `unity-cli: bản cũ` (trước 1.0) hoặc `unity-cli: ≥1.0`
(từ 1.0) ở cùng dòng hay dòng ngay trên: tool tự nhận đời gói của Editor đang mở để kiểm đúng nhánh Editor đó chạy và bỏ qua nhánh đời kia.
Mã thoát: 0 mọi lời gọi có thật · 1 có lời gọi sai tên · 2 không lấy được danh mục. `verify.sh` chỉ in, không tính là FAIL.
"""
import argparse
import ast
import concurrent.futures
import difflib
import functools
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

OLD_MARK = "unity-cli: bản cũ"
NEW_MARK = "unity-cli: ≥1.0"
PIPE = ("cmd", "command")
UNITY_VAR = re.compile(r"\b(\w+)=\"?(?:\$\{?UNITY_CLI|\$\(command -v unity\)|[^\"\n]*/unity\.exe)")
HELP_OPTION = re.compile(r"^\s+(?:-\w, )?(--[\w-]+)( [<\[]\S+)?", re.M)
PY_CALL = re.compile(r"--project-path|[\"'](?:%s)[\"']" % "|".join(PIPE))
ANY = None  # đối số tính lúc chạy: chỗ của một giá trị, không đọc được tên


def shell_words(text):
    """Các từ của một lệnh shell tới dấu kết lệnh. Từ có `$` là giá trị tính lúc chạy (ANY), riêng `"$@"` giữ nguyên."""
    words, i = [], 0
    while i < len(text):
        c = text[i]
        if c.isspace():
            i += 1
            continue
        if c in "|;&)<>`}" or c == "#":
            break
        start, quoted = i, False
        while i < len(text) and not text[i].isspace() and text[i] not in "|;&)<>":
            if text[i] == "\\":
                i += 2
            elif text.startswith("$(", i):
                depth, i = 1, i + 2
                while i < len(text) and depth:
                    depth += {"(": 1, ")": -1}.get(text[i], 0)
                    i += 1
            elif text[i] in "\"'":
                end = text.find(text[i], i + 1)
                quoted, i = True, len(text) if end < 0 else end + 1
            else:
                i += 1
        word = text[start:i]
        if re.fullmatch(r"\d+", word) and text[i:i + 1] in ("<", ">"):
            break
        bare = word.strip("\"'")
        words.append(bare if bare == "$@" else ANY if "$" in word or (quoted and " " in word) else bare)
    return words


def shell_calls(source):
    """(dòng, từ) của mỗi lời gọi: `"$U" cmd …`, `unity cmd …`, và lời gọi qua hàm bọc `f() { "$U" cmd … "$@"; }`."""
    names = set(UNITY_VAR.findall(source))
    head = r"(?<![\w./-])unity(?:\.exe)?"
    for name in names:
        head += r"|\"?\$\{?%s\}?\"?" % name
    head = re.compile(r"(?:%s)\s+(?=[a-z])" % head)
    lines, joined = source.splitlines(), []
    n = 0
    while n < len(lines):
        start, text = n, lines[n]
        while text.endswith("\\") and n + 1 < len(lines):
            n += 1
            text = text[:-1] + lines[n]
        n += 1
        if not text.lstrip().startswith("#"):
            joined.append((start + 1, text))
    wrappers, calls = {}, []
    for number, text in joined:
        for m in head.finditer(text):
            words = shell_words(text[m.end():])
            if "$@" in words:
                owner = re.match(r"\s*(\w+)\s*\(\)", text)
                if owner:
                    wrappers[owner.group(1)] = words[:words.index("$@")]
                    continue
            calls.append((number, words))
    for name, prefix in wrappers.items():
        for number, text in joined:
            for m in re.finditer(r"(?<![\w./$-])%s\s+(?=[\w\"$])" % name, text):
                calls.append((number, prefix + shell_words(text[m.end():])))
    return calls


def python_calls(source):
    """(dòng, từ) của mỗi danh sách đối số `[<cli>, 'cmd', …]`, kèm phần `x += […]` cộng thêm vào cùng biến; danh sách mở bằng
    `*self.base` thì nối phần đã gán cho `self.base`; hàm bọc `def f(self, *command)` có `[…, *command]` thì tính ở chỗ gọi `f`."""
    bases, rest = {}, object()  # rest: chỗ của `*command` trong hàm bọc

    def words(node, vararg=None):
        out = []
        for e in getattr(node, "elts", None) or node.args:
            if isinstance(e, ast.Starred):
                inner = e.value
                out += (bases.get(inner.attr, [ANY]) if isinstance(inner, ast.Attribute)
                        else [rest if vararg and isinstance(inner, ast.Name) and inner.id == vararg else ANY])
            else:
                out.append(e.value if isinstance(e, ast.Constant) and isinstance(e.value, str) else ANY)
        return out

    if not PY_CALL.search(source):  # duyệt cây cú pháp của mọi script Python tốn vài giây
        return []
    calls, wrappers = [], {}
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Attribute) and isinstance(node.value, ast.List) and node.value.elts:
            bases[node.targets[0].attr] = words(node.value)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.args.vararg:
            for w in (words(n, node.args.vararg.arg) for n in ast.walk(node) if isinstance(n, ast.List) and n.elts):
                if rest in w and len(w) > 2 and w[1] in PIPE:
                    wrappers[node.name] = w[1:w.index(rest)]
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and node.args:
            prefix = wrappers.get(getattr(node.func, "attr", getattr(node.func, "id", None)))
            if prefix:
                calls.append((node.lineno, prefix + words(node)))
    for scope in [tree] + [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        nodes, extra = list(ast.walk(scope)), {}
        for node in nodes:
            if scope is not tree and isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and isinstance(node.value, ast.List):
                extra.setdefault(node.target.id, []).extend(words(node.value))
        named = {id(n.value): n.targets[0].id for n in nodes
                 if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
        for node in nodes:
            if isinstance(node, ast.List) and len(node.elts) > 1:
                w = words(node)
                ours = w[0] is ANY or "unity" in os.path.basename(w[0]).lower()
                if ours and w[1] is not ANY and (w[1] in PIPE or "--project-path" in w) and re.fullmatch(r"[a-z][\w-]*", w[1]):
                    calls.append((node.lineno, w[1:] + extra.get(named.get(id(node)), [])))
    best = {}
    for number, w in calls:  # hàm lồng trong module được duyệt hai lần: giữ bản có phần cộng thêm
        if len(w) > len(best.get(number, ())):
            best[number] = w
    return sorted(best.items())


def split_call(words, builtin):
    """(cờ trước tên lệnh, từ của tên lệnh, cờ sau). `builtin`: cờ của chính CLI → có nhận giá trị không."""
    before, i = [], 0
    while i < len(words) and (words[i] is ANY or words[i].startswith("-")):
        if words[i] is not ANY:
            before.append(words[i])
            i += 1 if "=" in words[i] or not builtin.get(words[i]) else 2
        else:
            i += 1
    name = []
    while i < len(words) and words[i] is not ANY and not words[i].startswith("-"):
        name.append(words[i])
        i += 1
    computed = i < len(words) and words[i] is ANY and not name
    return before, name, [w for w in words[i:] if w is not ANY and w.startswith("--")], computed


def problems(words, catalog, options):
    """Câu lỗi của một lời gọi; None khi tên lệnh là giá trị tính lúc chạy. `options[sub]`: cờ của `unity <sub>`."""
    sub, rest = words[0], words[1:]
    if sub not in options:
        return ["CLI không có lệnh `unity %s`" % sub]
    builtin = options[sub]
    if sub not in PIPE:
        return ["`unity %s` không có cờ %s" % (sub, w) for w in rest
                if w is not ANY and w.startswith("--") and w.split("=")[0] not in builtin]
    before, name, flags, _ = split_call(rest, builtin)
    found = ["`unity cmd` không có cờ %s" % f for f in before if f.startswith("--") and f.split("=")[0] not in builtin]
    if not name:
        return found or None
    command = next((" ".join(name[:k]) for k in range(len(name), 0, -1) if " ".join(name[:k]) in catalog), None)
    if command is None:
        wanted = " ".join(name[:2])
        near = difflib.get_close_matches(wanted, catalog, 1, 0.6)
        return found + ["không có lệnh `%s`%s" % (wanted, " — gần nhất `%s`" % near[0] if near else "")]
    for flag in (f.split("=")[0] for f in flags):
        if flag[2:] not in catalog[command] and flag not in builtin:
            have = " ".join("--" + p for p in sorted(catalog[command])) or "không cờ nào"
            found.append("`%s` không có cờ %s — có: %s" % (command, flag, have))
    return found


@functools.lru_cache(maxsize=None)
def calls_in(name, source):
    try:
        return python_calls(source) if name.endswith(".py") else shell_calls(source)
    except SyntaxError:  # phiên khác đang sửa dở: script tự báo khi chạy, không được làm sập phép kiểm này
        return []


def is_legacy_catalog(catalog):
    """True khi Editor đang mở dùng `com.unity.pipeline` trước 1.0 (`script eval_file`, chưa có `script eval --file`)."""
    return "script eval_file" in catalog and "file" not in catalog.get("script eval", ())


def check(name, source, catalog, options):
    """(số lời gọi, số nhánh đời kia bỏ qua, số lời gọi tên tính lúc chạy, dòng lỗi) của một script."""
    calls = calls_in(name, source)
    lines, skipped, computed, out = source.splitlines(), 0, 0, []
    skip_mark = NEW_MARK if is_legacy_catalog(catalog) else OLD_MARK
    for number, words in calls:
        if not words or words[0] is ANY:
            computed += 1
            continue
        above = lines[number - 2].strip() if number > 1 else ""
        if skip_mark in lines[number - 1] or (above.startswith("#") and skip_mark in above):
            skipped += 1
            continue
        found = problems(words, catalog, options)
        if found is None:
            computed += 1
        out += ["%s:%d: %s" % (name, number, p) for p in found or []]
    return len(calls), skipped, computed, out


def parse_options(text):
    return {m.group(1): bool(m.group(2)) for m in HELP_OPTION.finditer(text)}


def installed(cli, project, subs):
    """(danh mục lệnh của Editor → tập tên cờ, cờ của từng lệnh con CLI, bản gói). Ném ValueError kèm lý do khi hỏng."""
    def run(*args):
        return subprocess.run([cli, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              stdin=subprocess.DEVNULL, timeout=60)

    with concurrent.futures.ThreadPoolExecutor() as pool:
        listing = pool.submit(run, "cmd", "--project-path", project, "--json", "--detail", "full", "--limit", "10000")
        helps = {sub: pool.submit(run, sub, "--help") for sub in subs}
        out = listing.result()
        options = {sub: parse_options(h.result().stdout) for sub, h in helps.items() if h.result().returncode == 0}
    try:
        data = json.JSONDecoder().raw_decode(out.stdout[out.stdout.index("{"):])[0]
        rows = data.get("commands") or data["data"]["commands"]
        catalog = {r["command"]: {p["name"] for p in r["parameters"]} for r in rows}
    except (ValueError, KeyError, TypeError):
        raise ValueError((out.stderr or out.stdout).strip()[:300] or "mã thoát %d" % out.returncode) from None
    return catalog, options


def scripts(project):
    out = subprocess.run(["git", "-C", project, "ls-files", "--recurse-submodules", "-z", "--", "*Tools~/*.sh", "*Tools~/*.py"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    return [p for p in out.split("\0") if p]


CLI_WATCH_FILES = ("Packages/manifest.json", "Packages/packages-lock.json")


def cli_touched(path):
    return path in CLI_WATCH_FILES or ("/Tools~/" in "/" + path and path.endswith((".py", ".sh")))


def _load_affected_tests():
    target = pathlib.Path(__file__).resolve().with_name("affected_tests.py")
    spec = importlib.util.spec_from_file_location("affected_tests", target)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cli_check_needed(project, tested_at):
    """Cần đối chiếu lại CLI khi chưa có mốc tested-at, hoặc script Tools~ (.py/.sh) hay manifest gói đổi từ mốc / chưa commit."""
    proj, marker = pathlib.Path(project), pathlib.Path(tested_at)
    if not marker.is_file():
        return True
    for parts in (line.split("\t") for line in marker.read_text(encoding="utf8").splitlines()):
        if len(parts) == 3 and parts[1] != "-":
            rel = "" if parts[0] == "." else parts[0]
            if cli_touched(f"{rel}/{parts[2]}" if rel else parts[2]):
                return True
    aff = _load_affected_tests()
    changed, _ = aff.changed_files(proj, marker)
    return changed is None or any(cli_touched(p) for p in changed)


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--project", default=".")
    ap.add_argument("--file", action="append")
    ap.add_argument("--if-changed", metavar="TESTED_AT")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    project = os.path.abspath(a.project)
    if a.if_changed and not cli_check_needed(project, a.if_changed):
        return 0
    sources = {}
    for name in a.file or scripts(project):
        path = pathlib.Path(project, name)
        text = path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else ""
        if "unity" in text.lower():
            sources[name] = text
    subs = {w[0] for n, s in sources.items() for _, w in calls_in(n, s) if w and w[0]}
    cli = os.environ.get("UNITY_CLI") or shutil.which("unity") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Unity", "bin", "unity.exe")
    try:
        catalog, options = installed(cli, project, subs | {"cmd"})
    except (ValueError, OSError, subprocess.TimeoutExpired) as e:
        print("cli_check: không lấy được danh mục lệnh — %s" % e)
        return 2
    calls = old = computed = files = 0
    bad = []
    for name, text in sources.items():
        n, o, c, found = check(name, text, catalog, options)
        calls, old, computed, files, bad = calls + n, old + o, computed + c, files + bool(n), bad + found
    for line in bad:
        print("cli_check: " + line)
    print("cli_check: %s — %d lời gọi ở %d script, %d nhánh bản cũ, %d tên tính lúc chạy; Editor có %d lệnh"
          % ("%d SAI" % len(bad) if bad else "OK", calls, files, old, computed, len(catalog)))
    return 1 if bad else 0


def selftest():
    catalog = {
        "script eval": {"code", "file"},
        "script recompile": set(),
        "editor set_auto_tick": {"enabled", "interval-ms"},
        "editor.playmode stop": set(),
        "test run": {"mode", "filter", "filter-type"},
    }
    cmd_help = "Options:\n  -p, --project-path <path>  gốc project\n  --timeout <s>  giây\n  --result-only  chỉ kết quả\n  -h, --help  trợ giúp\n"
    options = {"cmd": parse_options(cmd_help), "status": parse_options("  --project-path <path>  gốc\n")}
    head = 'U="${UNITY_CLI:-unity}"\n'
    wrap = head + 'cli() { "$U" cmd --project-path "$P" --result-only "$@" >/dev/null 2>&1; }\n'
    py = "import subprocess\ndef call(cli, code):\n"
    cases = [  # (tên ca, tên file, nội dung, đoạn phải có trong từng dòng báo)
        ("lệnh đã bị bỏ", "a.sh", head + '"$U" cmd --project-path "$P" --result-only script eval_file --file "$F" 2>&1\n',
         ["a.sh:2: không có lệnh `script eval_file` — gần nhất `script eval`"]),
        ("lệnh và cờ đang có", "a.sh", head + '"$U" cmd --project-path "$P" --timeout 300 script eval --file "$F"\n', []),
        ("cờ đổi tên, gọi qua hàm bọc", "a.sh", wrap + "cli editor set_auto_tick --enable true\n", ["a.sh:3: `editor set_auto_tick` không có cờ --enable"]),
        ("cờ của chính CLI đứng trước tên lệnh", "a.sh", head + '"$U" cmd --projectpath "$P" script recompile\n', ["`unity cmd` không có cờ --projectpath"]),
        ("cờ của chính CLI đứng sau tên lệnh", "a.sh", head + '"$U" cmd script recompile --timeout 5\n', []),
        ("cờ viết liền giá trị", "a.sh", head + '"$U" cmd test run --mode=editor --filter_type=x\n', ["không có cờ --filter_type"]),
        ("hai lời gọi trên một dòng", "a.sh", wrap + "cli editor.playmode halt; cli editor set_auto_tick --enable true\n",
         ["không có lệnh `editor.playmode halt`", "không có cờ --enable"]),
        ("lời gọi nối dòng bằng gạch chéo ngược", "a.sh", head + '"$U" cmd --project-path "$P" \\\n  test run --filter_type x\n', ["a.sh:2: `test run` không có cờ --filter_type"]),
        ("lời gọi trong $( ) và trap", "a.sh", wrap + "x=\"$(\"$U\" cmd script gone --a 1 | head)\"\ntrap 'cli editor gone; rm x' EXIT\n",
         ["a.sh:3: không có lệnh `script gone`", "a.sh:4: không có lệnh `editor gone`"]),
        ("tên trần `unity` và lệnh con của CLI", "a.sh", "unity status --project-path x\nunity status --old\nunity gone\n",
         ["a.sh:2: `unity status` không có cờ --old", "a.sh:3: CLI không có lệnh `unity gone`"]),
        ("cờ nằm trong chuỗi mã không phải cờ của lệnh", "a.sh", head + '"$U" cmd script eval --code "Run(1); // --enable x"\n', []),
        ("comment không phải lời gọi", "a.sh", "# unity cmd script eval_file --file x\n", []),
        ("nhánh bản cũ đánh dấu cùng dòng", "a.sh", wrap + "cli script eval_file  # unity-cli: bản cũ\n", []),
        ("nhánh bản cũ đánh dấu dòng trên", "a.sh", wrap + "# unity-cli: bản cũ\ncli script eval_file\n", []),
        ("đánh dấu không lan xuống dòng thứ hai", "a.sh", wrap + "# unity-cli: bản cũ\ncli script eval_file\ncli script eval_file\n", ["a.sh:5:"]),
        ("đánh dấu cuối dòng trên không phủ dòng dưới", "a.sh", wrap + "cli script eval_file  # unity-cli: bản cũ\ncli script eval_file\n", ["a.sh:4:"]),
        ("danh sách đối số Python", "b.py", py + "    subprocess.run([cli, 'cmd', '--project-path', code, 'script', 'eval_file', '--file', code])\n",
         ["b.py:3: không có lệnh `script eval_file`"]),
        ("phần cộng thêm vào danh sách Python", "b.py", py + "    args = [cli, 'cmd', 'script', 'eval']\n    args += ['--path', code]\n    subprocess.run(args)\n",
         ["b.py:3: `script eval` không có cờ --path"]),
        ("danh sách Python nối từ thuộc tính", "b.py",
         "class E:\n    def __init__(self, cli, p):\n        self.base = [cli, 'cmd', '--project-path', p]\n"
         "    def go(self, k):\n        return [*self.base, '--timeout', k, 'test', 'run', '--filter_type', k]\n",
         ["b.py:5: `test run` không có cờ --filter_type"]),
        ("hàm bọc Python nhận *đối số", "b.py",
         "class E:\n    def __init__(self, cli, p):\n        self.base = [cli, 'cmd', '--project-path', p]\n"
         "    def ask(self, *command, limit=1):\n        return run([*self.base, '--timeout', str(limit), *command])\n"
         "    def state(self):\n        return self.ask('script', 'eval_file', '--file', 'x', limit=2)\n"
         "    def good(self):\n        return self.ask('script', 'eval', '--file', 'x')\n",
         ["b.py:7: không có lệnh `script eval_file`"]),
        ("script Python đang sửa dở", "b.py", py + "    args = [cli, 'cmd', 'script', 'gone'\n", []),
        ("danh sách Python của chương trình khác", "b.py", py + "    subprocess.run(['cmd', '/c', 'dir'])\n    subprocess.run(['git', 'cmd', 'gone'])\n", []),
    ]
    bad = 0
    for label, name, source, want in cases:
        got = check(name, source, catalog, options)[3]
        ok = len(got) == len(want) and all(w in g for w, g in zip(want, got))
        bad += not ok
        print("%s %s%s" % ("ok  " if ok else "SAI ", label, "" if ok else " — cần %s, ra %s" % (want, got)))
    counts = check("a.sh", wrap + 'cli "$NAME"\ncli script recompile\ncli gone x  # unity-cli: bản cũ\n', catalog, options)[:3]
    ok = counts == (3, 1, 1)  # lời gọi · nhánh đời kia · tên tính lúc chạy: đếm sai thì dòng tổng che lời gọi chưa kiểm
    bad += not ok
    print("%s đếm lời gọi%s" % ("ok  " if ok else "SAI ", "" if ok else " — cần (3, 1, 1), ra %s" % (counts,)))
    legacy_cat = {"script eval": {"code"}, "script eval_file": {"file"}, "editor set_auto_tick": {"enable"}}
    dual_src = (wrap + 'cli script eval --file x  # unity-cli: ≥1.0\n'
                'cli script eval_file --file x  # unity-cli: bản cũ\n'
                'cli script eval --typo x  # unity-cli: ≥1.0\n'
                'cli script eval_file --typo x  # unity-cli: bản cũ\n')
    new_err = check("a.sh", dual_src, catalog, options)[3]
    old_err = check("a.sh", dual_src, legacy_cat, options)[3]
    dual_ok = (len(new_err) == 1 and "a.sh:5:" in new_err[0]) and (len(old_err) == 1 and "a.sh:6:" in old_err[0])
    bad += not dual_ok
    print("%s cặp nhánh ≥1.0 và bản cũ theo đời Editor%s" % ("ok  " if dual_ok else "SAI ",
          "" if dual_ok else " — 1.0=%s, cũ=%s" % (new_err, old_err)))
    extra = 1
    for label_ic, got_ic, want_ic in (
        ("nhận đường dẫn Tools~ và manifest gói",
         all(map(cli_touched, ("Tools~/a.sh", "Assets/Hx/Tools~/b.py", "Packages/manifest.json", "Packages/packages-lock.json"))), True),
        ("bỏ qua code C# và file ngoài Tools~",
         any(map(cli_touched, ("Assets/A.cs", "Tools~/readme.md", "Assets/MyTools~Extra/a.py"))), False),
    ):
        ok_ic = got_ic is want_ic
        bad += not ok_ic
        extra += 1
        print("%s --if-changed: %s" % ("ok  " if ok_ic else "SAI ", label_ic))
    if shutil.which("git"):
        aff = _load_affected_tests()
        with tempfile.TemporaryDirectory(prefix="cli_check_", ignore_cleanup_errors=True) as tmp:
            root = pathlib.Path(tmp).resolve()
            marker = aff.base_path(root)
            for rel, txt in ((".gitignore", "/Library/\n"), ("Assets/A.cs", "class A {}\n"), ("Tools~/x.sh", "echo 1\n")):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(txt, encoding="utf-8")
            for gargs in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "init"]):
                subprocess.run(["git", "-C", str(root), *gargs], check=True, capture_output=True)
            missing_ok = cli_check_needed(root, marker) is True
            aff.snapshot(root, marker)
            (root / "Assets/A.cs").write_text("class A2 {}\n", encoding="utf-8")
            cs_only_ok = cli_check_needed(root, marker) is False
            (root / "Tools~/x.sh").write_text("echo 2\n", encoding="utf-8")
            aff.snapshot(root, marker)
            dirty_tool_ok = cli_check_needed(root, marker) is True
            for label_ic, ok_ic in (("chưa có mốc tested-at thì chạy", missing_ok),
                                    ("mốc sạch hoặc chỉ sửa .cs thì bỏ qua", cs_only_ok),
                                    ("Tools~ đang sửa chưa commit vẫn chạy", dirty_tool_ok)):
                bad += not ok_ic
                extra += 1
                print("%s --if-changed: %s" % ("ok  " if ok_ic else "SAI ", label_ic))
    total = len(cases) + 1 + extra
    print("cli_check selftest: %d/%d ca đúng" % (total - bad, total))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
