"""Tìm Git Bash trên Windows (khi `bash` không có trên PATH như PowerShell của Antigravity) và chạy script `.sh`.

    python -X utf8 -I run_bash.py <script.sh> [tham số ...]
    python -X utf8 -I run_bash.py --selftest
"""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

MSYS_SANDBOX_CODES = (0xC0000142, 0xC0000022)


def find_bash(env=None, which=shutil.which, drives="cdefgh"):
    """Đường dẫn tới `bash` (ưu tiên HORCRUX_BASH → PATH → cạnh git.exe → Program Files/Git)."""
    env = os.environ if env is None else env
    override = (env.get("HORCRUX_BASH") or "").strip()
    if override and pathlib.Path(override).is_file():
        return override
    on_path = which("bash")
    if on_path:
        return on_path
    git_exe = which("git")
    if git_exe:
        gp = pathlib.Path(git_exe).resolve()
        for base in (gp.parent, gp.parent.parent):
            for rel in (("bin", "bash.exe"), ("usr", "bin", "bash.exe")):
                cand = base.joinpath(*rel)
                if cand.is_file():
                    return str(cand)
    if os.name == "nt":
        for d in drives:
            for pf in ("Program Files", "Program Files (x86)"):
                for rel in (("Git", "bin", "bash.exe"), ("Git", "usr", "bin", "bash.exe")):
                    cand = pathlib.Path(f"{d.upper()}:/") / pf / pathlib.Path(*rel)
                    try:
                        if cand.is_file():
                            return str(cand)
                    except OSError:
                        continue
    return None


def sandbox_hint(returncode):
    """Lời gợi ý khi Git Bash MSYS2 chết 0xC0000022 / 0xC0000142 trong Windows Sandbox."""
    if returncode and (returncode & 0xFFFFFFFF) in MSYS_SANDBOX_CODES:
        return ("run_bash: Git Bash (MSYS2) thoát mã 0xC0000022 — không khởi động được trong Windows Sandbox. "
                "Chạy riêng lệnh này ngoài sandbox (BypassSandbox).")
    return ""


def selftest():
    fails, total = [], []

    def expect(name, cond):
        total.append(name)
        if not cond:
            fails.append(name)

    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        custom = root / "custom-bash.exe"
        custom.write_text("", encoding="utf-8")

        git_bin = root / "GitA" / "cmd" / "git.exe"
        bash_bin = root / "GitA" / "bin" / "bash.exe"
        git_bin.parent.mkdir(parents=True)
        bash_bin.parent.mkdir(parents=True)
        git_bin.write_text("", encoding="utf-8")
        bash_bin.write_text("", encoding="utf-8")

        git_usr = root / "GitB" / "cmd" / "git.exe"
        bash_usr = root / "GitB" / "usr" / "bin" / "bash.exe"
        git_usr.parent.mkdir(parents=True)
        bash_usr.parent.mkdir(parents=True)
        git_usr.write_text("", encoding="utf-8")
        bash_usr.write_text("", encoding="utf-8")

        no_which = lambda _: None
        expect("HORCRUX_BASH tồn tại thắng tất cả",
               find_bash(env={"HORCRUX_BASH": str(custom)}, which=no_which, drives="") == str(custom))
        expect("bash trên PATH",
               find_bash(env={}, which=lambda c: "/usr/bin/bash" if c == "bash" else None, drives="") == "/usr/bin/bash")
        expect("tìm bin/bash.exe cạnh git.exe",
               find_bash(env={}, which=lambda c: str(git_bin) if c == "git" else None, drives="") == str(bash_bin))
        expect("fallback usr/bin/bash.exe cạnh git.exe",
               find_bash(env={}, which=lambda c: str(git_usr) if c == "git" else None, drives="") == str(bash_usr))
        expect("không có bash trả None và sandbox_hint đúng mã 0xC0000022/0xC0000142",
               find_bash(env={}, which=no_which, drives="") is None
               and "0xC0000022" in sandbox_hint(3221225794)
               and "0xC0000022" in sandbox_hint(-1073741502)
               and "0xC0000022" in sandbox_hint(3221225506)
               and "0xC0000022" in sandbox_hint(-1073741790)
               and sandbox_hint(1) == "")

    print(f"selftest: {'OK' if not fails else 'ĐỎ'} ({len(total) - len(fails)}/{len(total)})" +
          "".join(f"\n  ĐỎ {f}" for f in fails))
    return 1 if fails else 0


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    args = sys.argv[1:] if argv is None else argv
    if args == ["--selftest"]:
        return selftest()
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args else 2
    bash = find_bash()
    if not bash:
        print("run_bash: không tìm thấy bash (Git Bash). Cài Git for Windows hoặc đặt HORCRUX_BASH=<đường dẫn bash.exe>.",
              file=sys.stderr)
        return 2
    r = subprocess.run([bash, *args])
    if os.name == "nt":
        hint = sandbox_hint(r.returncode)
        if hint:
            print(hint, file=sys.stderr)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
