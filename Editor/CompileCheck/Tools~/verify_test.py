"""Kiểm verify.sh đứng cạnh file này bằng một Unity CLI giả: mã thoát, mốc last-ok, dòng cuối của năm tình huống.

    python -X utf8 -I verify_test.py

Mỗi tình huống một project giả trong thư mục tạm, chạy cùng lúc. Không chạm Editor hay project thật.
"""
import concurrent.futures
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
UNITY = """#!/usr/bin/env bash
case "$*" in
  status*) printf '7800\\tready\\t%s\\t6000\\t1\\n' "$3" ;;
  *recompile_status*) cat "$FAKE_PROJECT/recompile.json" ;;
  *"test run"*) cat "$FAKE_PROJECT/tests.json" ;;
  *) echo '{}' ;;
esac
"""
CLEAN = {"status": "up_to_date"}
BROKEN = {"status": "completed", "failed": True, "errors": ["CS1"]}
# tên: (fail có sẵn, trạng thái N.A.One, N.A.Two, recompile) → (mã, có last-ok, chữ ở dòng cuối)
CASES = {
    "mọi test pass": (("", "Passed", "Passed", CLEAN), (0, True, "verify: OK (")),
    "chỉ còn fail có sẵn": (("N.A.Two", "Passed", "Failed", CLEAN), (0, True, "verify: OK (1 fail có sẵn: Fake; 0 fail mới)")),
    "fail mới": (("N.A.Zero", "Passed", "Failed", CLEAN), (1, False, "verify: FAIL tests")),
    "fail có sẵn và fail mới": (("N.A.Two", "Failed", "Failed", CLEAN), (1, False, "verify: FAIL tests")),
    "biên dịch lỗi": (("N.A.Two", "Passed", "Failed", BROKEN), (1, False, "verify: FAIL recompile")),
}


def bash_path():
    spec = importlib.util.spec_from_file_location("run_bash", HERE / "run_bash.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.find_bash()


def run_case(bash, unity, project, given):
    known, one, two, recompile = given
    state = project / "Library" / "HorcruxVerify"
    state.mkdir(parents=True)
    (project / "Assets").mkdir()
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    if known:
        (state / "Fake.fail").write_text(f"2026-01-01 10:00 @abc\n{known}\n", encoding="utf-8", newline="\n")
    (project / "tests.json").write_text(json.dumps({"success": True, "Summary": {"Total": 2}, "Results": [
        {"FullName": "N.A.One", "Status": one}, {"FullName": "N.A.Two", "Status": two, "Message": "x"}]}), encoding="utf-8")
    (project / "recompile.json").write_text(json.dumps(recompile), encoding="utf-8")
    env = dict(os.environ, FAKE_PROJECT=project.as_posix(), UNITY_CLI=unity.as_posix())
    r = subprocess.run([bash, (HERE / "verify.sh").as_posix(), "--project", project.as_posix(), "--tests", "Fake", "--all-tests"],
                       env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    last = (r.stdout.strip().splitlines() or [""])[-1]
    return (r.returncode, (state / "last-ok").exists(), last), r.stdout + r.stderr


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    bash = bash_path()
    if not bash:
        print("verify_test: không tìm thấy bash, CHƯA kiểm gì")
        return 2
    red = 0
    with tempfile.TemporaryDirectory(prefix="verify_test_", ignore_cleanup_errors=True) as temp:
        root = pathlib.Path(temp).resolve()
        unity = root / "unity"
        unity.write_text(UNITY, encoding="utf-8", newline="\n")
        unity.chmod(0o755)
        with concurrent.futures.ThreadPoolExecutor(len(CASES)) as pool:
            runs = [pool.submit(run_case, bash, unity, root / f"p{i}", given) for i, (given, _) in enumerate(CASES.values())]
        for (name, (_, want)), run in zip(CASES.items(), runs):
            (code, marked, last), output = run.result()
            good = code == want[0] and marked == want[1] and want[2] in last
            red += not good
            print(f"{'ok  ' if good else 'FAIL'} {name}: mã {code}, last-ok {'có' if marked else 'không'} · {last}")
            if not good:
                print("\n".join("     " + line for line in output.strip().splitlines()[-20:]))
    print("selftest: " + (f"đỏ {red}" if red else f"xanh ({len(CASES)} tình huống)"))
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
