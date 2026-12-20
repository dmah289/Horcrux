"""Tìm builder C# cho Unity csproj: MSBUILD → dotnet trên PATH → MSBuild mới nhất của Rider hoặc Visual Studio.

Dùng chung cho `plan_check.py` và `verify.sh --print-builder` để luật chọn builder chỉ sống ở một nơi và chạy được
trong Windows sandbox không cần Git Bash.

    python -X utf8 -I find_builder.py
    python -X utf8 -I find_builder.py --selftest
"""
import os
import pathlib
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True


def _native_path(raw):
    if os.name == "nt" and len(raw) >= 2 and raw[0] == "/" and raw[1].isalpha() and (len(raw) == 2 or raw[2] == "/"):
        return f"{raw[1].upper()}:{raw[2:]}"
    return raw


def _find_msbuild(roots):
    patterns = (
        "Program Files/JetBrains/*/tools/MSBuild/Current/Bin/MSBuild.exe",
        "Program Files/Microsoft Visual Studio/*/*/MSBuild/Current/Bin/MSBuild.exe",
    )
    hits = []
    for root in roots:
        try:
            if not root.exists():
                continue
            for pat in patterns:
                for cand in root.glob(pat):
                    if cand.is_file():
                        hits.append(cand)
        except OSError:
            continue
    if not hits:
        return None
    hits.sort(key=lambda p: p.as_posix())
    return str(hits[-1])


def find_builder(env=None, which=shutil.which, roots=None):
    """Trả (builder, lỗi): `builder` là `"dotnet"` hoặc đường dẫn native tới `MSBuild.exe`."""
    env = os.environ if env is None else env
    msb = (env.get("MSBUILD") or "").strip()
    if msb:
        native = _native_path(msb)
        if pathlib.Path(native).is_file():
            return native, None
        return None, f"build: MSBuild không có ở {msb}"
    if which("dotnet"):
        return "dotnet", None
    if roots is None:
        roots = [pathlib.Path(f"{d.upper()}:/") for d in "cdefgh"] if os.name == "nt" else []
    found = _find_msbuild(roots)
    if found:
        return found, None
    return None, ("build: không có dotnet trên PATH, không tìm thấy MSBuild của Rider hay Visual Studio. "
                  "Đặt MSBUILD=<đường dẫn MSBuild.exe>")


def selftest():
    fails, total = [], []

    def expect(name, cond):
        total.append(name)
        if not cond:
            fails.append(name)

    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        custom = root / "custom" / "MSBuild.exe"
        custom.parent.mkdir(parents=True)
        custom.write_text("", encoding="utf-8")

        rider_old = root / "Program Files" / "JetBrains" / "JetBrains Rider 2024.1" / "tools" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe"
        rider_new = root / "Program Files" / "JetBrains" / "JetBrains Rider 2025.2" / "tools" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe"
        vs_msb = root / "Program Files" / "Microsoft Visual Studio" / "2022" / "Community" / "MSBuild" / "Current" / "Bin" / "MSBuild.exe"
        for p in (rider_old, rider_new, vs_msb):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("", encoding="utf-8")

        no_dotnet = lambda _: None
        has_dotnet = lambda cmd: "C:/dotnet/dotnet.exe" if cmd == "dotnet" else None

        b, err = find_builder(env={"MSBUILD": str(custom)}, which=no_dotnet, roots=[root])
        expect("MSBUILD tồn tại thắng tất cả", b == str(custom) and err is None)

        missing = str(root / "nope" / "MSBuild.exe")
        b, err = find_builder(env={"MSBUILD": missing}, which=has_dotnet, roots=[root])
        expect("MSBUILD không tồn tại báo lỗi", b is None and err is not None and missing in err)

        b, err = find_builder(env={}, which=has_dotnet, roots=[root])
        expect("không MSBUILD dùng dotnet trên PATH", b == "dotnet" and err is None)

        b, err = find_builder(env={}, which=no_dotnet, roots=[root])
        expect("không dotnet lấy MSBuild mới nhất", b == str(vs_msb) and err is None)

        empty = root / "empty"
        empty.mkdir()
        b, err = find_builder(env={}, which=no_dotnet, roots=[empty])
        expect("không có builder nào báo lỗi", b is None and err is not None and "MSBUILD" in err)

    print(f"selftest: {'OK' if not fails else 'ĐỎ'} ({len(total) - len(fails)}/{len(total)})" +
          "".join(f"\n  ĐỎ {f}" for f in fails))
    return 1 if fails else 0


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:] if argv is None else argv
    if args == ["--selftest"]:
        return selftest()
    if args:
        print(__doc__)
        return 2
    builder, err = find_builder()
    if err:
        print(err)
        return 1
    print(builder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
