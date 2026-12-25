#!/usr/bin/env python3
"""Biên dịch một assembly Unity như khi target là nền tảng khác, hay với mã ở worktree khác, không chạm Editor.

Unity chỉ đặt define của target đang mở, nên code bọc `#if UNITY_IOS` không được recompile, test hay build csproj nào
kiểm khi target là Android (và ngược lại). Tool đọc csproj Unity sinh cho assembly, đổi bộ define nền tảng, thêm DLL
module nền tảng trong `PlaybackEngines/`, rồi biên dịch bằng csc đi kèm bản Unity — chỉ cần bản Unity đã cài.
`--source` thay mã của một thư mục trong project bằng bản ở chỗ khác: kiểm một merge chưa checkout ở project chính.

Tài liệu: docs/Editor/CompileCheck.md › define_check.py.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

# Define của target hiện tại bị bỏ khi đổi sang nền tảng khác: khớp theo tên.
PLATFORM_DEFINE = {
    "ios": re.compile(r"(^|_)(IOS|IPHONE)(_|$)"),
    "android": re.compile(r"(^|_)ANDROID(_|$)"),
}
# Define tối thiểu của nền tảng đích; define phụ (ENABLE_*, PLATFORM_SUPPORTS_*) không có, nên chỉ đúng cho code rẽ nhánh
# theo các tên này.
ADDED_DEFINES = {
    "ios": ["UNITY_IOS", "UNITY_IPHONE", "PLATFORM_IOS"],
    "android": ["UNITY_ANDROID", "UNITY_ANDROID_API", "PLATFORM_ANDROID"],
}
PLAYBACK_DIR = {"ios": "iOSSupport", "android": "AndroidPlayer"}
MAX_ERRORS = 40
ERROR = re.compile(r"\berror [A-Z]+\d+:")


def text(node, tag):
    found = node.find(f".//{{*}}{tag}")
    if found is None:
        found = node.find(f".//{tag}")
    return found.text if found is not None and found.text else ""


def items(root, tag, attr="Include"):
    return [e.get(attr) for e in root.iter() if e.tag.split("}")[-1] == tag and e.get(attr)]


def hint_paths(root):
    return [e.text for e in root.iter() if e.tag.split("}")[-1] == "HintPath" and e.text]


def unity_data_dir(refs):
    for ref in refs:
        marker = ref.replace("\\", "/").find("/Editor/Data/Managed/")
        if marker >= 0:
            return pathlib.Path(ref.replace("\\", "/")[: marker + len("/Editor/Data")])
    sys.exit("define_check: csproj không có HintPath nào vào Editor/Data/Managed — không biết bản Unity")


def assembly_sources(folder, assembly):
    """File .cs dưới `folder` thuộc `assembly`: asmdef gần nhất phía trên mang tên đó. Bỏ thư mục Unity không import."""
    found = []

    def walk(here, owner):
        for asmdef in here.glob("*.asmdef"):
            owner = json.loads(asmdef.read_text(encoding="utf-8-sig"))["name"]
        for entry in sorted(here.iterdir()):
            if entry.name.startswith(".") or entry.name.endswith("~"):
                continue
            if entry.is_dir():
                walk(entry, owner)
            elif entry.suffix == ".cs" and owner == assembly:
                found.append(entry)

    walk(folder, None)
    return found


def compile_sources(project, listed, assembly, moved):
    """Danh sách file biên dịch. Phần dưới thư mục được thay lấy theo cây ở chỗ mới, không theo csproj: csproj không biết
    file phía kia vừa thêm, và còn liệt kê file phía kia đã xoá."""
    out = [project / s for s in listed]
    for inside, folder in moved:
        out = [s for s in out if inside not in s.parents] + assembly_sources(folder, assembly)
    return out


def dependency_order(deps):
    """Tên assembly xếp sao cho assembly được tham chiếu đứng trước; `deps`: tên → tên nó tham chiếu."""
    done = []

    def visit(name):
        if name in done or name not in deps:
            return
        for dep in deps[name]:
            visit(dep)
        done.append(name)

    for name in deps:
        visit(name)
    return done


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csproj", required=True, action="append",
                        help="csproj Unity sinh ở gốc project; lặp cờ hoặc phẩy để kiểm nhiều assembly")
    parser.add_argument("--platform", choices=sorted(PLATFORM_DEFINE), help="nền tảng đích; bỏ trống thì giữ define của target đang mở")
    parser.add_argument("--source", action="append", default=[], metavar="<thư mục trong project>=<thư mục thay>",
                        help="lấy mã của thư mục đó từ chỗ khác, ví dụ worktree đang merge")
    parser.add_argument("--define", action="append", default=[], help="define thêm (scripting define của nền tảng đích)")
    parser.add_argument("--project", default=".")
    args = parser.parse_args()

    project = pathlib.Path(args.project).resolve()
    if not args.platform and not args.source:
        parser.error("cần --platform, --source hoặc cả hai")
    moved = []
    for raw in args.source:
        inside, _, folder = raw.partition("=")
        inside, folder = project / inside, pathlib.Path(folder or ".").resolve()
        if "=" not in raw or not inside.is_dir() or not folder.is_dir():
            parser.error(f"--source {raw}: cần <thư mục có thật trong project>=<thư mục có thật>")
        moved.append((inside, folder))
    names = [n for raw in args.csproj for n in raw.split(",") if n]
    roots, failed = {}, 0
    for name in names:
        csproj = project / name
        if csproj.is_file():
            roots[csproj.stem] = (csproj, ET.parse(csproj).getroot())
        else:
            print(f"define_check {csproj.name}: không có file — mở Editor để Unity sinh csproj, tên lấy từ .asmdef")
            failed += 1
    deps = {n: [pathlib.Path(p).stem for p in items(root, "ProjectReference")] for n, (_, root) in roots.items()}
    with tempfile.TemporaryDirectory() as built:
        for name in dependency_order(deps):
            failed += check(project, *roots[name], args.platform, args.define, moved, pathlib.Path(built))
    sys.exit(1 if failed else 0)


def check(project, csproj, root, platform, extra_defines, moved, built):
    refs = hint_paths(root)
    data = unity_data_dir(refs)

    defines = [d for d in text(root, "DefineConstants").split(";") if d]
    playback = []
    if platform:
        # Bỏ define của mọi nền tảng di động rồi thêm bộ của đích; giữ scripting define của dự án.
        drop = re.compile("|".join(p.pattern for p in PLATFORM_DEFINE.values()))
        defines = [d for d in defines if not drop.search(d)] + ADDED_DEFINES[platform]
        playback = sorted((data / "PlaybackEngines" / PLAYBACK_DIR[platform]).glob("UnityEditor.*.dll"))
        if not playback:
            print(f"define_check {csproj.stem}: chưa cài module {PLAYBACK_DIR[platform]} ở {data / 'PlaybackEngines'}")
            return 1
    defines += extra_defines
    # Assembly cùng dự án nối bằng ProjectReference: lấy DLL vừa biên dịch trong lượt này, không có thì DLL Unity đã biên
    # dịch theo target hiện tại.
    scripts = project / "Library" / "ScriptAssemblies"
    dlls = [pathlib.Path(p).stem + ".dll" for p in items(root, "ProjectReference")]
    project_refs = [built / d if (built / d).is_file() else scripts / d for d in dlls]
    # csproj đã mang thư viện .NET theo mức API của assembly (unity-4.8-api hay NetStandard); không thêm bộ nào khác.
    references = [pathlib.Path(r) for r in refs] + project_refs + playback
    missing = [r for r in references if not r.is_file()]
    references = [r for r in references if r.is_file()]

    sources = compile_sources(project, items(root, "Compile"), csproj.stem, moved)
    analyzers = [a for a in items(root, "Analyzer") if pathlib.Path(a).is_file()]
    lang = text(root, "LangVersion") or "9.0"
    nowarn = text(root, "NoWarn")
    unsafe = text(root, "AllowUnsafeBlocks").lower() == "true"

    with tempfile.TemporaryDirectory() as tmp:
        rsp = pathlib.Path(tmp) / "args.rsp"
        lines = ["-nologo", "-nostdlib", "-t:library", f"-langversion:{lang}",
                 f"-out:{built / (csproj.stem + '.dll')}", "-define:" + ";".join(defines)]
        if nowarn:
            lines.append(f"-nowarn:{nowarn}")
        if unsafe:
            lines.append("-unsafe")
        lines += [f'-r:"{r}"' for r in references]
        lines += [f'-analyzer:"{a}"' for a in analyzers]
        lines += [f'"{s}"' for s in sources]
        rsp.write_text("\n".join(lines), encoding="utf-8")
        started = time.time()
        result = subprocess.run([str(data / "NetCoreRuntime" / "dotnet.exe"), str(data / "DotNetSdkRoslyn" / "csc.dll"),
                                 "-noconfig", f"@{rsp}"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        seconds = time.time() - started

    errors = sorted({l.strip() for l in result.stdout.splitlines() if ERROR.search(l)})
    tag = f"define_check {csproj.stem} [{platform or 'target đang mở'}]"
    note = f" · bỏ {len(missing)} ref không có trên đĩa" if missing else ""
    if result.returncode == 0:
        print(f"{tag}: OK ({len(sources)} file, {seconds:.1f} s{note})")
        return 0
    print(f"{tag}: LỖI {len(errors)} ({len(sources)} file, {seconds:.1f} s{note})")
    for line in errors[:MAX_ERRORS]:
        print("  " + line.replace(str(project) + "\\", ""))
    if len(errors) > MAX_ERRORS:
        print(f"  … còn {len(errors) - MAX_ERRORS} lỗi")
    if not errors:
        print(result.stdout[-2000:] + result.stderr[-2000:])
    return 1


if __name__ == "__main__":
    main()
