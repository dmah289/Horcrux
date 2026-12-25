"""Kiểm mốc "đã test" của affected_tests.py đứng cạnh file này: file nào bị coi là đổi sau một lượt test.

    python -X utf8 -I affected_tests_test.py

Mỗi tình huống một project git tạm có một submodule `Lib`, chạy cùng lúc. Không chạm Editor hay project thật.
"""
import concurrent.futures
import importlib.util
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("affected_tests", HERE / "affected_tests.py")
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "protocol.file.allow=always", *args],
                          check=True, capture_output=True, text=True, encoding="utf8").stdout


def write(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf8"))


def commit(folder):
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "-m", "x")


def tested(root):
    A.snapshot(root, A.base_path(root))


# Mỗi tình huống nhận project vừa commit sạch và vừa test xong, sửa nó; trả danh sách file phải bị coi là đổi (None: thiếu mốc).
def edit(root):
    write(root, "Assets/A.cs", "class A2 {}\n")
    return ["Assets/A.cs"]


def commit_after_test(root):
    edit(root)
    write(root, "Assets/Mới.cs", "class New {}\n")
    write(root, "Lib/L.cs", "class L2 {}\n")
    tested(root)
    commit(root / "Lib")
    commit(root)
    return []


def edit_after_test(root):
    write(root, "Assets/A.cs", "class A2 {}\n")
    write(root, "Assets/B.cs", "class B2 {}\n")
    write(root, "Assets/Mới.cs", "class New {}\n")
    tested(root)
    write(root, "Assets/A.cs", "class A3 {}\n")
    write(root, "Assets/Mới.cs", "class New2 {}\n")
    return ["Assets/A.cs", "Assets/Mới.cs"]


def back_to_commit(root):
    edit(root)
    tested(root)
    write(root, "Assets/A.cs", "class A {}\n")
    return ["Assets/A.cs"]


def deleted(root):
    (root / "Assets/A.cs").unlink()
    tested(root)
    (root / "Assets/B.cs").unlink()
    return ["Assets/B.cs"]


def restored(root):
    (root / "Assets/A.cs").unlink()
    tested(root)
    write(root, "Assets/A.cs", "class A {}\n")
    return ["Assets/A.cs"]


def submodule(root):
    write(root, "Lib/L.cs", "class L2 {}\n")
    commit(root / "Lib")
    return ["Lib/L.cs"]


def line_endings(root):
    write(root, "Assets/A.cs", "class A2 {}\n")
    tested(root)
    write(root, "Assets/A.cs", "class A2 {}\r\n")
    return []


def commit_only_marker(root):
    A.base_path(root).write_text(".\t%s\nLib\t%s\n" % (git(root, "rev-parse", "HEAD").strip(), git(root / "Lib", "rev-parse", "HEAD").strip()), encoding="utf8")
    return edit(root)


def missing_commit(root):
    A.base_path(root).write_text(".\t%s\nLib\t%s\n" % ("0" * 40, git(root / "Lib", "rev-parse", "HEAD").strip()), encoding="utf8")
    return None


CASES = {
    "chưa sửa gì sau khi test": lambda root: [],
    "sửa một file": edit,
    "test lúc chưa commit rồi commit đúng bản đó, cả file mới và submodule": commit_after_test,
    "sửa tiếp sau khi test, file kia giữ nguyên": edit_after_test,
    "trả file về bản commit, bản đó chưa test": back_to_commit,
    "test khi đã xoá một file, rồi xoá file khác": deleted,
    "test khi đã xoá, rồi có lại file": restored,
    "submodule có commit mới": submodule,
    "chỉ đổi đuôi dòng": line_endings,
    "mốc chỉ ghi commit": commit_only_marker,
    "commit mốc không còn": missing_commit,
}


def run_case(template, root, act):
    shutil.copytree(template, root)
    tested(root)
    want = act(root)
    changed, _ = A.changed_files(root)
    return want, None if changed is None else sorted(changed)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    red = 0
    with tempfile.TemporaryDirectory(prefix="affected_tests_", ignore_cleanup_errors=True) as temp:
        top = pathlib.Path(temp).resolve()
        for name, files in (("lib", {"L.cs": "class L {}\n"}), ("template", {".gitignore": "/Library/\n", "Assets/A.cs": "class A {}\n", "Assets/B.cs": "class B {}\n"})):
            os.mkdir(top / name)
            git(top / name, "init", "-q")
            git(top / name, "config", "core.autocrlf", "true")
            for file, text in files.items():
                write(top / name, file, text)
            if name == "template":
                git(top / name, "submodule", "--quiet", "add", str(top / "lib"), "Lib")
                git(top / name / "Lib", "config", "core.autocrlf", "true")
            commit(top / name)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            runs = [pool.submit(run_case, top / "template", top / ("p%d" % i), act) for i, act in enumerate(CASES.values())]
        for name, run in zip(CASES, runs):
            want, got = run.result()
            red += got != want
            print("%s %s: %s%s" % ("ok  " if got == want else "FAIL", name, got, "" if got == want else " · phải là %s" % want))
    print("selftest: " + ("đỏ %d" % red if red else "xanh (%d tình huống)" % len(CASES)))
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
