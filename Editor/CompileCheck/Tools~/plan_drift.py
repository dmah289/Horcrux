#!/usr/bin/env python3
"""Cảnh báo bản tạm lệch Plan: file code mà dòng `Bản tạm:` của một Plan trong `Plans/` nêu tên đã đổi, còn chính Plan đó
không đổi. Plan tả code runtime developer sẽ gõ; bản tạm là code dự án chạy thay trong lúc chờ, sửa nó thì Plan phải sửa
cùng lượt — mà code không trỏ ngược về Plan, nên không gì khác nhắc. `verify.sh` gọi mỗi lượt; chạy riêng được.

Dùng:
  python -X utf8 -I plan_drift.py [--project <gốc project>] [--base <git-ref>]
  python -X utf8 -I plan_drift.py --selftest

  --project  gốc project Unity; mặc định thư mục hiện tại.
  --base     so cây làm việc với ref này của dự án; Horcrux so với commit submodule mà ref đó ghi. Bỏ trống thì mỗi repo
             so với HEAD của chính nó (sửa chưa commit, cả file chưa track).
  --selftest chạy các ca dò dòng `Bản tạm:` trên dữ liệu dựng sẵn, không đọc git.

Mã thoát: 0 không Plan nào lệch · 1 có Plan lệch · 2 lỗi git. `verify.sh` chỉ in, không tính là FAIL.
"""
import argparse
import os
import pathlib
import re
import subprocess
import sys

HORCRUX = pathlib.Path(__file__).resolve().parents[3]
PLANS = HORCRUX / "Plans"
STAND_IN = re.compile(r"^\s*(?:\*\*)?Bản tạm:(?:\*\*)?\s*(.*)$")
TICKED = re.compile(r"`([^`]+)`")
BRACES = re.compile(r"\{([^{}]*)\}")
# Bản tạm là code runtime: scene, prefab, tài liệu nhắc trên cùng dòng là chỗ wire hay ghi chú, sửa chúng không làm Plan cũ.
CODE_EXT = (".cs", ".shader", ".hlsl", ".cginc", ".compute")


def expand(token):
    """`Cheat/{A,B}Options.cs` → hai đường dẫn; không có ngoặc nhọn thì giữ nguyên."""
    m = BRACES.search(token)
    if not m:
        return [token]
    return [x for part in m.group(1).split(",") for x in expand(token[:m.start()] + part.strip() + token[m.end():])]


def stand_in_paths(line):
    """(file, thư mục) mà dòng `Bản tạm:` nêu. Đường dẫn có thể rút gọn (`Scripts/X.cs`, `X.cs`) nên so theo đuôi.
    Thư mục chỉ tính là bản tạm khi dòng không nêu file code nào: có file thì thư mục là ngữ cảnh của các file sau nó
    (`Scripts/Utilities/` (`A.cs`, `B.cs`)) — tính cả thư mục thì mọi file anh em trong đó cũng kêu."""
    files, dirs = [], []
    for raw in TICKED.findall(line):
        for token in expand(raw.strip().replace("\\", "/")):
            token = token.removeprefix("./")
            if " " in token or not token:
                continue
            if token.endswith("/"):
                dirs.append(token)
            elif token.lower().endswith(CODE_EXT):
                files.append(token)
    return files, ([] if files else dirs)


def tail_match(path, token):
    """`path` (posix, từ gốc repo) kết thúc bằng `token` ở ranh giới thư mục."""
    return path == token or path.endswith("/" + token)


def under(path, folder):
    return path.startswith(folder) or ("/" + folder) in path


