#!/usr/bin/env python3
"""Kiểm một Plan trước khi giao: mỗi khối ```csharp khớp nguyên văn một file mẫu, file mẫu build được trong assembly sẽ
dùng nó, văn xuôi không vượt trần. In gọn, mã thoát 1 khi một khối lệch, build hỏng hoặc văn xuôi vượt trần.

Dùng:
  python -X utf8 -I plan_check.py --plan <Plan.md> [--project <gốc project>] [--csproj <A.csproj>]
         [--sample <file mẫu.cs> ...] [--replace <file trong csproj>=<file mẫu.cs> ...] [--match <file> ...]

  --plan     Plan cần kiểm; mọi khối ```csharp / ```cs phải nằm nguyên văn trong một file mẫu hoặc file --match.
             Chỉ có --plan thì chỉ đo văn xuôi.
  --sample   file mẫu viết ở scratchpad: được so khối và được thêm vào csproj khi build.
  --replace  thay một file đang có trong csproj (đường dẫn như trong csproj, `/` hay `\\` đều được) bằng file mẫu — bản tạm
             của dự án đổi sang bản Plan. File mẫu bên phải cũng được so khối.
  --match    file chỉ để so khối, không build — file thật chứa "đoạn cũ" của chỗ Plan viết cũ → mới.
  --csproj   csproj do Unity sinh ở gốc project, của assembly sẽ gọi code Plan; bỏ trống thì chỉ so khối.
  --project  gốc project; mặc định thư mục hiện tại.
  --template khuôn Plan: mỗi dòng chỉ có `@@<tên file không đuôi>@@` thay bằng trọn file mẫu cùng tên (--sample, --replace,
             --match), rồi ghi đè --plan và kiểm như thường. Văn của Plan sửa ở khuôn; Plan là kết quả.

Build chạy trên bản chép csproj đặt cạnh bản gốc (đường dẫn tương đối vẫn đúng), output vào Temp/PlanCheck/, không build
lại project tham chiếu — dll của chúng phải có sẵn: chạy verify.sh một lần trước. Builder lấy từ `verify.sh --print-builder`.
"""
import argparse
import importlib.util
import pathlib
import re
import subprocess
import sys

sys.dont_write_bytecode = True

HERE = pathlib.Path(__file__).resolve().parent
CODE_FENCE = re.compile(r"^```(?:csharp|cs)\s*$")
MAX_ERRORS = 40
# Trần văn xuôi của Plan (luật viết Plan): phần còn lại khi bỏ khối fence, dòng bảng, heading, chia tổng ký tự.
MAX_PROSE_PERCENT = 20.0
# Cả dòng, không giữa câu: `@@x@@` trong văn hay trong code của Plan không bị thay nhầm.
PLACEHOLDER = re.compile(r"^@@([\w.-]+)@@$", re.M)


def windows_path(raw):
    """Đường dẫn Git Bash /d/x → D:\\x; MSYS không đổi đối số nằm sau dấu '=' của --replace."""
    m = re.match(r"^/([a-zA-Z])/(.*)$", raw)
    if m:
        raw = f"{m.group(1).upper()}:/{m.group(2)}"
    return pathlib.Path(raw).resolve()


