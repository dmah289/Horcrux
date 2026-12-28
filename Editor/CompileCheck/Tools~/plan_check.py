#!/usr/bin/env python3
"""Kiểm một Plan trước khi giao: mỗi khối ```csharp khớp nguyên văn một file mẫu, file mẫu build được trong assembly sẽ
dùng nó; kèm báo tỷ lệ văn xuôi để tham khảo. In gọn, mã thoát 1 khi một khối lệch hoặc build hỏng.

Dùng:
  python -X utf8 -I plan_check.py --plan <Plan.md> [--project <gốc project>] [--csproj <A.csproj>]
         [--sample <file mẫu.cs> ...] [--replace <file trong csproj>=<file mẫu.cs> ...] [--match <file> ...]
  python -X utf8 -I plan_check.py --plan <Plan.md> --type <thư mục ra> [--csproj <A.csproj>]
  python -X utf8 -I plan_check.py --selftest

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
  --type     gõ thử Plan từ file trống theo từng dòng lệnh (**Tạo**, **Thêm**, **Viết lại**, **Sửa**, **Xoá**), ghi code
             của mỗi mốc ra một thư mục con; có --csproj thì build từng mốc. Chỗ người gõ sẽ kẹt thì báo dòng, mã 1.
  --selftest ca gõ được và ca phải kẹt của --type, không đọc file nào.

Build chạy trên bản chép csproj đặt cạnh bản gốc (đường dẫn tương đối vẫn đúng), output vào Temp/PlanCheck/, không build
lại project tham chiếu — dll của chúng phải có sẵn: chạy verify.sh một lần trước. Builder lấy từ `find_builder.py`.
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
    print(f"văn xuôi: {percent:.1f}% (tham khảo ≤ {MAX_PROSE_PERCENT:.0f}%)")
    return percent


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


# ---------- gõ thử Plan (--type) ----------

STAGE = re.compile(r"^#{2,3} (?:Chặng|GĐ|Giai đoạn)\s?(\d+)\b")
SUB_STEP = re.compile(r"^#{3,4} (\d+)\.(\d+)\b")
STEP = re.compile(r"^\*\*(Tạo|Thêm|Viết lại|Sửa|Xoá)\*\*")
STEP_FULL = re.compile(r"^\*\*(Tạo|Thêm|Viết lại|Sửa|Xoá)\*\* `([\w./-]+\.cs)`(?: › (.*?))?(?: — .*)?$")
MEMBER = re.compile(r"^(hàm|struct|class) (\w+)$")
ACCESS = re.compile(r"\s*(?:public|private|internal|protected)\b")
# Khối code cách dòng lệnh tối đa chừng này dòng; xa hơn thì coi như lệnh thiếu khối.
MAX_GAP = 4


class TypingError(ValueError):
    """Chỗ người gõ sẽ kẹt: neo không có hoặc trùng, khối thiếu, dòng lệnh sai mẫu."""


def indent_of(line):
    return len(line) - len(line.lstrip(" "))


def reindent(block, width):
    base = min((indent_of(line) for line in block if line.strip()), default=0)
    return [" " * width + line[base:] if line.strip() else "" for line in block]


def member_span(lines, kind, name):
    """(đầu, cuối) của member, kể cả comment và attribute ngay trên nó."""
    if kind == "hàm":
        pattern = re.compile(r"[\w<>\[\],. ()]*\b%s(?:<\w+>)?\(" % re.escape(name))
    else:
        pattern = re.compile(r"[\w ]*\b%s %s\b" % (kind, re.escape(name)))
    hits = [i for i, line in enumerate(lines)
            if ACCESS.match(line) and pattern.match(line.strip())
            and "=" not in line.split("(")[0] and ("=>" in line or not line.rstrip().endswith(";"))]
    if len(hits) != 1:
        raise TypingError(f"`{kind} {name}` khớp {len(hits)} chỗ")
    first = last = hits[0]
    depth, opened = 0, False
    while True:
        depth += lines[last].count("{") - lines[last].count("}")
        opened = opened or "{" in lines[last]
        if (opened and depth == 0) or (not opened and lines[last].rstrip().endswith(";")):
            break
        last += 1
        if last == len(lines):
            raise TypingError(f"`{kind} {name}` không thấy chỗ kết")
    while first > 0 and re.match(r"\s*(//|\[)", lines[first - 1]):
        first -= 1
    return first, last


def type_add(lines, where, block):
    side, _, anchor = where.partition(" ")
    anchor = anchor.strip().strip("`")
    if side not in ("sau", "trước") or not anchor:
        raise TypingError(f"Thêm cần `sau` hoặc `trước` kèm neo: {where!r}")
    member = MEMBER.match(anchor)
    if member:
        first, last = member_span(lines, *member.groups())
        body = reindent(block, indent_of(lines[first]))
        if side == "sau":
            lines[last + 1:last + 1] = [""] + body
        else:
            lines[first:first] = body + [""]
        return
    hits = [i for i, line in enumerate(lines) if line.strip().startswith(anchor)]
    if len(hits) != 1:
        raise TypingError(f"neo `{anchor}` khớp {len(hits)} dòng")
    at = hits[0] + (side == "sau")
    lines[at:at] = reindent(block, indent_of(lines[hits[0]]))


def type_remove(lines, first, last):
    del lines[first:last + 1]
    before = lines[first - 1].strip() if first > 0 else "{"
    after = lines[first].strip() if first < len(lines) else "}"
    if not after and before in ("", "{"):
        del lines[first]
    elif after == "}" and not before:
        del lines[first - 1]


def type_diff(lines, block):
    """Mỗi đoạn (ngăn bằng dòng @@) khớp đúng một chỗ, không tính thụt lề."""
    for hunk in re.split(r"(?m)^@@.*\n?", "\n".join(block)):
        rows = hunk.strip("\n").split("\n")
        if not hunk.strip():
            continue
        strange = next((row for row in rows if row and row[0] not in " +-"), None)
        if strange is not None:
            raise TypingError(f"dòng diff không mở bằng dấu cách, + hay -: {strange!r}")
        old = [row[1:] for row in rows if row[:1] != "+"]
        new = [row[1:] for row in rows if row[:1] != "-"]
        bare = [line.strip() for line in old]
        hits = [i for i in range(len(lines)) if [line.strip() for line in lines[i:i + len(bare)]] == bare]
        lead = next((i for i, line in enumerate(bare) if line), None)
        if lead is None or len(hits) != 1:
            raise TypingError(f"đoạn diff khớp {len(hits)} chỗ: {bare[:2]}")
        shift = indent_of(lines[hits[0] + lead]) - indent_of(old[lead])
        lines[hits[0]:hits[0] + len(bare)] = [
            " " * max(indent_of(line) + shift, 0) + line.strip() if line.strip() else "" for line in new]


def type_step(files, action, name, where, block):
    if action == "Tạo":
        if name in files:
            raise TypingError(f"{name} đã có")
        files[name] = list(block)
        return
    if name not in files:
        raise TypingError(f"chưa có {name}")
    lines = files[name]
    if action == "Thêm":
        type_add(lines, where, block)
    elif action == "Sửa":
        type_diff(lines, block)
    else:
        member = MEMBER.match(where.strip().strip("`"))
        if not member:
            raise TypingError(f"{action} cần tên member dạng `hàm X`, `struct X`, `class X`: {where!r}")
        first, last = member_span(lines, *member.groups())
        if action == "Xoá":
            type_remove(lines, first, last)
        else:
            lines[first:last + 1] = reindent(block, indent_of(lines[first]))


def type_plan(plan_text):
    """Gõ Plan như người đọc, từ trên xuống. Trả [(tên mốc, {file: nội dung}, số dòng gõ)]; chỗ kẹt thì ném TypingError."""
    lines = normalized(plan_text).split("\n")
    files, marks, mark, typed, i = {}, [], None, 0, 0

    def close():
        code = {name: "\n".join(body).rstrip("\n") + "\n" for name, body in files.items()}
        # Heading chặng đứng ngay trước tiểu bước đầu của nó không gõ gì, không phải mốc.
        if mark and code and (not marks or marks[-1][1] != code):
            marks.append((mark, code, typed))

    while i < len(lines):
        line = lines[i]
        stage, sub = STAGE.match(line), SUB_STEP.match(line)
        if stage or sub:
            close()
            mark = f"{int(stage[1]):02d}" if stage else f"{int(sub[1]):02d}_{sub[2]}"
            typed = 0
        elif STEP.match(line):
            at = i + 1
            step = STEP_FULL.match(line)
            if not step:
                raise TypingError(f"dòng {at}: dòng lệnh sai mẫu: {line}")
            action, name, where = step[1], step[2], step[3] or ""
            block = []
            if action != "Xoá":
                fence = next((j for j in range(i + 1, min(i + 2 + MAX_GAP, len(lines))) if lines[j].startswith("```")), None)
                want = ("```diff",) if action == "Sửa" else ("```csharp", "```cs")
                if fence is None or lines[fence].strip() not in want:
                    raise TypingError(f"dòng {at}: {action} `{name}` thiếu khối {want[0]}")
                end = next((j for j in range(fence + 1, len(lines)) if lines[j].startswith("```")), None)
                if end is None:
                    raise TypingError(f"dòng {fence + 1}: khối code không đóng")
                block, i = lines[fence + 1:end], end
            try:
                type_step(files, action, name, where, block)
            except TypingError as error:
                raise TypingError(f"dòng {at}: {action} `{name}`: {error}") from None
            typed += sum(1 for row in block if row.strip() and not (action == "Sửa" and row[0] in "- @"))
        elif CODE_FENCE.match(line) or line.startswith("```diff"):
            raise TypingError(f"dòng {i + 1}: khối code không có dòng lệnh, người đọc không biết gõ vào đâu")
        i += 1
    close()
    if not marks:
        raise TypingError("không có mốc nào: cần heading `GĐ<n>` hoặc `Chặng <n>` và dòng lệnh **Tạo**, **Thêm**…")
    return marks


def check_typing(plan, out, project, csproj):
    try:
        marks = type_plan(plan.read_text(encoding="utf-8-sig"))
    except TypingError as error:
        print(f"gõ thử: KẸT — {error}")
        return False
    if out.exists() and any(out.iterdir()):
        print(f"gõ thử: {out} không trống, không ghi gì")
        return False
    ok = True
    for name, files, typed in marks:
        paths = []
        for file_name, text in files.items():
            path = out / name / file_name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            paths.append(path)
        print(f"mốc {name}: gõ {typed} dòng, {len(files)} file")
        ok = (not csproj or build(project, csproj, paths, [])) and ok
    print(f"gõ thử: {len(marks)} mốc, {sum(typed for _, _, typed in marks)} dòng → {out}")
    return ok


def selftest():
    create = "## GĐ1 — a\n**Tạo** `A.cs`\n\n```csharp\npublic class A\n{\n    int count;\n\n    // vì sao\n" \
             "    public int Get() => count;\n\n    public void Run()\n    {\n        count++;\n    }\n}\n```\n"

    def final(steps):
        return type_plan(create + "## GĐ2 — b\n" + steps)[-1][1]["A.cs"]

    def block(text, kind="csharp"):
        return f"\n```{kind}\n{text}\n```\n"

    good = [
        ("thêm sau dòng", "**Thêm** `A.cs` › sau `int count;`" + block("int total;"), "    int count;\n    int total;\n"),
        ("thêm trước hàm, trên cả comment", "**Thêm** `A.cs` › trước `hàm Get`" + block("int B() => 1;"),
         "    int B() => 1;\n\n    // vì sao\n"),
        ("thêm sau hàm", "**Thêm** `A.cs` › sau `hàm Run`" + block("int B() => 1;"), "        count++;\n    }\n\n    int B() => 1;\n}"),
        ("viết lại hàm kèm comment", "**Viết lại** `A.cs` › `hàm Get` — lý do" + block("public int Get() => 2;"),
         "    int count;\n\n    public int Get() => 2;\n\n    public void Run()"),
        ("xoá hàm cuối", "**Xoá** `A.cs` › `hàm Run`\n", "    public int Get() => count;\n}\n"),
        ("sửa theo diff", "**Sửa** `A.cs`" + block(" {\n-    count++;\n+    count += 2;", "diff"),
         "    {\n        count += 2;\n    }"),
    ]
    stuck = [
        ("neo không có", "**Thêm** `A.cs` › sau `int none;`" + block("int b;"), "khớp 0 dòng"),
        ("neo trùng", "**Thêm** `A.cs` › sau `public`" + block("int b;"), "khớp 3 dòng"),
        ("file chưa tạo", "**Thêm** `B.cs` › sau `x`" + block("int b;"), "chưa có B.cs"),
        ("tạo lần hai", "**Tạo** `A.cs`" + block("class A {}"), "đã có"),
        ("thiếu khối", "**Viết lại** `A.cs` › `hàm Get`\n\nvăn\n\nvăn\n\nvăn\n", "thiếu khối"),
        ("khối mồ côi", "văn" + block("int b;"), "không có dòng lệnh"),
        ("dòng lệnh sai mẫu", "**Sửa** A.cs" + block("-a", "diff"), "sai mẫu"),
        ("diff không khớp", "**Sửa** `A.cs`" + block("-count--;\n+count++;", "diff"), "khớp 0 chỗ"),
    ]
    bad = 0
    for name, steps, expected in good:
        try:
            text = final(steps)
            passed = expected in text
        except TypingError as error:
            text, passed = str(error), False
        if not passed:
            bad += 1
            print(f"SAI {name}: {text!r}")
    for name, steps, expected in stuck:
        try:
            final(steps)
            message = "gõ được"
        except TypingError as error:
            message = str(error)
        if expected not in message:
            bad += 1
            print(f"SAI {name}: {message}")
    marks = [mark for mark, _, _ in type_plan(create + "### 1.2 b\n**Xoá** `A.cs` › `hàm Run`\n## GĐ2 — c\n")]
    if marks != ["01", "01_2"]:
        bad += 1
        print(f"SAI tên mốc: {marks}")
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        sample = tmp_dir / "A.cs"
        sample.write_text("class A {}\n", encoding="utf-8")
        heavy_prose = tmp_dir / "Plan.md"
        heavy_prose.write_text("# Plan\n" + ("Đoạn văn giải thích dài dòng. " * 20) + "\n```csharp\nclass A {}\n```\n",
                               encoding="utf-8")
        ran_ok = subprocess.run([sys.executable, "-X", "utf8", "-I", str(pathlib.Path(__file__).resolve()),
                                 "--plan", str(heavy_prose), "--sample", str(sample)],
                                capture_output=True, text=True, encoding="utf-8")
        if ran_ok.returncode != 0 or "(tham khảo ≤ 20%)" not in ran_ok.stdout or "plan_check: OK" not in ran_ok.stdout:
            bad += 1
            print(f"SAI văn xuôi chỉ báo tham khảo, không làm FAIL: {ran_ok.returncode} {ran_ok.stdout!r}")
        mismatch = tmp_dir / "BadPlan.md"
        mismatch.write_text("# Plan\n```csharp\nclass B {}\n```\n", encoding="utf-8")
        ran_bad = subprocess.run([sys.executable, "-X", "utf8", "-I", str(pathlib.Path(__file__).resolve()),
                                  "--plan", str(mismatch), "--sample", str(sample)],
                                 capture_output=True, text=True, encoding="utf-8")
        if ran_bad.returncode != 1 or "plan_check: FAIL khối" not in ran_bad.stdout:
            bad += 1
            print(f"SAI khối lệch vẫn phải FAIL mã 1: {ran_bad.returncode} {ran_bad.stdout!r}")
    total = len(good) + len(stuck) + 3
    print(f"plan_check selftest: {total - bad}/{total} ca đúng")
    return 1 if bad else 0


def main():
    parser = argparse.ArgumentParser(add_help=True)
    parser.add_argument("--plan")
    parser.add_argument("--project", default=".")
    parser.add_argument("--csproj")
    parser.add_argument("--sample", action="append", default=[])
    parser.add_argument("--replace", action="append", default=[])
    parser.add_argument("--match", action="append", default=[])
    parser.add_argument("--template")
    parser.add_argument("--type")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    if not args.plan:
        parser.error("cần --plan")

    project = windows_path(args.project)
    plan = windows_path(args.plan)
    if args.type:
        if args.sample or args.replace or args.match or args.template:
            print("--type tự dựng code từ Plan, không nhận file mẫu hay khuôn")
            return 2
        if not plan.is_file():
            print(f"không có file: {plan}")
            return 2
        ok = check_typing(plan, windows_path(args.type), project, args.csproj)
        print("plan_check: OK" if ok else "plan_check: FAIL gõ thử")
        return 0 if ok else 1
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

    check_prose(plan)
    failed = []
    if candidates and not check_blocks(plan, candidates):
        failed.append("khối")
    if args.csproj and not build(project, args.csproj, samples, replacements):
        failed.append("build")
    print(f"plan_check: FAIL {' '.join(failed)}" if failed else "plan_check: OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
