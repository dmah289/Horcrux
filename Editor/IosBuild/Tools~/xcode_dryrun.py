#!/usr/bin/env python3
"""Chạy các bước IosBuild trên bản sao project Xcode mẫu của Unity, không cần Mac hay build iOS.

Mỗi bước là một class trong `Editor/IosBuild/` có `internal static void Apply(string xcodeProjectPath)`. Tool chép
`Info.plist`, `UnityFramework/Info.plist`, `Unity-iPhone.xcodeproj/project.pbxproj` từ Trampoline của bản Unity vào thư
mục tạm, biên dịch các bước kèm `UNITY_IOS` bằng csc đi kèm Unity, chạy bằng mono của Unity hai lần, rồi in khoá plist
và dòng pbxproj đã đổi. Lần chạy thứ hai phải không đổi gì: Unity có thể build chồng (Append) vào thư mục cũ.

Tài liệu: docs/Editor/IosBuild.md › Chạy thử ngoài Mac.
"""
import argparse
import os
import pathlib
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile

STEPS_DIR = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE_FILES = ["Info.plist", "UnityFramework/Info.plist", "Unity-iPhone.xcodeproj/project.pbxproj"]
FRAMEWORK = ["mscorlib", "System", "System.Core", "System.Xml", "System.Xml.Linq"]

RUNNER = """
using System;
using System.Linq;
using System.Reflection;
static class DryRunMain
{
    static int Main(string[] args)
    {
        var dir = args[0];
        var steps = typeof(DryRunMain).Assembly.GetTypes()
            .Select(t => t.GetMethod("Apply", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public,
                                     null, new[] { typeof(string) }, null))
            .Where(m => m != null && m.DeclaringType != typeof(DryRunMain))
            .ToDictionary(m => m.DeclaringType.Name);
        var wanted = args.Length > 1 ? args.Skip(1).ToArray() : steps.Keys.OrderBy(k => k).ToArray();
        foreach (var name in wanted)
        {
            MethodInfo apply;
            if (!steps.TryGetValue(name, out apply))
            {
                // ASCII: mono in theo code page của console, chữ có dấu bị vỡ.
                Console.WriteLine("MISSING " + name + " (available: " + string.Join(", ", steps.Keys) + ")");
                return 2;
            }
            apply.Invoke(null, new object[] { dir });
            Console.WriteLine("RAN " + name);
        }
        return 0;
    }
}
"""


def unity_data_dir(project, explicit):
    if explicit:
        return pathlib.Path(explicit)
    for csproj in sorted(project.glob("*.csproj")):
        match = re.search(r"<HintPath>([^<]*?[\\/]Editor[\\/]Data)[\\/]Managed[\\/]", csproj.read_text(encoding="utf-8"))
        if match:
            return pathlib.Path(match.group(1))
    sys.exit("xcode_dryrun: không thấy bản Unity trong csproj ở gốc project; truyền --unity <…/Editor/Data>")


def parse_value(raw):
    return {"true": True, "false": False}.get(raw.lower(), raw)


def flatten(node, prefix=""):
    if isinstance(node, dict):
        out = {}
        for key, value in node.items():
            out.update(flatten(value, f"{prefix}.{key}" if prefix else key))
        return out
    if isinstance(node, list):
        out = {}
        for i, value in enumerate(node):
            out.update(flatten(value, f"{prefix}[{i}]"))
        return out
    return {prefix: node}


def snapshot(root):
    snap = {}
    for rel in TEMPLATE_FILES:
        path = root / rel
        if rel.endswith(".plist"):
            with open(path, "rb") as f:
                snap[rel] = flatten(plistlib.load(f))
        else:
            snap[rel] = path.read_text(encoding="utf-8").splitlines()
    return snap


