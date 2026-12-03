#!/usr/bin/env python3
"""Biên dịch một assembly Unity như khi target là nền tảng khác, không đổi target của Editor.

Unity chỉ đặt define của target đang mở, nên code bọc `#if UNITY_IOS` không được recompile, test hay build csproj nào
kiểm khi target là Android (và ngược lại). Tool đọc csproj Unity sinh cho assembly, đổi bộ define nền tảng, thêm DLL
module nền tảng trong `PlaybackEngines/`, rồi biên dịch bằng csc đi kèm bản Unity — chỉ cần bản Unity đã cài.

Tài liệu: docs/Editor/CompileCheck.md › define_check.py.
"""
import argparse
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


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csproj", required=True, action="append",
                        help="csproj Unity sinh ở gốc project; lặp cờ hoặc phẩy để kiểm nhiều assembly")
    parser.add_argument("--platform", required=True, choices=sorted(PLATFORM_DEFINE))
    parser.add_argument("--define", action="append", default=[], help="define thêm (scripting define của nền tảng đích)")
    parser.add_argument("--project", default=".")
    args = parser.parse_args()

    project = pathlib.Path(args.project).resolve()
    names = [n for raw in args.csproj for n in raw.split(",") if n]
    failed = 0
    for name in names:
        failed += check(project, project / name, args.platform, args.define)
    sys.exit(1 if failed else 0)


def check(project, csproj, platform, extra_defines):
    if not csproj.is_file():
        print(f"define_check {csproj.name}: không có file — mở Editor để Unity sinh csproj, tên lấy từ .asmdef")
        return 1
    root = ET.parse(csproj).getroot()
    refs = hint_paths(root)
    data = unity_data_dir(refs)

    current = [d for d in text(root, "DefineConstants").split(";") if d]
    # Bỏ define của mọi nền tảng di động rồi thêm bộ của đích; giữ scripting define của dự án.
    drop = re.compile("|".join(p.pattern for p in PLATFORM_DEFINE.values()))
    defines = [d for d in current if not drop.search(d)] + ADDED_DEFINES[platform] + extra_defines

    playback = sorted((data / "PlaybackEngines" / PLAYBACK_DIR[platform]).glob("UnityEditor.*.dll"))
    if not playback:
        print(f"define_check {csproj.stem}: chưa cài module {PLAYBACK_DIR[platform]} ở {data / 'PlaybackEngines'}")
        return 1
    # Assembly cùng dự án nối bằng ProjectReference; lấy DLL Unity đã biên dịch theo target hiện tại.
    scripts = project / "Library" / "ScriptAssemblies"
    project_refs = [scripts / (pathlib.Path(p).stem + ".dll") for p in items(root, "ProjectReference")]
    # csproj đã mang thư viện .NET theo mức API của assembly (unity-4.8-api hay NetStandard); không thêm bộ nào khác.
    references = [pathlib.Path(r) for r in refs] + project_refs + playback
    missing = [r for r in references if not r.is_file()]
    references = [r for r in references if r.is_file()]

    sources = [project / s for s in items(root, "Compile")]
    analyzers = [a for a in items(root, "Analyzer") if pathlib.Path(a).is_file()]
    lang = text(root, "LangVersion") or "9.0"
    nowarn = text(root, "NoWarn")
    unsafe = text(root, "AllowUnsafeBlocks").lower() == "true"

    with tempfile.TemporaryDirectory() as tmp:
        rsp = pathlib.Path(tmp) / "args.rsp"
        lines = ["-nologo", "-nostdlib", "-t:library", f"-langversion:{lang}",
                 f"-out:{pathlib.Path(tmp) / (csproj.stem + '.dll')}", "-define:" + ";".join(defines)]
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
    tag = f"define_check {csproj.stem} [{platform}]"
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
