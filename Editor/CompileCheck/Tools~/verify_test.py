"""Kiểm verify.sh đứng cạnh file này bằng một Unity CLI giả: mã thoát, dòng cuối, số lượt test gửi đi, mốc last-ok, mốc chọn test.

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
# CLI giả là .cmd vì cả bash (verify.sh) lẫn Python (run_editmode.py) gọi nó. Đọc hết stdin như CLI thật có thể làm.
UNITY = '@"%s" -X utf8 -I "%%~dp0fake_unity.py" %%*\n' % sys.executable
FAKE = r'''import json, os, pathlib, sys
sys.stdin.read()
project, line = pathlib.Path(os.environ["FAKE_PROJECT"]), " ".join(sys.argv[1:])
answers, sent = project / "Library" / "answers.json", project / "Library" / "sent.json"
if line.startswith("status"):
    print("7800\tready\t%s\t6000\t1" % sys.argv[3])
elif "recompile_status" in line:
    print((project / "Library" / "recompile.json").read_text(encoding="utf8"))
elif "test_state.cs" in line:
    print('{"success": true, "result": "0 0"}')
elif "test run" in line:
    left = json.loads(answers.read_text(encoding="utf8"))
    sent.write_text(json.dumps(left[0]), encoding="utf8")
    print('{"success": true, "result": "running"}')
    answers.write_text(json.dumps(left[1:]), encoding="utf8")
    if (project / "Library" / "edit").exists():
        (project / "Assets" / "A.cs").write_text("class A3 {}\n", encoding="utf8")
elif "test status" in line:
    print(sent.read_text(encoding="utf8"))
else:
    print("{}")
'''


def run(one, two, total=2):
    return {"status": "completed", "summary": {"total": total}, "results": [
        {"FullName": "N.A.One", "Status": one}, {"FullName": "N.A.Two", "Status": two, "Message": "x"}]}


CLEAN = {"status": "up_to_date"}
BROKEN = {"status": "completed", "failed": True, "errors": ["CS1"]}
PASS, SHORT = run("Passed", "Passed"), run("Passed", "Passed", total=5)
# tên: (fail có sẵn, câu trả lời của từng lượt test, recompile, assembly, có sửa file giữa lượt)
#      → (mã, chữ ở dòng cuối, số lượt test gửi đi, file còn bị coi là đổi sau lượt này)
CASES = {
    "mọi test pass": (("", [PASS], CLEAN, "Fake", False), (0, "verify: OK (", 1, [])),
    "chỉ còn fail có sẵn": (("N.A.Two", [run("Passed", "Failed")], CLEAN, "Fake", False), (0, "verify: OK (1 fail có sẵn: Fake; 0 fail mới)", 1, [])),
    "fail mới": (("N.A.Zero", [run("Passed", "Failed")], CLEAN, "Fake", False), (1, "verify: FAIL tests", 1, None)),
    "fail có sẵn và fail mới": (("N.A.Two", [run("Failed", "Failed")], CLEAN, "Fake", False), (1, "verify: FAIL tests", 1, None)),
    "biên dịch lỗi": (("N.A.Two", [PASS], BROKEN, "Fake", False), (1, "verify: FAIL recompile", 0, None)),
    "kết quả thiếu test thì gửi lại, assembly sau vẫn chạy": (("", [SHORT, PASS, PASS], CLEAN, "Fake,Fake2", False), (0, "verify: OK (", 3, [])),
    "hai lượt liền thiếu test": (("", [SHORT, SHORT, PASS], CLEAN, "Fake", False), (1, "verify: FAIL tests", 2, None)),
    "file sửa trong lúc test vẫn còn phải test": (("", [PASS], CLEAN, "Fake", True), (0, "verify: OK (", 1, ["Assets/A.cs"])),
}


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_case(bash, unity, project, given):
    known, answers, recompile, assemblies, edit = given
    library, state = project / "Library", project / "Library" / "HorcruxVerify"
    state.mkdir(parents=True)
    (project / "Assets").mkdir()
    (project / ".gitignore").write_text("/Library/\n", encoding="utf-8")
    (project / "Assets" / "A.cs").write_text("class A {}\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"]):
        subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True)
    (project / "Assets" / "A.cs").write_text("class A2 {}\n", encoding="utf-8")  # sửa của task, chưa commit
    if known:
        (state / "Fake.fail").write_text(f"2026-01-01 10:00 @abc\n{known}\n", encoding="utf-8", newline="\n")
    (library / "answers.json").write_text(json.dumps(answers), encoding="utf-8")
    (library / "recompile.json").write_text(json.dumps(recompile), encoding="utf-8")
    if edit:
        (library / "edit").touch()
    env = dict(os.environ, FAKE_PROJECT=project.as_posix(), UNITY_CLI=unity.as_posix())
    r = subprocess.run([bash, (HERE / "verify.sh").as_posix(), "--project", project.as_posix(), "--tests", assemblies, "--all-tests"],
                       env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    sent = len(answers) - len(json.loads((library / "answers.json").read_text(encoding="utf-8")))
    changed, _ = load("affected_tests").changed_files(project)
    last = (r.stdout.strip().splitlines() or [""])[-1]
    return (r.returncode, last, sent, None if changed is None else sorted(changed), (state / "last-ok").exists()), r.stdout + r.stderr


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    bash = load("run_bash").find_bash()
    if not bash:
        print("verify_test: không tìm thấy bash, CHƯA kiểm gì")
        return 2
    red = 0
    with tempfile.TemporaryDirectory(prefix="verify_test_", ignore_cleanup_errors=True) as temp:
        root = pathlib.Path(temp).resolve()
        unity = root / "unity.cmd"
        unity.write_text(UNITY, encoding="utf-8")
        (root / "fake_unity.py").write_text(FAKE, encoding="utf-8")
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            runs = [pool.submit(run_case, bash, unity, root / f"p{i}", given) for i, (given, _) in enumerate(CASES.values())]
        for (name, (_, want)), case in zip(CASES.items(), runs):
            (code, last, sent, changed, marked), output = case.result()
            good = code == want[0] and want[1] in last and (sent, changed) == want[2:] and marked == (code == 0)
            red += not good
            print(f"{'ok  ' if good else 'FAIL'} {name}: mã {code}, {sent} lượt test, còn đổi {changed}, last-ok {'có' if marked else 'không'} · {last}")
            if not good:
                print("\n".join("     " + line for line in output.strip().splitlines()[-20:]))
    print("selftest: " + (f"đỏ {red}" if red else f"xanh ({len(CASES)} tình huống)"))
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