def diff(before, after):
    lines = []
    for rel in TEMPLATE_FILES:
        a, b = before[rel], after[rel]
        if isinstance(a, dict):
            for key in sorted(set(a) | set(b)):
                if key not in a:
                    lines.append(f"  {rel}  + {key} = {b[key]!r}")
                elif key not in b:
                    lines.append(f"  {rel}  - {key} (là {a[key]!r})")
                elif a[key] != b[key]:
                    lines.append(f"  {rel}  ~ {key}: {a[key]!r} → {b[key]!r}")
        else:
            removed = [l for l in a if l not in set(b)]
            added = [l for l in b if l not in set(a)]
            lines += [f"  {rel}  - {l.strip()}" for l in removed] + [f"  {rel}  + {l.strip()}" for l in added]
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--step", action="append", default=[],
                        help="tên class bước (không namespace); bỏ trống thì chạy mọi bước có Apply(string)")
    parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE",
                        help="đặt khoá gốc Info.plist trước khi chạy (true/false/chuỗi) — giả lập plugin khác đã ghi")
    parser.add_argument("--project", default=".")
    parser.add_argument("--unity", help="thư mục …/Editor/Data; mặc định lấy từ csproj ở gốc project")
    parser.add_argument("--keep", help="chép thư mục project Xcode sau khi chạy ra đây để mở xem")
    args = parser.parse_args()

    data = unity_data_dir(pathlib.Path(args.project).resolve(), args.unity)
    ios = data / "PlaybackEngines" / "iOSSupport"
    if not (ios / "Trampoline").is_dir():
        sys.exit(f"xcode_dryrun: chưa cài iOS Build Support ({ios} không có Trampoline)")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        xcode = tmp / "xcode"
        for rel in TEMPLATE_FILES:
            (xcode / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ios / "Trampoline" / rel, xcode / rel)
        if args.set:
            info = xcode / "Info.plist"
            with open(info, "rb") as f:
                plist = plistlib.load(f)
            for pair in args.set:
                key, _, value = pair.partition("=")
                plist[key] = parse_value(value)
            with open(info, "wb") as f:
                plistlib.dump(plist, f)
        template = snapshot(xcode)

        runner = tmp / "DryRunMain.cs"
        runner.write_text(RUNNER, encoding="utf-8")
        api = data / "UnityReferenceAssemblies" / "unity-4.8-api"
        refs = [api / f"{n}.dll" for n in FRAMEWORK] + [api / "Facades" / "netstandard.dll"]
        refs += [data / "Managed" / "UnityEngine" / f"{n}.dll" for n in ("UnityEngine.CoreModule", "UnityEditor.CoreModule")]
        refs += sorted(ios.glob("UnityEditor.*.dll"))
        sources = sorted(p for p in STEPS_DIR.rglob("*.cs") if "~" not in p.relative_to(STEPS_DIR).as_posix())
        exe = tmp / "dryrun.exe"
        build = subprocess.run(
            [str(data / "NetCoreRuntime" / "dotnet.exe"), str(data / "DotNetSdkRoslyn" / "csc.dll"), "-nologo",
             "-noconfig", "-nostdlib", "-t:exe", "-define:UNITY_IOS;UNITY_EDITOR", f"-out:{exe}",
             *[f"-r:{r}" for r in refs], str(runner), *map(str, sources)],
            capture_output=True, text=True, encoding="utf-8", errors="replace")
        if build.returncode:
            print("xcode_dryrun: biên dịch LỖI")
            print("\n".join(l for l in build.stdout.splitlines() if " error " in l) or build.stdout[-2000:])
            sys.exit(1)

        env = dict(os.environ, MONO_PATH=os.pathsep.join([str(data / "Managed" / "UnityEngine"), str(ios)]))
        mono = data / "MonoBleedingEdge" / "bin" / "mono.exe"
        results = []
        for run in (1, 2):
            proc = subprocess.run([str(mono), str(exe), str(xcode), *args.step], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", env=env)
            if proc.returncode:
                print(f"xcode_dryrun: lượt {run} LỖI (mã {proc.returncode})")
                print((proc.stdout + proc.stderr)[-3000:])
                sys.exit(1)
            results.append(snapshot(xcode))
        ran = [l[4:] for l in proc.stdout.splitlines() if l.startswith("RAN ")]

        changes = diff(template, results[0])
        rerun = diff(results[0], results[1])
        print(f"xcode_dryrun: chạy {', '.join(ran)} trên Trampoline của {data.parent.parent.name}"
              + (f" (đặt trước: {', '.join(args.set)})" if args.set else ""))
        print("thay đổi so với mẫu:" if changes else "thay đổi so với mẫu: không có")
        for line in changes:
            print(line)
        print("chạy lần hai: ĐỔI — bước không lặp lại an toàn" if rerun else "chạy lần hai: không đổi")
        for line in rerun:
            print(line)
        if args.keep:
            shutil.copytree(xcode, args.keep, dirs_exist_ok=True)
            print(f"đã chép ra {args.keep}")
        sys.exit(1 if rerun else 0)


if __name__ == "__main__":
    main()
