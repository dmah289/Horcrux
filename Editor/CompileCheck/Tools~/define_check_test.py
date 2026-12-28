"""Ca khó cho `define_check.py --source`: chọn file biên dịch theo cây thay thế, thứ tự assembly, đối số sai. Cây giả trong
thư mục tạm, đáp án viết tay; không gọi csc.

  python -X utf8 -I define_check_test.py      mã 0 khi mọi ca xanh
"""
import importlib.util
import pathlib
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
TOOL = pathlib.Path(__file__).with_name("define_check.py")
spec = importlib.util.spec_from_file_location("dc", TOOL)
dc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dc)


def tree(root, files):
    for path, body in files.items():
        f = root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")


def names(root, found):
    return sorted(f.relative_to(root).as_posix() for f in found)


def owner_is_nearest_asmdef(root):
    tree(root, {"a.asmdef": '\ufeff{"name": "A"}', "x.cs": "", "In/y.cs": "", "In/Sub/b.asmdef": '{"name": "B"}', "In/Sub/z.cs": "",
                "In/Sub/Deep/w.cs": "", "Tools~/t.cs": "", ".git/g.cs": "", "In/n.txt": ""})
    got = names(root, dc.assembly_sources(root, "A")), names(root, dc.assembly_sources(root, "B"))
    return got == (["In/y.cs", "x.cs"], ["In/Sub/Deep/w.cs", "In/Sub/z.cs"]), got


def moved_part_follows_new_tree(root):
    """csproj còn ghi file đã xoá ở cây mới, chưa ghi file mới; file ngoài thư mục được thay giữ nguyên."""
    project, new = root / "p", root / "w"
    tree(new, {"a.asmdef": '{"name": "A"}', "Kept.cs": "", "Added.cs": ""})
    got = dc.compile_sources(project, ["Lib/Kept.cs", "Lib/Gone.cs", "Library/Other.cs"], "A", [(project / "Lib", new)])
    want = [project / "Library/Other.cs", new / "Added.cs", new / "Kept.cs"]
    return got == want, got


def no_source_keeps_csproj_list(root):
    got = dc.compile_sources(root, ["Lib/A.cs", "B.cs"], "A", [])
    return got == [root / "Lib/A.cs", root / "B.cs"], got


def referenced_assembly_first(root):
    got = dc.dependency_order({"Tests": ["Editor", "Runtime"], "Editor": ["Runtime", "Ngoài"], "Runtime": []})
    return got == ["Runtime", "Editor", "Tests"], got


def bad_arguments_stop_before_compiling(root):
    (root / "Lib").mkdir()
    bad = [[], ["--source", "Lib"], ["--source", f"Khong={root}"], ["--source", f"Lib={root / 'khong'}"]]
    codes = [subprocess.run([sys.executable, "-X", "utf8", "-I", str(TOOL), "--project", str(root), "--csproj", "x.csproj", *b],
                            capture_output=True).returncode for b in bad]
    return codes == [2, 2, 2, 2], codes


def main():
    red = 0
    cases = [owner_is_nearest_asmdef, moved_part_follows_new_tree, no_source_keeps_csproj_list, referenced_assembly_first,
             bad_arguments_stop_before_compiling]
    for case in cases:
        with tempfile.TemporaryDirectory() as t:
            ok, got = case(pathlib.Path(t).resolve())
        red += not ok
        print(f"[{'xanh' if ok else 'ĐỎ'}] {case.__name__}" + ("" if ok else f": {got}"))
    print(f"{len(cases) - red}/{len(cases)} ca xanh")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
