"""Chuyển dự án sang máy khác: tìm thứ git không mang, gói thành zip kèm sha256, bung ở máy kia không ghi đè.
Xem docs/Editor/MachineMove.md.

  machine_move.py scan   [--root <dự án>] [--min-mb 1]           thư mục git bỏ qua hay chưa track, cỡ, memory máy
  machine_move.py pack   --config <move.json> --out <thư mục> [--root <dự án>]
  machine_move.py verify --from <thư mục>                          chỉ kiểm sha256 các zip đã tải về
  machine_move.py unpack --from <thư mục> [--root <dự án>]        kiểm sha256, bung, không ghi đè file khác nội dung
  machine_move.py selftest

move.json: {"items": [{"name": "<tên gói>", "paths": ["<glob từ gốc dự án>", ...], "why": "<vì sao máy mới cần>"}]}
<root> mặc định là thư mục cha gần nhất có cả ProjectSettings/ và Assets/, không có thì thư mục hiện tại.
Mã thoát: 0 sạch · 1 có zip hỏng, file khác nội dung hay thiếu · 2 dùng sai.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import zipfile
import zlib

# Đã nén sẵn: nén lại chỉ tốn thời gian.
STORED = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".webm", ".mov", ".zip", ".onnx", ".gz", ".7z", ".mp3",
          ".ogg", ".unitypackage", ".bundle"}
SKIP_PARTS = {"__pycache__", ".git"}


class Usage(Exception):
    """Dùng sai: in ra stderr, thoát 2."""


def project_root(start):
    p = pathlib.Path(start).resolve()
    for d in (p, *p.parents):
        if (d / "ProjectSettings").is_dir() and (d / "Assets").is_dir():
            return d
    return p


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def crc32(path):
    c = 0
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            c = zlib.crc32(block, c)
    return c


def files_of(root, patterns):
    out = set()
    for pat in patterns:
        for hit in root.glob(pat):
            if hit.is_file():
                out.add(hit)
            elif hit.is_dir():
                out.update(p for p in hit.rglob("*") if p.is_file())
    return sorted(p for p in out if not SKIP_PARTS & set(p.relative_to(root).parts))


# ---------------------------------------------------------------- scan

def git_lines(repo, *args):
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    return p.stdout.decode("utf-8", "replace").split("\0") if p.returncode == 0 else []


def size_of(path):
    if path.is_file():
        return path.stat().st_size
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def repos(root):
    """Gốc dự án và mọi submodule đã checkout bên dưới, đường dẫn tương đối."""
    out, todo = [], [pathlib.Path(".")]
    while todo:
        rel = todo.pop()
        out.append(rel)
        for line in git_lines(root / rel, "ls-files", "-s", "-z"):
            if line.startswith("160000 "):
                sub = rel / line.split("\t", 1)[1]
                if (root / sub / ".git").exists():
                    todo.append(sub)
    return out


def claude_memory(root):
    """Memory máy của Claude Code cho thư mục này: ~/.claude/projects/<đường dẫn, ký tự lạ thành '-'>/memory."""
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(root))
    return pathlib.Path.home() / ".claude" / "projects" / slug / "memory"


def antigravity_local(home=None):
    """Cấu hình máy cục bộ của Antigravity dưới ~/.gemini: chỉ đọc tên rule, tên server MCP (tuyệt đối không đọc bí mật), tên plugin."""
    base = (pathlib.Path(home) if home is not None else pathlib.Path.home()) / ".gemini"
    rules, mcp_servers, plugins, errors = [], [], [], []
    try:
        if not base.is_dir():
            return {"base": base, "rules": rules, "mcp_servers": mcp_servers, "plugins": plugins, "errors": errors}
    except OSError as e:
        errors.append(f"{base}: {type(e).__name__}")
        return {"base": base, "rules": rules, "mcp_servers": mcp_servers, "plugins": plugins, "errors": errors}

    for fname in ("AGENTS.md", "GEMINI.md"):
        cand = base / fname
        try:
            if cand.is_file():
                rules.append(cand)
        except OSError as e:
            errors.append(f"{fname}: {type(e).__name__}")

    rules_dir = base / "config" / "rules"
    try:
        if rules_dir.is_dir():
            rules.extend(sorted(p for p in rules_dir.glob("*.md") if p.is_file()))
    except OSError as e:
        errors.append(f"config/rules: {type(e).__name__}")

    mcp_cfg = base / "config" / "mcp_config.json"
    try:
        if mcp_cfg.is_file():
            raw = json.loads(mcp_cfg.read_text(encoding="utf-8"))
            if isinstance(raw, dict) and isinstance(raw.get("mcpServers"), dict):
                mcp_servers = sorted(str(k) for k in raw["mcpServers"].keys())
    except (OSError, ValueError) as e:
        errors.append(f"config/mcp_config.json: {type(e).__name__}")

    plug_dir = base / "config" / "plugins"
    try:
        if plug_dir.is_dir():
            plugins = sorted(p.name for p in plug_dir.iterdir() if p.is_dir())
    except OSError as e:
        errors.append(f"config/plugins: {type(e).__name__}")

    return {"base": base, "rules": rules, "mcp_servers": mcp_servers, "plugins": plugins, "errors": errors}


def format_antigravity_local(info):
    """Định dạng danh sách cấu hình máy Antigravity — không bao giờ in giá trị env/token/command trong mcp_config.json."""
    base = info.get("base", pathlib.Path.home() / ".gemini")
    rules = info.get("rules") or []
    mcp = info.get("mcp_servers") or []
    plugins = info.get("plugins") or []
    errors = info.get("errors") or []
    lines = [f"cấu hình máy Antigravity {base}: {len(rules)} rule · {len(mcp)} MCP · {len(plugins)} plugin"]
    for r in rules:
        try:
            rel = r.relative_to(base).as_posix()
        except ValueError:
            rel = r.name
        lines.append(f"  rule: {rel}")
    if mcp:
        lines.append("  MCP (chỉ tên server): " + ", ".join(mcp))
    if plugins:
        lines.append("  plugin: " + ", ".join(plugins))
    for err in errors:
        lines.append(f"  (không đọc được: {err})")
    if rules or mcp or plugins:
        lines.append("  máy mới không nhận các mục này: luật dự án dời vào repo, cài lại MCP/plugin theo Agent/SETUP.md")
    return "\n".join(lines)


def cmd_scan(a):
    root = a.root
    rows = []
    for rel in repos(root):
        for item in git_lines(root / rel, "status", "--porcelain=v1", "-z", "--ignored", "--untracked-files=normal"):
            if item[:3] in ("!! ", "?? "):
                path = rel / item[3:].rstrip("/")
                rows.append((size_of(root / path), "bỏ qua" if item[0] == "!" else "chưa track", path.as_posix()))
    rows.sort(reverse=True)
    shown = [r for r in rows if r[0] >= a.min_mb * 2 ** 20]
    print(f"thứ git không mang ({len(rows)} mục, in {len(shown)} mục từ {a.min_mb} MB):")
    for size, kind, path in shown:
        print(f"  {size / 2 ** 20:8.1f} MB  {kind:10}  {path}")
    print(f"  tổng {sum(r[0] for r in rows) / 2 ** 20:.0f} MB")
    mem = claude_memory(root)
    try:
        files = sorted(mem.glob("*.md")) if mem.is_dir() else []
        mem_err = None
    except OSError as e:
        files, mem_err = [], type(e).__name__
    print(f"memory máy {mem}: {len(files)} file" + (f" (không đọc được: {mem_err})" if mem_err else ""))
    for f in files:
        try:
            desc = next((l[12:].strip() for l in f.read_text(encoding="utf-8", errors="replace").splitlines()
                         if l.startswith("description:")), "")
        except OSError:
            desc = ""
        print(f"  {f.name}" + (f" — {desc}" if desc else ""))
    if files:
        print("  máy mới không nhận các file này: chỉ để lại sự thật của máy (đường dẫn, bản đã cài); luật, bài học dời vào repo")
    print(format_antigravity_local(antigravity_local()))
    return 0


# ---------------------------------------------------------------- pack, verify, unpack

def load_config(path):
    try:
        items = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))["items"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Usage(f"{path}: không đọc được items ({e})")
    names = [i.get("name") for i in items]
    bad = [n for n in names if not isinstance(n, str) or not re.fullmatch(r"[\w.-]+", n)]
    if bad or len(set(names)) != len(names) or not all(isinstance(i.get("paths"), list) for i in items):
        raise Usage(f"{path}: mỗi mục cần name (chữ, số, . _ -) không trùng và paths là danh sách")
    return items


def cmd_pack(a):
    root, dest = a.root, pathlib.Path(a.out)
    items = load_config(a.config)
    dest.mkdir(parents=True, exist_ok=True)
    manifest = []
    for item in items:
        files = files_of(root, item["paths"])
        if not files:
            print(f"bỏ qua  {item['name']}: không có {', '.join(item['paths'])}")
            continue
        zpath = dest / f"{item['name']}.zip"
        size = 0
        with zipfile.ZipFile(zpath, "w", allowZip64=True) as z:
            for p in files:
                kind = zipfile.ZIP_STORED if p.suffix.lower() in STORED else zipfile.ZIP_DEFLATED
                z.write(p, p.relative_to(root).as_posix(), compress_type=kind)
                size += p.stat().st_size
        manifest.append({"name": item["name"], "zip": zpath.name, "sha256": sha256(zpath), "files": len(files),
                         "bytes": size, "from": ", ".join(item["paths"]), "why": item.get("why", "")})
        print(f"đã gói  {item['name']}: {len(files)} file, {size / 2 ** 20:.0f} MB → {zpath.name} "
              f"{zpath.stat().st_size / 2 ** 20:.0f} MB")
    (dest / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"manifest.json: {len(manifest)} gói ở {dest}")
    return 0


def check(src):
    try:
        manifest = json.loads((src / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Usage(f"{src}: không đọc được manifest.json ({e})")
    bad = []
    for m in manifest:
        z = src / m["zip"]
        if not z.is_file():
            bad.append(f"thiếu {m['zip']}")
        elif sha256(z) != m["sha256"]:
            bad.append(f"sai sha256 {m['zip']} (tải lại file này)")
    return manifest, bad


def cmd_verify(a):
    _, bad = check(pathlib.Path(a.src))
    print("ĐỎ: " + "; ".join(bad) if bad else "ok: mọi zip khớp sha256")
    return 1 if bad else 0


def cmd_unpack(a):
    root, src = a.root, pathlib.Path(a.src)
    manifest, bad = check(src)
    if bad:
        print("ĐỎ: " + "; ".join(bad))
        return 1
    red = 0
    for m in manifest:
        with zipfile.ZipFile(src / m["zip"]) as z:
            infos = [i for i in z.infolist() if not i.is_dir()]
            unsafe = [i.filename for i in infos if pathlib.PurePosixPath(i.filename).is_absolute() or ".." in
                      pathlib.PurePosixPath(i.filename).parts]
            if unsafe:
                print(f"ĐỎ  {m['name']}: đường dẫn ra ngoài gốc dự án {unsafe[:3]}; không bung")
                red += 1
                continue
            clash = [i.filename for i in infos if (root / i.filename).is_file() and
                     ((root / i.filename).stat().st_size != i.file_size or crc32(root / i.filename) != i.CRC)]
            if clash:
                print(f"ĐỎ  {m['name']}: {len(clash)} file đã có ở máy này mà khác nội dung, ví dụ {clash[:3]}; không ghi đè")
                red += 1
                continue
            for i in infos:
                if not (root / i.filename).is_file():
                    z.extract(i, root)
        have = sum((root / i.filename).is_file() for i in infos)
        ok = have == len(infos) == m["files"]
        red += not ok
        print(f"{'ok' if ok else 'ĐỎ'}  {m['name']}: {have}/{m['files']} file ở {m['from']}")
    return 1 if red else 0


# ---------------------------------------------------------------- selftest

def cmd_selftest(_):
    fails, total = [], []

    def expect(name, cond):
        total.append(name)
        if not cond:
            fails.append(name)

    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        old, new, out = t / "old", t / "new", t / "out"
        for d in (old / "Models", old / "Captures" / "a" / "raw~", old / "Captures" / "b" / "raw~"):
            d.mkdir(parents=True)
        (old / "Models" / "m.onnx").write_bytes(b"\0" * 5000)
        (old / "Captures" / "a" / "raw~" / "1.png").write_bytes(b"png-a")
        (old / "Captures" / "b" / "raw~" / "n.txt").write_text("note", encoding="utf-8")
        cfg = t / "move.json"
        cfg.write_text(json.dumps({"items": [
            {"name": "models", "paths": ["Models"], "why": "w"},
            {"name": "captures", "paths": ["Captures/*/raw~"]},
            {"name": "none", "paths": ["Missing"]}]}), encoding="utf-8")
        quiet = open(os.devnull, "w", encoding="utf-8")
        real = sys.stdout
        sys.stdout = quiet
        try:
            ns = argparse.Namespace
            expect("pack", cmd_pack(ns(root=old, config=cfg, out=out)) == 0)
            man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            expect("pack: bỏ mục không có, đếm file", [(m["name"], m["files"]) for m in man] == [("models", 1), ("captures", 2)])
            expect("verify sạch", cmd_verify(ns(src=out)) == 0)
            new.mkdir()
            expect("unpack", cmd_unpack(ns(root=new, src=out)) == 0)
            expect("unpack: nội dung đúng", (new / "Captures" / "a" / "raw~" / "1.png").read_bytes() == b"png-a")
            expect("unpack lần hai không đổi gì, vẫn ok", cmd_unpack(ns(root=new, src=out)) == 0)
            (new / "Captures" / "a" / "raw~" / "1.png").write_bytes(b"png-b")  # cùng cỡ, khác nội dung
            expect("file cùng cỡ khác nội dung → đỏ", cmd_unpack(ns(root=new, src=out)) == 1)
            expect("không ghi đè", (new / "Captures" / "a" / "raw~" / "1.png").read_bytes() == b"png-b")
            with open(out / "models.zip", "ab") as f:
                f.write(b"x")
            expect("zip hỏng → verify đỏ", cmd_verify(ns(src=out)) == 1)
            expect("zip hỏng → unpack đỏ", cmd_unpack(ns(root=t / "fresh", src=out)) == 1)
            evil = t / "evil"
            evil.mkdir()
            with zipfile.ZipFile(evil / "x.zip", "w") as z:
                z.writestr("../escape.txt", "x")
            (evil / "manifest.json").write_text(json.dumps([{"name": "x", "zip": "x.zip", "sha256": sha256(evil / "x.zip"),
                                                             "files": 1, "from": "?"}]), encoding="utf-8")
            expect("đường dẫn ra ngoài gốc → đỏ, không ghi", cmd_unpack(ns(root=new, src=evil)) == 1
                   and not (t / "escape.txt").exists())
            bad = t / "bad.json"
            bad.write_text(json.dumps({"items": [{"name": "a b", "paths": []}]}), encoding="utf-8")
            try:
                load_config(bad)
                expect("config tên sai → lỗi", False)
            except Usage:
                expect("config tên sai → lỗi", True)
            expect("claude_memory: ký tự lạ thành '-'",
                   claude_memory(pathlib.Path("D:/a_b/c d")).parent.name == "D--a-b-c-d")
            # Antigravity machine-local scan (Review Focus #5: không lộ bí mật trong mcp_config.json)
            fake_home = t / "home"
            (fake_home / ".gemini" / "config" / "rules").mkdir(parents=True)
            (fake_home / ".gemini" / "config" / "plugins" / "my-plugin").mkdir(parents=True)
            (fake_home / ".gemini" / "AGENTS.md").write_text("# Global rules\n", encoding="utf-8")
            (fake_home / ".gemini" / "config" / "rules" / "custom.md").write_text("# Custom\n", encoding="utf-8")
            (fake_home / ".gemini" / "config" / "mcp_config.json").write_text(json.dumps({
                "mcpServers": {
                    "unity-editor": {"command": "unity", "env": {"API_KEY": "SECRET_TOKEN_XYZ"}},
                }
            }), encoding="utf-8")
            ag_fn = globals().get("antigravity_local")
            fmt_fn = globals().get("format_antigravity_local")
            expect("antigravity_local tồn tại", callable(ag_fn) and callable(fmt_fn))
            if callable(ag_fn) and callable(fmt_fn):
                ag = ag_fn(fake_home)
                rule_names = sorted(p.name for p in ag.get("rules", []))
                expect("antigravity_local đọc đủ rules, mcp_servers, plugins",
                       rule_names == ["AGENTS.md", "custom.md"]
                       and ag.get("mcp_servers") == ["unity-editor"]
                       and ag.get("plugins") == ["my-plugin"])
                rendered = fmt_fn(ag)
                expect("format_antigravity_local in tên server/plugin/rule và không lộ secret",
                       "unity-editor" in rendered and "my-plugin" in rendered and "AGENTS.md" in rendered
                       and "SECRET_TOKEN_XYZ" not in rendered and "API_KEY" not in rendered)
                empty_ag = ag_fn(t / "no-gemini-home")
                expect("thiếu ~/.gemini trả rỗng không lỗi",
                       empty_ag.get("rules") == [] and empty_ag.get("mcp_servers") == [] and empty_ag.get("plugins") == [])
        finally:
            sys.stdout = real
            quiet.close()
    print(f"selftest: {'OK' if not fails else 'ĐỎ'} ({len(total) - len(fails)}/{len(total)})" + "".join(f"\n  ĐỎ {f}" for f in fails))
    return 1 if fails else 0


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--min-mb", type=float, default=1)
    s.set_defaults(run=cmd_scan)
    p = sub.add_parser("pack")
    p.add_argument("--config", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(run=cmd_pack)
    v = sub.add_parser("verify")
    v.add_argument("--from", dest="src", required=True)
    v.set_defaults(run=cmd_verify)
    u = sub.add_parser("unpack")
    u.add_argument("--from", dest="src", required=True)
    u.set_defaults(run=cmd_unpack)
    t = sub.add_parser("selftest")
    t.set_defaults(run=cmd_selftest)
    for x in (s, p, u):
        x.add_argument("--root", help="gốc dự án; mặc định thư mục cha gần nhất có ProjectSettings/ và Assets/")
    a = ap.parse_args(argv)
    if hasattr(a, "root"):
        a.root = pathlib.Path(a.root).resolve() if a.root else project_root(os.getcwd())
    try:
        return a.run(a)
    except Usage as e:
        print(f"lỗi: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