def drifted(plans, changed):
    """plans: {tên Plan: nội dung}; changed: tập đường dẫn posix đã đổi (Plan cũng nằm trong đó khi đổi, dạng `Plans/<tên>`
    hay đường dẫn dài hơn kết thúc bằng nó). Trả [(Plan, [file bản tạm đã đổi])] cho Plan không đổi."""
    out = []
    for name, text in sorted(plans.items()):
        files, dirs = [], []
        for line in text.splitlines():
            m = STAND_IN.match(line)
            # `Bản tạm: không. Cheat cũ (`X.cs`) bị thay…`: đường dẫn sau đó là code cũ sẽ bị thay, không phải bản tạm.
            if m and not m.group(1).lower().startswith("không"):
                f, d = stand_in_paths(m.group(1))
                files += f
                dirs += d
        if not files and not dirs:
            continue
        hit = sorted(p for p in changed if any(tail_match(p, t) for t in files) or any(under(p, d) for d in dirs))
        if hit and not any(tail_match(p, f"Plans/{name}") for p in changed):
            out.append((name, hit))
    return out


# ---------- git ----------

def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace")


def changed_in(repo, base):
    """Đường dẫn tuyệt đối (posix) của file khác `base` ở cây làm việc, kể cả đã stage và chưa track. `--no-renames`:
    file dời hiện ở cả tên cũ lẫn tên mới."""
    top = pathlib.Path(git(repo, "rev-parse", "--show-toplevel").strip())
    names = git(top, "diff", "--name-only", "--no-renames", "-z", base).split("\0")
    names += git(top, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    return {(top / n).as_posix() for n in names if n}


def horcrux_base(project_top, base):
    """Commit submodule Horcrux mà `base` của dự án ghi; Horcrux không phải submodule ở đó thì None."""
    rel = os.path.relpath(HORCRUX, project_top).replace("\\", "/")
    out = git(project_top, "ls-tree", base, "--", rel).split()
    return out[2] if len(out) >= 3 and out[1] == "commit" else None


def collect(project, base):
    project_top = pathlib.Path(git(project, "rev-parse", "--show-toplevel").strip())
    horcrux_top = pathlib.Path(git(HORCRUX, "rev-parse", "--show-toplevel").strip())
    changed = changed_in(project_top, base or "HEAD")
    if horcrux_top.resolve() != project_top.resolve():
        hbase = horcrux_base(project_top, base) if base else "HEAD"
        if hbase is None:
            print(f"plan_drift: {base} không ghi commit submodule Horcrux, Horcrux so với HEAD")
            hbase = "HEAD"
        changed |= changed_in(horcrux_top, hbase)
    return changed


def run(project, base):
    plans = {p.name: p.read_text(encoding="utf-8-sig") for p in sorted(PLANS.glob("*.md"))}
    if not plans:
        print("plan_drift: OK — không có Plan nào trong Plans/")
        return 0
    try:
        changed = collect(project, base)
    except RuntimeError as e:
        print(f"plan_drift: {e}")
        return 2
    root = pathlib.Path(project).resolve().as_posix() + "/"
    hits = drifted(plans, changed)
    for name, files in hits:
        shown = ", ".join(f.removeprefix(root) for f in files)
        print(f"plan_drift: Plans/{name} — bản tạm đổi, Plan không đổi: {shown}")
    since = base or "HEAD"
    if hits:
        print(f"plan_drift: {len(hits)} Plan có bản tạm đổi so với {since} mà Plan không đổi. Đọc Plan: còn tả bản cũ thì "
              "sửa Plan cùng lượt; thay đổi không chạm phần Plan tả thì nêu ở báo cáo")
        return 1
    print(f"plan_drift: OK — không Plan nào có bản tạm đổi mà Plan không đổi (so với {since}, {len(plans)} Plan)")
    return 0


# ---------- selftest ----------

def selftest():
    mover = "# Mover\n\nBản tạm: some-game `Scripts/Feature/Mover.cs` › `Mover` (caller `Driver`, test `Tests/EditMode/MoverTests.cs`).\n"
    plans = {
        "Mover_Plan.md": mover,
        "Cheat_Plan.md": "Bản tạm: g `Assets/_G/Cheat/{Audio,Score}DebugOptions.cs` (`Register`).\n",
        "Dir_Plan.md": "Bản tạm: g `Assets/_G/Scripts/Guide/Core/` (namespace tạm), tài liệu `Scripts/Guide/Guide.md`.\n",
        "Ctx_Plan.md": "Bản tạm: g `Scripts/Utilities/` (`ViewFit.cs`, `ViewCover.cs`) gắn ở `Root.prefab`.\n",
        "Feel_Plan.md": "**Bản tạm:** g `Entities/Piece/PieceCurve.cs`, `PieceTuning.cs`, kết luận ở `Scripts/Notes.md`, wire trong `Main.unity`.\n",
        "None_Plan.md": "Bản tạm: không. Cheat cũ (`Assets/_Core/Time.cs` › `Override`) bị thay ở Chuyển dự án.\n",
        "Body_Plan.md": "Dòng 3\n\nBản tạm cùng công thức đo trên `Scripts/Body.cs`.\n",
    }
    P = "D:/p/Assets/_G/"
    cases = [  # (tên ca, file đổi, Plan phải kêu)
        ("đường dẫn rút gọn khớp theo đuôi", {P + "Scripts/Feature/Mover.cs"}, ["Mover_Plan.md"]),
        ("test nêu trên dòng cũng là bản tạm", {P + "Tests/EditMode/MoverTests.cs"}, ["Mover_Plan.md"]),
        ("Plan đổi cùng lượt thì im", {P + "Scripts/Feature/Mover.cs", "D:/p/Assets/Horcrux/Plans/Mover_Plan.md"}, []),
        ("không file bản tạm nào đổi thì im", {P + "Scripts/Feature/Loader.cs", "D:/p/Assets/Horcrux/Plans/X.md"}, []),
        ("đuôi phải ở ranh giới thư mục", {P + "Scripts/Feature/Mover.cs.meta", P + "Entities/Piece/OldPieceTuning.cs"}, []),
        ("tên file trần khớp ở thư mục bất kỳ", {P + "Entities/Piece/Tuning/PieceTuning.cs"}, ["Feel_Plan.md"]),
        ("tên trong ngoặc nhọn được bung", {"D:/p/Assets/_G/Cheat/ScoreDebugOptions.cs"}, ["Cheat_Plan.md"]),
        ("thư mục không kèm file là bản tạm", {P + "Scripts/Guide/Core/Step/GuideStep.cs"}, ["Dir_Plan.md"]),
        ("tài liệu, scene, prefab trên dòng không tính", {P + "Scripts/Guide/Guide.md", P + "Scripts/Notes.md",
                                                          P + "Scenes/Main.unity", P + "Root.prefab"}, []),
        ("thư mục kèm file chỉ là ngữ cảnh", {P + "Scripts/Utilities/Other.cs"}, []),
        ("file sau thư mục ngữ cảnh khớp", {P + "Scripts/Utilities/ViewCover.cs"}, ["Ctx_Plan.md"]),
        ("dòng in đậm vẫn đọc", {P + "Entities/Piece/PieceCurve.cs"}, ["Feel_Plan.md"]),
        ("`Bản tạm: không` không có bản tạm", {"D:/p/Assets/_Core/Time.cs"}, []),
        ("chữ \"Bản tạm\" giữa thân Plan không phải dòng khai", {P + "Scripts/Body.cs"}, []),
    ]
    bad = 0
    for label, changed, want in cases:
        got = [name for name, _ in drifted(plans, changed)]
        ok = got == want
        bad += not ok
        print(f"{'ok  ' if ok else 'SAI '} {label}" + ("" if ok else f" — cần {want}, ra {got}"))
    print(f"plan_drift selftest: {len(cases) - bad}/{len(cases)} ca đúng")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows mặc định cp1252, không in được tiếng Việt
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--project", default=".")
    ap.add_argument("--base")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--help", "-h", action="store_true")
    a = ap.parse_args()
    if a.help:
        print(__doc__)
        sys.exit(0)
    sys.exit(selftest() if a.selftest else run(a.project, a.base))