def normalized(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def plan_blocks(plan_text):
    """(dòng mở fence, nội dung) của mọi khối C# trong Plan."""
    blocks, current, start = [], None, 0
    for number, line in enumerate(normalized(plan_text).split("\n"), 1):
        if current is None:
            if CODE_FENCE.match(line):
                current, start = [], number
        elif line.startswith("```"):
            blocks.append((start, "\n".join(current)))
            current = None
        else:
            current.append(line)
    return blocks


def prose_percent(plan_text):
    """Phần trăm ký tự văn xuôi: không tính khối fence (code, sơ đồ), dòng bảng, heading."""
    total = prose = 0
    in_fence = False
    for line in normalized(plan_text).split("\n"):
        total += len(line)
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or line.startswith("|") or line.startswith("#"):
            continue
        prose += len(line)
    return 100.0 * prose / total if total else 0.0


def check_prose(plan_path):
    percent = prose_percent(plan_path.read_text(encoding="utf-8-sig"))
    within = percent <= MAX_PROSE_PERCENT
    verdict = "ok" if within else "VƯỢT TRẦN — dời lý do vào comment, bảng, hoặc cắt"
    print(f"văn xuôi: {percent:.1f}% (trần {MAX_PROSE_PERCENT:.0f}%) {verdict}")
    return within


def fill_template(template_path, plan_path, files):
    """Ghi Plan từ khuôn: dòng `@@Tên@@` → nội dung file mẫu `Tên.*` (bỏ dòng trống cuối). Một chỗ hỏng thì không ghi gì."""
    by_stem = {}
    for path in files:
        by_stem.setdefault(path.stem, []).append(path)
    problems, used = [], []

    def content(match):
        name = match.group(1)
        hits = by_stem.get(name, [])
        if len(hits) != 1:
            problems.append(f"khuôn: @@{name}@@ " + ("không có file mẫu cùng tên" if not hits else
                            "trùng nhiều file: " + ", ".join(str(path) for path in hits)))
            return match.group(0)
        used.append(name)
        return normalized(hits[0].read_text(encoding="utf-8-sig")).rstrip("\n")

    text = PLACEHOLDER.sub(content, normalized(template_path.read_text(encoding="utf-8-sig")))
    if not used and not problems:
        problems.append(f"khuôn: {template_path.name} không có dòng @@Tên@@ nào")
    if problems:
        print("\n".join(problems))
        return False
    plan_path.write_text(text, encoding="utf-8", newline="\n")
    print(f"khuôn: ghi {plan_path.name} từ {template_path.name}, {len(used)} chỗ")
    return True


def closest_mismatch(block, candidates):
    """Chỗ lệch đầu tiên so với file khớp được nhiều dòng liên tiếp nhất, tính từ dòng đầu của khối."""
    block_lines = block.split("\n")
    best = None
    for name, text in candidates.items():
        lines = text.split("\n")
        for start, line in enumerate(lines):
            if line != block_lines[0]:
                continue
            matched = 0
            while (matched < len(block_lines) and start + matched < len(lines)
                   and lines[start + matched] == block_lines[matched]):
                matched += 1
            if best is None or matched > best[0]:
                sample_line = lines[start + matched] if start + matched < len(lines) else "<hết file>"
                best = (matched, name, start + matched + 1, block_lines[matched], sample_line)
    return best


def check_blocks(plan_path, candidates):
    blocks = plan_blocks(plan_path.read_text(encoding="utf-8-sig"))
    if not blocks:
        print(f"so khối: {plan_path.name} không có khối ```csharp nào")
        return False
    ok = True
    for fence_line, block in blocks:
        owner = next((name for name, text in candidates.items() if block in text), None)
        if owner:
            print(f"khối dòng {fence_line}: khớp {owner}")
            continue
        ok = False
        miss = closest_mismatch(block, candidates)
        if miss is None:
            print(f"khối dòng {fence_line}: LỆCH — dòng đầu không có trong file mẫu nào: {block.split(chr(10))[0]!r}")
        else:
            matched, name, sample_line_no, plan_line, sample_line = miss
            print(f"khối dòng {fence_line}: LỆCH — {name} khớp {matched} dòng đầu, lệch ở dòng {sample_line_no} của file mẫu")
            print(f"  Plan: {plan_line!r}")
            print(f"  mẫu : {sample_line!r}")
    return ok


def builder():
    spec = importlib.util.spec_from_file_location("find_builder", HERE / "find_builder.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    found, err = mod.find_builder()
    if err or not found:
        print(err or "build: find_builder.py không trả builder")
        return None
    return found


def patched_csproj(csproj_text, project, samples, replacements):
    """Bản chép csproj: file mẫu vào, file bị thay ra, output về Temp/PlanCheck/. Trả (text, lỗi)."""
    text = csproj_text
    for old, new in replacements:
        key = old.replace("/", "\\")
        include = f'<Compile Include="{key}" />'
        if include not in text:
            return None, f"--replace: csproj không có {include}"
        text = text.replace(include, f'<Compile Include="{new}" />')
    added = "".join(f'<Compile Include="{sample}" />\n    ' for sample in samples)
    first_compile = text.find("<Compile Include=")
    if first_compile < 0:
        return None, "csproj không có <Compile Include> nào"
    text = text[:first_compile] + added + text[first_compile:]
    out_dir = project / "Temp" / "PlanCheck"
    # Lambda, không chuỗi thay thế: đường dẫn Windows có '\U', '\b' mà re.sub đọc thành escape.
    text, count = re.subn(r"<OutputPath>[^<]*</OutputPath>",
                          lambda _: f"<OutputPath>{out_dir}\\bin\\</OutputPath>"
                                    f"\n    <IntermediateOutputPath>{out_dir}\\obj\\</IntermediateOutputPath>", text)
    if count != 1:
        return None, f"csproj có {count} thẻ <OutputPath>, cần đúng 1"
    return text, None


def build(project, csproj, samples, replacements):
    source = project / csproj
    if not source.is_file():
        print(f"build {csproj}: không có file (Unity chưa sinh csproj?)")
        return False
    text, error = patched_csproj(source.read_text(encoding="utf-8-sig"), project, samples, replacements)
    if error:
        print(f"build {csproj}: {error}")
        return False
    tool = builder()
    if tool is None:
        return False
    copy = source.with_name(f"PlanCheck.{source.name}")
    copy.write_text(text, encoding="utf-8")
    try:
        common = ["-p:Configuration=Debug", "-p:BuildProjectReferences=false"]
        if tool == "dotnet":
            command = ["dotnet", "build", str(copy), "-nologo", "-v", "q", "-clp:ErrorsOnly", *common]
        else:
            command = [tool, str(copy), "-t:Build", "-v:q", "-nologo", "-clp:ErrorsOnly", *common]
        result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    finally:
        copy.unlink(missing_ok=True)
    output = (result.stdout + result.stderr).replace("\r", "")
    errors = sorted({re.sub(r"\s*\[[^\]]*csproj\]\s*$", "", line).strip()
                     for line in output.split("\n") if re.search(r"error (CS|MSB)\d+", line)})
    if errors:
        print(f"build {csproj} + file mẫu: LỖI")
        print("\n".join(errors[:MAX_ERRORS]))
        if any("CS0006" in line for line in errors):
            print("  CS0006: dll của project tham chiếu chưa có — chạy verify.sh build csproj này một lần rồi chạy lại")
        return False
    if result.returncode != 0:
        print(f"build {csproj} + file mẫu: LỖI (mã thoát {result.returncode}, không có dòng error CS/MSB)")
        print("\n".join(output.strip().split("\n")[:20]))
        return False
    print(f"build {csproj} + file mẫu: ok")
    return True


def main():
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--project", default=".")
    parser.add_argument("--csproj")
    parser.add_argument("--sample", action="append", default=[])
    parser.add_argument("--replace", action="append", default=[])
    parser.add_argument("--match", action="append", default=[])
    parser.add_argument("--template")
    args = parser.parse_args()

    project = windows_path(args.project)
    plan = windows_path(args.plan)
    template = windows_path(args.template) if args.template else None
    if template == plan:
        print("--template phải khác --plan: Plan bị ghi đè từ khuôn")
        return 2
    samples = [windows_path(path) for path in args.sample]
    replacements = []
    for pair in args.replace:
        old, sep, new = pair.partition("=")
        if not sep:
            print(f"--replace cần dạng <file trong csproj>=<file mẫu>: {pair}")
            return 2
        replacements.append((old.strip(), windows_path(new.strip())))
    matched_only = [windows_path(path) for path in args.match]

    # File vừa thay vừa khai --sample thì chỉ vào csproj một lần.
    samples = [path for path in samples if path not in {new for _, new in replacements}]
    files = samples + [new for _, new in replacements] + matched_only
    missing = [str(path) for path in [template or plan, *files] if not path.is_file()]
    if missing:
        print("không có file: " + ", ".join(missing))
        return 2
    if template and not fill_template(template, plan, files):
        return 2
    # Khoá kèm thư mục cha: bản mẫu và bản thật thường trùng tên file.
    candidates = {f"{path.parent.name}/{path.name}": normalized(path.read_text(encoding="utf-8-sig")) for path in files}
    if not candidates and args.csproj:
        print("--csproj cần ít nhất một --sample hoặc --replace để build")
        return 2

    failed = []
    if not check_prose(plan):
        failed.append("văn xuôi")
    if candidates and not check_blocks(plan, candidates):
        failed.append("khối")
    if args.csproj and not build(project, args.csproj, samples, replacements):
        failed.append("build")
    print(f"plan_check: FAIL {' '.join(failed)}" if failed else "plan_check: OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
