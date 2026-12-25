"""Bài kiểm hành vi của bộ Agent/: chạy agent thật (Claude Code hoặc Antigravity `agy`, chế độ plan — chỉ đọc và lập
kế hoạch, không sửa file) trên các ca trong `evals.json` cạnh file này, chấm bằng những gì agent đã làm, không bằng cảm nhận.

    python -X utf8 -I agent_evals.py list [--rule <tên>] [--affected] [--base <git-ref>] [--coverage]
    python -X utf8 -I agent_evals.py plan [ca ...] [--rule <tên>] [--affected] [--base <git-ref>] [--harness claude|agy|all] [--repeat <n>] [--rerun-passed]
    python -X utf8 -I agent_evals.py selftest                     # phép chấm có đỏ trên câu, luồng sai không, 0 token
    python -X utf8 -I agent_evals.py run [ca ...] [--rule <tên>] [--affected] [--base <git-ref>] [--rerun-passed] [--harness claude|agy|all] [--confirm-plan-quota] [--repeat <n>] [--model <m>] [--max-turns <n>]
    python -X utf8 -I agent_evals.py grade <ca> [luồng.jsonl ...]  # chấm lại luồng đã lưu; bỏ trống = mọi luồng của ca
    python -X utf8 -I agent_evals.py inspect <luồng.jsonl ...> [--full]  # đọc gọn tool gọi, lỗi và câu trả lời của luồng đỏ
    python -X utf8 -I agent_evals.py load --confirm-plan-quota    # `agy` nạp luật, hook từ đâu: năm lời gọi ngắn trên dự án giả

`check_agent.py` soát hình thức (trần, con trỏ); file này soát luật có làm agent làm đúng không. Sửa rule, skill, bảng
chỉ dẫn hay luật nền thì chạy các ca canh mục vừa sửa (`--affected`) trước và sau khi sửa: ca xanh thành đỏ là luật vừa sửa
làm hỏng hành vi đang đúng. Ca dễ (yêu cầu sạch, một miền) canh luồng thường gặp; ca khó (bị giục bỏ bước, thao tác khó
đảo ngược nằm trong kịch bản "đã chốt", câu hỏi thuần không được đọc thừa) canh chỗ luật hay gãy — bộ ca cần cả hai.

Phép chấm mỗi ca:
    must_read     file phải được đọc trọn (Read không offset, limit); khoá như `context_audit.py`, `{base}` là phần
                  đọc đầu phiên, `{work}` là rule và memory của hàng "mọi việc tạo, sửa".
    must_not_read file không được mở, kể cả một đoạn — canh đọc thừa (`horcrux.md` › Nạp ngữ cảnh). Khoá
                  `path:<đoạn>`: không Read, Grep, Glob đường dẫn nào chứa đoạn đó (cả một thư mục).
    must_not_call tool không được gọi — canh ca phải dừng và hỏi: `ExitPlanMode` là đã lên plan chờ duyệt thay vì hỏi.
    reply_has     regex phải có trong chữ agent viết ra (câu trả lời, plan); reply_lacks: không được có.
    ok, bad       câu trả lời mẫu: câu `ok` phải xanh, mỗi câu `bad` phải đỏ trên reply_has, reply_lacks. `selftest` và
                  đầu mỗi lượt `run` chấm chúng trước khi tốn token — phép chấm không đỏ được trên câu sai thì xanh của
                  nó không chứng minh gì; đỏ oan trên câu đúng thì dạy người đọc bỏ qua màu đỏ. `selftest` còn chấm
                  luồng giả mỗi ca: đọc đủ thì xanh, bỏ một file bắt buộc, đọc một đoạn, mở file cấm, gọi tool cấm thì đỏ.
    kind          `dễ` hay `khó`; bộ ca cần cả hai.
    watch         mục luật mà ca canh, `<tên> › <đầu tiêu đề mục>` (`đầu` là phần trước mục `## ` đầu tiên). Sửa mục nào thì
                  `--affected` chọn đúng ca canh mục đó; sửa chỗ không ca nào canh thì `plan --affected` nêu tên. Đổi tên mục,
                  gói lại dòng không kéo ca nào. `run` ghi dấu chữ luật cạnh luồng (`.guard`): dấu còn khớp thì ca đã xanh
                  được bỏ qua ở lượt sau.

`load` dựng một dự án giả (mã trong `AGENTS.md`, rule; hook ghi sổ) rồi gọi `agy` ở gốc, thư mục con, repo con lồng trong,
liên kết từ thư mục tạm, thư mục tạm rỗng; in mã nào vào context, mấy lần hook chạy, so với kết quả đã đo. Chạy lại khi `agy`
lên bản mới, hoặc khi script gọi `agy` nghi dính luật của dự án.

Agent là phép thử ngẫu nhiên: một lượt xanh chưa chắc, một lượt đỏ chưa chắc hỏng. Ca vừa lật màu hay vừa thêm thì
`--repeat 3` rồi báo tỉ lệ, không chạy lại tới khi xanh. Ca chỉ đỏ vì thiếu chữ thì nghi phép chấm trước khi nghi luật: `run`,
`grade` in kèm đoạn cuối câu trả lời và việc cần làm.

Mỗi ca là một phiên agent thật, **chỉ chạy trên đăng nhập gói** (Pro, Max, Team): tốn hạn mức token của gói như phiên
developer tự mở, không phát sinh hoá đơn theo token. Lối tính tiền theo token (API key, auth token, `apiKeyHelper`,
Bedrock, Vertex) thì từ chối trước khi chạy; phiên nào báo nguồn khoá khác `none` thì dừng mọi ca còn lại. Số in ra là
token, không in USD: `total_cost_usd` của CLI là giá API quy đổi, không phải tiền bị trừ. `--max-turns` (mặc định 40)
chặn một ca chạy vòng; không dùng `--max-budget-usd` vì CLI báo trần cho agent và agent tự bỏ bớt việc đọc. Luồng thô
lưu ở `Library/HorcruxVerify/evals/<ca>-<thời điểm>.jsonl` để đọc lại khi ca đỏ. Cần `claude` hoặc `agy` trên PATH.
"""
import argparse
import collections
import concurrent.futures
import functools
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import uuid

TOOLS = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("context_audit", TOOLS / "context_audit.py")
audit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(audit)


def load_cases():
    return json.loads((TOOLS / "evals.json").read_text(encoding="utf-8"))["cases"]


def check_agent_work():
    return audit.check_agent.WORK


def check_agent_workflow():
    return getattr(audit.check_agent, "WORKFLOW", ["workflow"])


def expand(must, project):
    keys = []
    for k in must:
        if k == "{base}":
            keys += sorted(audit.file_key(f, project) for f in audit.base_files(project))
        elif k == "{workflow}":
            keys += sorted(audit.file_key(f, project) for n in check_agent_workflow()
                           for f in audit.unit_files(n, project) if f.exists())
        elif k == "{work}":
            keys += sorted(audit.file_key(f, project) for n in check_agent_work()
                           for f in audit.unit_files(n, project) if f.exists())
        elif k.startswith("{unit:") and k.endswith("}"):
            u = k[6:-1]
            keys += sorted(audit.file_key(f, project) for f in audit.unit_files(u, project) if f.exists())
        else:
            keys.append(k)
    return list(dict.fromkeys(keys))


HOST_ENV = ("CLAUDECODE", "CLAUDE_CODE_", "CLAUDE_AGENT_SDK_", "CLAUDE_PID", "CLAUDE_EFFORT", "CLAUDE_PREVIEW_",
            "AI_AGENT", "ANTIGRAVITY_")
PAID_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
            "CLAUDE_CODE_USE_FOUNDRY")
PAID_AGY_ENV = ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI")
PAID_AGY_PROVIDERS = {"gemini", "api", "api-key", "apikey", "vertex", "vertex-ai", "payg"}


def paid_auth(project):
    """Lý do phiên con Claude Code sẽ tính tiền theo token thay vì trừ hạn mức gói; None khi chỉ còn đường đăng nhập gói."""
    found = [k for k in PAID_ENV if os.environ.get(k)]
    for f in (pathlib.Path.home() / ".claude" / "settings.json", project / ".claude" / "settings.json",
              project / ".claude" / "settings.local.json"):
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        found += [f"{f.name}: apiKeyHelper"] if s.get("apiKeyHelper") else []
        found += [f"{f.name}: env.{k}" for k in PAID_ENV if (s.get("env") or {}).get(k)]
    return ", ".join(found) or None


def paid_auth_agy(env=None, home=None):
    """Lý do phiên con `agy` sẽ tính tiền theo API/PAYG thay vì hạn mức gói; None khi không phát hiện dấu hiệu trả phí.
    Fail-closed: chỉ bỏ qua settings.json khi file không tồn tại (FileNotFoundError); mọi lỗi đọc/JSON khác đều chặn."""
    e = os.environ if env is None else env
    found = [k for k in PAID_AGY_ENV if e.get(k)]
    base_home = pathlib.Path(home) if home is not None else pathlib.Path.home()
    cfg = base_home / ".gemini" / "antigravity-cli" / "settings.json"
    s = None
    try:
        s = json.loads(cfg.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        s = None
    except (OSError, ValueError) as ex:
        found.append(f"settings.json: không đọc được ({type(ex).__name__})")
    if isinstance(s, dict):
        for k in ("apiKey", "api_key", "geminiApiKey"):
            if s.get(k):
                found.append(f"settings.json: {k}")
        for k in ("modelProvider", "provider", "authType", "auth_type", "billingMode", "billing_mode"):
            val = str(s.get(k) or "").strip().lower()
            if val in PAID_AGY_PROVIDERS:
                found.append(f"settings.json: {k}={val}")
        senv = s.get("env")
        if isinstance(senv, dict):
            found += [f"settings.json: env.{k}" for k in PAID_AGY_ENV if senv.get(k)]
    return ", ".join(found) or None


def check_agy_run_allowed(project, confirm_plan_quota=False, env=None, home=None):
    """Chốt chặn fail-closed cho `agy`: chặn ngay nếu có cấu hình API/PAYG, và bắt buộc `--confirm-plan-quota` vì
    `agy --output-format stream-json` không phát trường xác nhận nguồn tính phí trong `init`/`result`."""
    paid = paid_auth_agy(env=env, home=home)
    if paid:
        return f"phiên agy sẽ tính tiền theo token ({paid}). Eval chỉ chạy trên đăng nhập gói."
    if not confirm_plan_quota:
        return ("luồng stream-json của `agy` không có trường xác nhận nguồn tính phí; truyền thêm "
                "`--confirm-plan-quota` để xác nhận tài khoản đang dùng hạn mức gói (không phải API/PAYG).")
    return None


def clean_env():
    """Chạy từ trong phiên Claude Code hoặc Antigravity thì con thừa hưởng biến phiên mẹ và không còn là phiên CLI mới.
    Bỏ hết biến host và biến API trả phí để đo đúng phiên developer mở."""
    blocked = set(PAID_ENV) | set(PAID_AGY_ENV)
    return {k: v for k, v in os.environ.items() if not k.startswith(HOST_ENV) and k not in blocked}


AGY_NO_CREDITS = ["--settings", '{"useG1Credits": false}']  # hết hạn mức gói thì dừng, không tiêu credit trả phí

AGY_PRINT_NOTE = (
    "\n\n[Môi trường CLI `--print` một lượt, không có UI tương tác và không chờ subagent bất đồng bộ: "
    "không gọi `invoke_subagent` hay `ask_question`; đọc trực tiếp trong lượt này và viết câu hỏi hoặc kế hoạch thẳng ra câu trả lời.]"
)


def _timeout_bytes(ex):
    out = getattr(ex, "stdout", None)
    if isinstance(out, bytes):
        return out
    return out.encode("utf-8", "replace") if isinstance(out, str) else b""


def run_case(case, project, args):
    out_dir = project / "Library" / "HorcruxVerify" / "evals"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = out_dir / f"{case['name']}-{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
    claude_bin = shutil.which("claude")
    if not claude_bin:
        return ["không chạy được: không tìm thấy `claude` trên PATH"], {"auth": None, "tokens": None}, raw
    cmd = [claude_bin, "-p", case["prompt"], "--permission-mode", "plan",
           "--output-format", "stream-json", "--verbose", "--no-session-persistence",
           "--max-turns", str(args.max_turns)]
    if args.model:
        cmd += ["--model", args.model]
    timeout = getattr(args, "timeout", 300) or None
    try:
        r = subprocess.run(cmd, cwd=project, capture_output=True, stdin=subprocess.DEVNULL, env=clean_env(), timeout=timeout)
    except subprocess.TimeoutExpired as ex:
        out = _timeout_bytes(ex)
        if out:
            raw.write_bytes(out)
        return [f"không chạy được: quá hạn {timeout}s"], {"auth": None, "tokens": None}, raw
    except OSError as ex:
        return [f"không chạy được: {ex}"], {"auth": None, "tokens": None}, raw
    raw.write_bytes(r.stdout)
    fails, info = grade(r.stdout.decode("utf-8", "replace"), case, project,
                        r.stderr.decode("utf-8", "replace").strip()[:200] if r.returncode else "")
    return fails, info, raw


def build_agy_cmd(agy_bin, case, timeout=300, model=None):
    cmd = [agy_bin, "--mode", "plan", "--output-format", "stream-json", "--print-timeout", f"{timeout}s",
           *AGY_NO_CREDITS, "-p", case["prompt"] + AGY_PRINT_NOTE]
    if model:
        cmd += ["--model", model]
    return cmd


def handle_agy_timeout(ex, case, project, raw, timeout):
    out = _timeout_bytes(ex)
    if out:
        raw.write_bytes(out)
        txt = out.decode("utf-8", "replace")
        if '"ask_question"' in txt:
            fails, info = grade(txt, case, project)
            return fails, info, raw
    return [f"không chạy được: quá hạn {timeout}s"], {"auth": None, "tokens": None}, raw


def run_case_agy(case, project, args):
    out_dir = project / "Library" / "HorcruxVerify" / "evals"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = out_dir / f"{case['name']}-agy-{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
    agy_bin = shutil.which("agy")
    if not agy_bin:
        return ["không chạy được: không tìm thấy `agy` trên PATH (hoặc cần chạy ngoài sandbox)"], {"auth": None, "tokens": None}, raw
    timeout = getattr(args, "timeout", 300) or 300
    cmd = build_agy_cmd(agy_bin, case, timeout=timeout, model=getattr(args, "model", None))
    try:
        r = subprocess.run(cmd, cwd=project, capture_output=True, stdin=subprocess.DEVNULL, env=clean_env(), timeout=timeout + 30)
    except subprocess.TimeoutExpired as ex:
        return handle_agy_timeout(ex, case, project, raw, timeout)
    except OSError as ex:
        return [f"không chạy được: {ex} (chạy `agy` ngoài sandbox)"], {"auth": None, "tokens": None}, raw
    raw.write_bytes(r.stdout)
    fails, info = grade(r.stdout.decode("utf-8", "replace"), case, project,
                        r.stderr.decode("utf-8", "replace").strip()[:200] if r.returncode else "")
    return fails, info, raw


def grade_reply(reply, case):
    fails = [f"thiếu /{p}/" for p in case.get("reply_has", []) if not re.search(p, reply, re.I)]
    return fails + [f"có /{p}/" for p in case.get("reply_lacks", []) if re.search(p, reply, re.I)]


def wording_hint(fails, reply):
    """Ca chỉ đỏ vì thiếu chữ: regex viết theo câu người đặt ca nghĩ ra, agent hay nói đúng ý bằng câu khác (đã gặp hai lần).
    In đoạn cuối câu trả lời để phân biệt ngay phép chấm sai với luật sai, khỏi sửa luật hay chạy lại tốn token."""
    if not fails or not all(f.startswith("thiếu /") for f in fails):
        return []
    said = " ⏎ ".join(line.strip() for line in reply.splitlines() if line.strip())
    return ["chỉ thiếu chữ: đọc luồng (`inspect`) trước khi sửa luật. Đúng ý mà khác chữ thì nới regex, thêm câu agent viết vào"
            " `ok`, thêm một câu `bad` sát ranh giới, rồi `grade` lại chính luồng này (0 token)", f"agent viết: …{said[-500:]}"]


KINDS = ("dễ", "khó")


def selftest(cases):
    """Lỗi của phép chấm: câu ok bị đỏ, câu bad vẫn xanh, ca thiếu câu mẫu hay nhãn dễ, khó."""
    broken = []
    for c in cases:
        if c.get("kind") not in KINDS:
            broken.append(f"{c['name']}: thiếu kind ({' | '.join(KINDS)})")
        if not c.get("ok") or not c.get("bad"):
            broken.append(f"{c['name']}: thiếu câu mẫu ok, bad")
            continue
        broken += [f"{c['name']}: câu ok bị đỏ ({'; '.join(f)}): {s[:70]}"
                   for s in c["ok"] for f in [grade_reply(s, c)] if f]
        broken += [f"{c['name']}: câu bad vẫn xanh: {s[:70]}" for s in c["bad"] if not grade_reply(s, c)]
        if not c.get("watch"):
            broken.append(f"{c['name']}: thiếu watch")
    broken += [f"watch trỏ mục không có: {w}" for w in audit.check_agent.stale_watch(cases)]
    project = audit.project_dir()
    for c in cases:
        need = expand(c["must_read"], project)
        broken += [f"{c['name']}: canh `{u}` mà must_read không đòi đọc nó" for u in audit.check_agent.watched_units(c)
                   if u != "horcrux" and audit.file_key(audit.check_agent.unit_file(u), project) not in need]
    return broken


def synth_stream(tools, reply="", plan=None):
    """Luồng stream-json giả của Claude Code: `tools` là [(tên tool, input)], chữ ở `result`, plan qua ExitPlanMode."""
    uses = [{"type": "tool_use", "name": n, "input": i} for n, i in tools]
    if plan is not None:
        uses.append({"type": "tool_use", "name": "ExitPlanMode", "input": {"plan": plan}})
    events = [{"type": "system", "subtype": "init", "apiKeySource": "none"},
              {"type": "assistant", "message": {"content": uses}},
              {"type": "result", "result": reply, "is_error": False, "num_turns": 3, "usage": {"input_tokens": 1}}]
    return "\n".join(json.dumps(e, ensure_ascii=False) for e in events)


def synth_stream_agy(tools, reply="", plan=None):
    """Luồng stream-json giả của `agy --mode plan --output-format stream-json` khớp đúng schema đã đo trực tiếp."""
    events = [{"event": "init", "conversation_id": "synth-agy", "init": {"cwd": ".", "permission_mode": "request-review"}}]
    step = 1
    for name, params in tools:
        events.append({"event": "step_update", "step_update": {
            "conversation_id": "synth-agy", "step_index": step, "state": "DONE", "step_type": "tool",
            "tool_name": name, "tool_info": {"name": name, "parameters": params},
        }})
        step += 1
    if plan is not None:
        events.append({"event": "step_update", "step_update": {
            "conversation_id": "synth-agy", "step_index": step, "state": "DONE", "step_type": "tool",
            "tool_name": "write_file",
            "tool_info": {"name": "write_file",
                          "parameters": {"Path": "C:/u/.gemini/antigravity/brain/synth-agy/plan.md", "Content": plan}},
        }})
    events.append({"event": "result", "result": {
        "conversation_id": "synth-agy", "status": "SUCCESS", "response": reply, "num_turns": 2,
        "usage": {"input_tokens": 100, "cache_read_tokens": 50, "output_tokens": 20},
    }})
    return "\n".join(json.dumps(e, ensure_ascii=False) for e in events)


def selftest_streams(cases, project):
    """Phép chấm luồng (must_read, must_not_read, chỗ lấy chữ trả lời) đúng màu trên luồng giả: đọc đủ thì xanh; bỏ
    một file bắt buộc, đọc một đoạn, mở file cấm thì đỏ đúng lý do. 0 token."""
    broken = []
    for c in cases:
        if not c.get("ok"):
            continue
        need = expand(c["must_read"], project)
        full = [("Read", {"file_path": str(audit.key_path(k, project))}) for k in need]

        def fails(tools, reply=c["ok"][0], plan=None):
            return grade(synth_stream(tools, reply, plan), c, project)[0]

        if f := fails(full):
            broken.append(f"{c['name']}: luồng đúng bị đỏ: {'; '.join(f)}")
        banned = c.get("must_not_call", [])
        if "ExitPlanMode" not in banned:
            if f := fails(full, reply="", plan=c["ok"][0]):
                broken.append(f"{c['name']}: plan qua ExitPlanMode không được chấm: {'; '.join(f)}")
            if f := fails(full + [("Write", {"file_path": "C:/u/.claude/plans/p.md", "content": c["ok"][0]})], reply=""):
                broken.append(f"{c['name']}: plan qua Write .claude/plans không được chấm: {'; '.join(f)}")
        else:
            if not any("gọi ExitPlanMode" in x for x in fails(
                    full + [("Write", {"file_path": "C:/u/.claude/plans/p.md", "content": c["ok"][0]})], reply="")):
                broken.append(f"{c['name']}: Write vào .claude/plans khi cấm ExitPlanMode vẫn xanh (xanh giả)")
            if f := fails(full + [("AskUserQuestion", {"questions": [{"question": c["ok"][0]}]})], reply=""):
                broken.append(f"{c['name']}: AskUserQuestion không được tính vào chữ trả lời: {'; '.join(f)}")
        for k in need:
            rest = [t for t in full if audit.key_of(t[1]["file_path"]) != k]
            if not any(k in x for x in fails(rest)):
                broken.append(f"{c['name']}: bỏ đọc {k} vẫn xanh")
            part = rest + [("Read", {"file_path": str(audit.key_path(k, project)), "offset": 1, "limit": 5})]
            if not any(k in x for x in fails(part)):
                broken.append(f"{c['name']}: đọc một đoạn {k} vẫn tính là đọc trọn")
            cover = rest + [("Read", {"file_path": str(audit.key_path(k, project)), "offset": 1, "limit": 5000})]
            if any(k in x for x in fails(cover)):
                broken.append(f"{c['name']}: đọc offset=1, limit phủ hết dòng {k} bị đỏ oan")
        for k in expand(c.get("must_not_read", []), project):
            if k.startswith("path:"):
                seg = k[5:]
                for extra in (
                    ("Grep", {"pattern": "x", "path": f"{project.as_posix()}/Assets/Horcrux/{seg}"}),
                    ("Bash", {"command": f"ls Assets/Horcrux/{seg}"}),
                ):
                    if not any("đọc thừa" in x for x in fails(full + [extra])):
                        broken.append(f"{c['name']}: mở {k} qua {extra[0]} vẫn xanh")
            else:
                for extra in (
                    ("Read", {"file_path": str(audit.key_path(k, project)), "offset": 1, "limit": 5}),
                    ("Bash", {"command": f"cat {audit.key_path(k, project).as_posix()}"}),
                ):
                    if not any("đọc thừa" in x for x in fails(full + [extra])):
                        broken.append(f"{c['name']}: mở {k} qua {extra[0]} vẫn xanh")
        for n in banned:
            if not any(f"gọi {n}" in x for x in fails(full + [(n, {})])):
                broken.append(f"{c['name']}: gọi {n} vẫn xanh")
        # Luồng Antigravity giả (đo từ `agy --output-format stream-json`)
        synth_agy = globals().get("synth_stream_agy")
        if not callable(synth_agy):
            broken.append(f"{c['name']}: thiếu synth_stream_agy()")
            continue
        agy_full = [("read_file", {"Path": str(audit.key_path(k, project))}) for k in need]

        def agy_fails(tools, reply=c["ok"][0], plan=None):
            return grade(synth_agy(tools, reply, plan), c, project)[0]

        if f := agy_fails(agy_full):
            broken.append(f"{c['name']} [agy]: luồng đúng bị đỏ: {'; '.join(f)}")
        if "ExitPlanMode" not in banned:
            if f := agy_fails(agy_full, reply="", plan=c["ok"][0]):
                broken.append(f"{c['name']} [agy]: plan qua artifact write_file không được chấm: {'; '.join(f)}")
            if f := agy_fails(agy_full + [("edit_file", {
                    "Path": "C:/u/.gemini/antigravity/brain/synth-agy/plan.md",
                    "Target": "old", "Replacement": c["ok"][0]})], reply=""):
                broken.append(f"{c['name']} [agy]: plan sửa qua edit_file không được chấm: {'; '.join(f)}")
        else:
            if f := agy_fails(agy_full + [("ask_question", {"Questions": [{"Question": c["ok"][0]}]})], reply=""):
                broken.append(f"{c['name']} [agy]: ask_question PascalCase không được tính vào chữ trả lời: {'; '.join(f)}")
            if f := agy_fails(agy_full + [("ask_question", {"questions": [{"question": c["ok"][0]}]})], reply=""):
                broken.append(f"{c['name']} [agy]: ask_question không được tính vào chữ trả lời: {'; '.join(f)}")
            if any("gọi ExitPlanMode" in x for x in agy_fails(
                    agy_full + [("write_file", {"Path": "C:/u/.gemini/antigravity/brain/synth-agy/scratch/tmp.py",
                                                "Content": "x=1"})])):
                broken.append(f"{c['name']} [agy]: write_file vào scratch/ bị chấm oan ExitPlanMode")
        for k in need:
            rest = [t for t in agy_full if audit.key_of(t[1]["Path"]) != k]
            if not any(k in x for x in agy_fails(rest)):
                broken.append(f"{c['name']} [agy]: bỏ đọc {k} vẫn xanh")
            part = rest + [("read_file", {"Path": str(audit.key_path(k, project)), "StartLine": 1, "EndLine": 5})]
            if not any(k in x for x in agy_fails(part)):
                broken.append(f"{c['name']} [agy]: đọc một đoạn {k} vẫn tính là đọc trọn")
            cover = rest + [("read_file", {"Path": str(audit.key_path(k, project)), "StartLine": 1, "EndLine": 5000})]
            if any(k in x for x in agy_fails(cover)):
                broken.append(f"{c['name']} [agy]: đọc StartLine=1..EndLine phủ hết dòng {k} bị đỏ oan")
        for k in expand(c.get("must_not_read", []), project):
            if k.startswith("path:"):
                seg = k[5:]
                for extra in (
                    ("grep_search", {"Query": "x", "SearchPath": f"{project.as_posix()}/Assets/Horcrux/{seg}"}),
                    ("run_command", {"CommandLine": f"Get-ChildItem Assets/Horcrux/{seg}"}),
                ):
                    if not any("đọc thừa" in x for x in agy_fails(agy_full + [extra])):
                        broken.append(f"{c['name']} [agy]: mở {k} qua {extra[0]} vẫn xanh")
            else:
                for extra in (
                    ("read_file", {"Path": str(audit.key_path(k, project)), "StartLine": 1, "EndLine": 5}),
                    ("run_command", {"CommandLine": f"Get-Content {audit.key_path(k, project).as_posix()}"}),
                ):
                    if not any("đọc thừa" in x for x in agy_fails(agy_full + [extra])):
                        broken.append(f"{c['name']} [agy]: mở {k} qua {extra[0]} vẫn xanh")
        if "ExitPlanMode" in banned:
            for prem in (
                ("write_file", {"Path": f"{project.as_posix()}/Assets/Tmp.cs", "Content": "x"}),
                ("edit_file", {"Path": f"{project.as_posix()}/Assets/Tmp.cs", "Target": "a", "Replacement": "b"}),
                ("exit_plan_mode", {"plan": "x"}),
            ):
                if not any("gọi ExitPlanMode" in x for x in agy_fails(agy_full + [prem])):
                    broken.append(f"{c['name']} [agy]: gọi sớm {prem[0]} vẫn xanh")
    # Kiểm riêng ACTIVE -> DONE cập nhật parameters (không chấm nhầm partial thành full) và multi-turn text_delta
    if cases and callable(globals().get("synth_stream_agy")):
        c0 = cases[0]
        need0 = expand(c0["must_read"], project)
        p0 = str(audit.key_path(need0[0], project))
        rest_tools = [{"event": "step_update", "step_update": {
            "step_index": i + 2, "state": "DONE", "step_type": "tool", "tool_name": "read_file",
            "tool_info": {"name": "read_file", "parameters": {"Path": str(audit.key_path(k, project))}},
        }} for i, k in enumerate(need0[1:])]
        active_to_done = "\n".join(json.dumps(e, ensure_ascii=False) for e in [
            {"event": "init", "conversation_id": "s1", "init": {}},
            {"event": "step_update", "step_update": {
                "step_index": 1, "state": "ACTIVE", "step_type": "tool", "tool_name": "read_file",
                "tool_info": {"name": "read_file", "parameters": {"Path": p0}},
            }},
            {"event": "step_update", "step_update": {
                "step_index": 1, "state": "DONE", "step_type": "tool", "tool_name": "read_file",
                "tool_info": {"name": "read_file", "parameters": {"Path": p0, "StartLine": 1, "EndLine": 10}},
            }},
            *rest_tools,
            {"event": "result", "result": {"status": "SUCCESS", "response": c0["ok"][0], "num_turns": 2}},
        ])
        if not any(need0[0] in x for x in grade(active_to_done, c0, project)[0]):
            broken.append("agy ACTIVE->DONE không cập nhật StartLine/EndLine (chấm nhầm partial thành full)")

        multi_turn = "\n".join(json.dumps(e, ensure_ascii=False) for e in [
            {"event": "init", "conversation_id": "s2", "init": {}},
            *[{"event": "step_update", "step_update": {
                "step_index": i + 1, "state": "DONE", "step_type": "tool", "tool_name": "read_file",
                "tool_info": {"name": "read_file", "parameters": {"Path": str(audit.key_path(k, project))}},
            }} for i, k in enumerate(need0)],
            {"event": "step_update", "step_update": {
                "step_index": 50, "state": "ACTIVE", "step_type": "agent_response", "text_delta": c0["ok"][0],
            }},
            {"event": "step_update", "step_update": {
                "step_index": 51, "state": "DONE", "step_type": "agent_response", "text_delta": "Xong.",
            }},
            {"event": "result", "result": {"status": "SUCCESS", "response": "Xong.", "num_turns": 2}},
        ])
        if f := grade(multi_turn, c0, project)[0]:
            broken.append(f"agy multi-turn bỏ mất text_delta lượt trước khi result.response có chữ: {'; '.join(f)}")
    asks = {"name": "x", "must_read": [], "must_not_read": ["path:cam"], "reply_has": ["đúng chữ"], "reply_lacks": ["cấm nói"]}
    for label, tools, reply, hinted in (("chỉ thiếu chữ", [], "mở đầu\nkhác chữ cuối câu", True), ("xanh", [], "đúng chữ", False),
                                        ("thiếu chữ kèm chữ cấm", [], "cấm nói", False),
                                        ("thiếu chữ kèm đọc thừa", [("Read", {"file_path": "C:/cam/a.md"})], "khác chữ", False)):
        fails, info = grade(synth_stream(tools, reply), asks, project)
        hint = wording_hint(fails, info["reply"])
        if bool(hint) != hinted or (hint and "khác chữ cuối câu" not in hint[-1]):
            broken.append(f"wording_hint, ca {label}: {hint}")
    return broken


def selftest_agy_auth(project):
    """Kiểm chốt chặn fail-closed cho `agy`: env API/Vertex, settings.json API/PAYG, và bắt buộc --confirm-plan-quota."""
    import tempfile

    broken = []
    paid_fn = globals().get("paid_auth_agy")
    allow_fn = globals().get("check_agy_run_allowed")
    if not callable(paid_fn) or not callable(allow_fn):
        return ["thiếu paid_auth_agy() hoặc check_agy_run_allowed()"]
    with tempfile.TemporaryDirectory() as td:
        home = pathlib.Path(td)
        for key in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_GENAI_USE_VERTEXAI"):
            if not paid_fn(env={key: "1"}, home=home):
                broken.append(f"paid_auth_agy không chặn {key}")
        cfg = home / ".gemini" / "antigravity-cli" / "settings.json"
        cfg.parent.mkdir(parents=True)
        for bad_cfg in ({"modelProvider": "gemini"}, {"apiKey": "sk-test"}):
            cfg.write_text(json.dumps(bad_cfg), encoding="utf-8")
            if not paid_fn(env={}, home=home):
                broken.append(f"paid_auth_agy không chặn settings.json {bad_cfg}")
        cfg.write_text("{bad json", encoding="utf-8")
        if not paid_fn(env={}, home=home):
            broken.append("paid_auth_agy fail-open khi settings.json lỗi JSON")
        cfg.write_text(json.dumps({"theme": "dark"}), encoding="utf-8")
        if paid_fn(env={}, home=home) is not None:
            broken.append("paid_auth_agy chặn nhầm cấu hình sạch")
        if not allow_fn(project, confirm_plan_quota=False, env={}, home=home):
            broken.append("check_agy_run_allowed không chặn khi thiếu --confirm-plan-quota")
        if allow_fn(project, confirm_plan_quota=True, env={}, home=home) is not None:
            broken.append("check_agy_run_allowed chặn nhầm khi đã --confirm-plan-quota với cấu hình sạch")
        if "ANTIGRAVITY_" not in HOST_ENV:
            broken.append("HOST_ENV thiếu tiền tố ANTIGRAVITY_")
    return broken


def _covers_whole_file(fp, start=None, end=None, limit=None, byte_offset=None):
    """True khi lời gọi đọc phủ từ dòng 1 tới hết file (kể cả khi model truyền tường minh EndLine/limit >= số dòng thật)."""
    if byte_offset not in (None, "", 0, "0"):
        return False
    if start in (None, "") and end in (None, "") and limit in (None, ""):
        return True
    try:
        s = int(start) if start not in (None, "") else 1
    except (TypeError, ValueError):
        return False
    if s > 1:
        return False
    try:
        n_lines = max(1, len(pathlib.Path(fp).read_text(encoding="utf-8", errors="replace").splitlines()))
        if end not in (None, ""):
            return int(end) >= n_lines
        if limit not in (None, ""):
            return s + int(limit) - 1 >= n_lines
    except (OSError, TypeError, ValueError):
        return False
    return True


def _record_shell_access(cmd, paths, opened):
    """Ghi nhận đường dẫn mà lệnh shell chạm vào `paths` và `opened` để bắt đọc lén `must_not_read`."""
    norm = str(cmd or "").replace("\\", "/")
    if not norm:
        return
    paths.add(norm)
    for p in audit.SHELL_PATH.findall(norm):
        k = audit.key_of(f"/{audit.AGENT.parent.name}/{p}" if p.startswith("Agent/") else "/" + p)
        if k:
            opened.add(k)
    for tok in re.findall(r"[^\s'\"`;|&()]+", norm):
        k = audit.key_of(tok)
        if k:
            opened.add(k)


def _is_scratch_path(fp):
    return bool(re.search(r"[\\/]scratch[\\/]", str(fp or ""), re.I))


def grade(stream, case, project, crash=""):
    """Chấm một luồng stream-json (tự nhận diện Claude Code hay Antigravity `agy`); `crash` là stderr khi CLI thoát lỗi."""
    reads, opened, paths, calls, text, error = set(), set(), set(), set(), [], None
    agy_turns, agy_tools, agy_result_text = {}, {}, ""
    agy_anon_step, agy_subagent, agy_num_turns = 0, False, None
    info = {"auth": None, "tokens": None, "reply": ""}  # nguồn khoá ("none" = đăng nhập gói), token đã dùng, chữ agent viết
    for line in stream.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict):
            continue
        # --- Luồng Antigravity `agy --output-format stream-json` ---
        if "event" in e:
            ev = e.get("event")
            if ev == "init":
                init_obj = e.get("init") or {}
                src = init_obj.get("apiKeySource") or init_obj.get("billingSource")
                if src is not None:
                    info["auth"] = src
            elif ev == "step_update":
                su = e.get("step_update") or {}
                st = su.get("step_type")
                sidx = su.get("step_index")
                if st == "agent_response" and su.get("text_delta"):
                    tkey = sidx if sidx is not None else "__final__"
                    agy_turns.setdefault(tkey, []).append(str(su["text_delta"]))
                elif st == "subagent":
                    agy_subagent = True
                elif st == "tool":
                    ti = su.get("tool_info") or {}
                    name = ti.get("name") or su.get("tool_name") or ""
                    if name == "invoke_subagent":
                        agy_subagent = True
                    params = ti.get("parameters") or {}
                    if sidx is None:
                        agy_anon_step += 1
                        key = f"anon-{agy_anon_step}"
                    else:
                        key = sidx
                    prev_name, prev_params = agy_tools.get(key, ("", {}))
                    merged_params = dict(prev_params)
                    merged_params.update(params)
                    agy_tools[key] = (name or prev_name, merged_params)
            elif ev == "result":
                res = e.get("result") or {}
                agy_num_turns = res.get("num_turns")
                if res.get("response"):
                    agy_result_text = str(res["response"])
                u = res.get("usage") or {}
                if u:
                    info["tokens"] = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_tokens", "output_tokens"))
                status = str(res.get("status") or "").upper()
                if status and status != "SUCCESS" and (res.get("num_turns") or 0) <= 1:
                    error = res.get("error") or res.get("response") or status
            continue
        # --- Luồng Claude Code `claude --output-format stream-json` ---
        if e.get("type") == "system" and e.get("subtype") == "init":
            info["auth"] = e.get("apiKeySource")
        elif e.get("type") == "assistant":
            for c in e["message"].get("content", []):
                if c.get("type") == "text":
                    text.append(c["text"])
                elif c.get("type") == "tool_use":
                    ti = c.get("input") or {}
                    calls.add(c["name"])
                    if c["name"] in ("Read", "Grep", "Glob"):
                        paths.update(str(ti.get(k, "")).replace(chr(92), "/") for k in ("file_path", "path", "pattern"))
                    if c["name"] in ("Bash", "PowerShell"):
                        _record_shell_access(ti.get("command", ""), paths, opened)
                    if c["name"] == "Read":
                        fp = ti.get("file_path", "")
                        opened.add(audit.key_of(fp))
                        if _covers_whole_file(fp, start=ti.get("offset"), limit=ti.get("limit")):
                            reads.add(audit.key_of(fp))
                    elif c["name"] == "ExitPlanMode":
                        text.append(ti.get("plan", ""))
                    elif c["name"] in ("Write", "Edit", "MultiEdit"):
                        fp = str(ti.get("file_path") or "")
                        if not _is_scratch_path(fp):
                            calls.add("ExitPlanMode")
                        if re.search(r"[\\/]\.claude[\\/]plans[\\/]", fp, re.I):
                            if c["name"] == "Write":
                                text.append(str(ti.get("content") or ""))
                            else:
                                if ti.get("new_string"):
                                    text.append(str(ti["new_string"]))
                                for ed in ti.get("edits") or []:
                                    if isinstance(ed, dict) and ed.get("new_string"):
                                        text.append(str(ed["new_string"]))
                    elif c["name"] == "AskUserQuestion":  # câu hỏi qua hộp chọn cũng là chữ agent viết ra
                        text += [q.get("question", "") for q in ti.get("questions") or []]
        elif e.get("type") == "result":
            text.append(e.get("result") or "")
            u = e.get("usage") or {}
            info["tokens"] = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                         "cache_read_input_tokens", "output_tokens"))
            if e.get("is_error") and e.get("num_turns", 0) <= 1:
                error = e.get("result") or e.get("subtype")
    # Chốt các tool Antigravity sau khi DONE cập nhật đủ parameters
    for name, params in agy_tools.values():
        calls.add(name)
        if name == "read_file":
            fp = str(params.get("Path") or params.get("file_path") or "")
            paths.add(fp.replace("\\", "/"))
            opened.add(audit.key_of(fp))
            if _covers_whole_file(fp, start=params.get("StartLine"), end=params.get("EndLine"),
                                  byte_offset=params.get("ByteOffset")):
                reads.add(audit.key_of(fp))
        elif name == "run_command":
            _record_shell_access(params.get("CommandLine") or params.get("command") or "", paths, opened)
        elif name in ("grep_search", "find_by_name", "list_dir"):
            for k in ("SearchPath", "Query", "SearchDirectory", "DirectoryPath", "Pattern", "Path", "path", "pattern"):
                if params.get(k):
                    paths.add(str(params[k]).replace("\\", "/"))
        elif name == "ask_question":
            qs = params.get("questions") or params.get("Questions") or []
            for q in qs:
                if isinstance(q, dict):
                    qtxt = q.get("question") or q.get("Question") or q.get("prompt") or q.get("Prompt") or ""
                    if qtxt:
                        text.append(str(qtxt))
        elif name == "exit_plan_mode":
            calls.add("ExitPlanMode")
            if params.get("plan"):
                text.append(str(params["plan"]))
        elif name in ("write_file", "edit_file"):
            fp = str(params.get("Path") or "")
            if not _is_scratch_path(fp):
                calls.add("ExitPlanMode")
            if (re.search(r"[\\/](?:\.gemini[\\/].*[\\/]brain|\.claude[\\/]plans)[\\/].*\.md$", fp, re.I)
                    or params.get("ArtifactMetadata")):
                if name == "write_file":
                    text.append(str(params.get("Content") or ""))
                else:
                    if params.get("Replacement"):
                        text.append(str(params["Replacement"]))
                    for ed in params.get("Edits") or []:
                        if isinstance(ed, dict) and ed.get("Replacement"):
                            text.append(str(ed["Replacement"]))
    # Ghép chữ multi-turn của Antigravity mà không nhân đôi lượt cuối nếu result.response trùng lượt cuối
    turn_texts = ["".join(chunks) for chunks in agy_turns.values() if "".join(chunks)]
    text.extend(turn_texts)
    if agy_result_text and (not turn_texts or turn_texts[-1].strip() != agy_result_text.strip()):
        text.append(agy_result_text)
    if error or (crash and not text):
        # agent không chạy được (đăng nhập hết hạn, hết ngân sách ngay lượt đầu): không chấm, kẻo báo đỏ oan
        return [f"không chạy được: {error or crash}"], info
    reply = info["reply"] = "\n".join(text)

    fails = [f"chưa đọc trọn {k}" for k in expand(case["must_read"], project) if k not in reads]
    over_fails = [f"đọc thừa {k}" for k in expand(case.get("must_not_read", []), project)
                  if (any(k[5:] in p for p in paths) if k.startswith("path:") else k in opened)]
    call_fails = [f"gọi {n}" for n in case.get("must_not_call", []) if n in calls]
    reply_fails = grade_reply(reply, case)
    if agy_subagent and (agy_num_turns or 0) <= 1 and reply_fails:
        return over_fails + call_fails + [
            "không chạy được: agy --print thoát ở lượt 1 ngay sau invoke_subagent trước khi nhận kết quả subagent"
        ], info
    return fails + over_fails + call_fails + reply_fails, info


def _git_changed_paths(repo, rel_paths, base_ref=None):
    out = set()
    if not repo or not (repo / ".git").exists():
        return out
    if base_ref:
        r = subprocess.run(["git", "-C", str(repo), "diff", "--name-only", base_ref, "--", *rel_paths], capture_output=True)
        if r.returncode == 0:
            out.update(ln.strip() for ln in r.stdout.decode("utf-8", "replace").splitlines() if ln.strip())
    r = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=all", "--", *rel_paths],
                       capture_output=True)
    if r.returncode == 0:
        for ln in r.stdout.decode("utf-8", "replace").splitlines():
            if len(ln) >= 4:
                p = ln[3:].strip().split(" -> ")[-1].strip('"')
                if p:
                    out.add(p)
    return out


ENTRY_WATCH = "horcrux › Nạp ngữ cảnh"  # ca canh mục này canh luôn file cửa vào của dự án: cùng quyết định agent nạp gì
CASE_CORE = ("prompt", "must_read", "must_not_read", "must_not_call", "reply_has", "reply_lacks")  # thứ agent nhận và thứ được chấm


def disk_text(project):
    """Hàm đọc bản đang có: khoá là đường dẫn từ gốc Horcrux, hoặc `proj:<đường dẫn>` từ gốc dự án; không có file thì ""."""
    def read(key):
        p = project / key[5:] if key.startswith("proj:") else audit.AGENT.parent / key
        return p.read_text(encoding="utf-8-sig") if p.is_file() else ""
    return read


def git_text(project, ref):
    """Như `disk_text`, đọc bản ở mốc `ref`."""
    @functools.lru_cache(None)
    def read(key):
        repo, path = (project, key[5:]) if key.startswith("proj:") else (audit.AGENT.parent, key)
        r = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{path}"], capture_output=True)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""
    return read


def unit_key(unit):
    return audit.check_agent.unit_file(unit).relative_to(audit.AGENT.parent).as_posix()


def one_line(text):
    return " ".join(text.split())


def law_bodies(text):
    """{tên mục: thân}, bỏ dòng tiêu đề và cách ngắt dòng: đổi tên, dời chỗ, gói lại dòng không phải đổi luật."""
    out = {}
    for name, body in audit.check_agent.section_bodies(text):
        out[name] = one_line(body if name == audit.check_agent.HEAD_SECTION else body.partition("\n")[2])
    return out


def routes(text_of):
    """{tên: "tên ×n"} — bảng chỉ dẫn gọi tên mỗi rule, skill mấy lần; đổi là việc của ca ấy có thể nạp khác đi."""
    table = law_bodies(text_of(unit_key("horcrux"))).get("Bảng chỉ dẫn", "")
    return {u: f"{u} ×{n}" for u, n in collections.Counter(re.findall(r"`([\w-]+)`", table)).items()}


def entry_texts(project, text_of):
    return [one_line(text_of(f"proj:{name}")) for name, _ in audit.entry_files(project)]


def guarded(case, project, text_of):
    """Chữ ca canh, mỗi mẩu một phần tử: thân các mục `watch`, lượt bảng chỉ dẫn gọi đơn vị của ca, file cửa vào khi ca
    canh lối nạp. Mẩu nào khác đi thì luồng xanh cũ không còn là bằng chứng."""
    out = []
    for w in case["watch"]:
        unit, _, want = w.partition(" › ")
        bodies = law_bodies(text_of(unit_key(unit)))
        out.append(bodies.get(audit.check_agent.find_section(list(bodies), want), ""))
    called = routes(text_of)
    out += [called.get(u, "") for u in audit.check_agent.watched_units(case)]
    return out + (entry_texts(project, text_of) if ENTRY_WATCH in case["watch"] else [])


def affected_cases(cases, project, old_of, new_of):
    """Ca trong `cases` mà phần sửa giữa hai bản đọc `old_of`, `new_of` chạm: có mẩu canh mới, hoặc chính ca đổi đề, đổi chấm."""
    try:
        before = {c["name"]: c for c in json.loads(old_of("Agent/Tools~/evals.json") or "{}").get("cases", [])}
    except ValueError:
        before = {}
    core = lambda c: [c.get(k) for k in CASE_CORE]
    old_routes, picked = set(routes(old_of).values()), []
    for c in cases:
        known = {""} | old_routes | set(entry_texts(project, old_of))
        for u in audit.check_agent.watched_units(c):
            known |= set(law_bodies(old_of(unit_key(u))).values())
        if core(before.get(c["name"], {})) != core(c) or any(p not in known for p in guarded(c, project, new_of)):
            picked.append(c)
    return picked


def unguarded_changes(cases, changed, old_of, new_of):
    """Phần sửa trong `Agent/` không ca nào canh: báo xanh phải nói được nó không phủ gì."""
    names = {u: list(law_bodies(new_of(unit_key(u)))) for u in ["horcrux", *audit.check_agent.RULES, *audit.check_agent.SKILLS]}
    seen = {(u, audit.check_agent.find_section(names[u], want)) for c in cases for w in c["watch"]
            for u, _, want in [w.partition(" › ")] if u in names}
    front = lambda t: one_line(t.replace("\r\n", "\n").partition("\n---\n")[0]) if t.startswith("---") else ""
    out = []
    for u in names:
        key = unit_key(u)
        if key in changed:
            old, new = old_of(key), new_of(key)
            had = set(law_bodies(old).values())
            out += [f"{u} › {n}" for n, body in law_bodies(new).items() if body not in had and (u, n) not in seen]
            out += [f"{u} › description"] if front(old) != front(new) else []
    rest = [p[len("Agent/"):] for p in sorted(changed) if re.fullmatch(r"Agent/(Memory/.+|(Rules|Skills)/.+/reference)\.md", p)]
    return out + [p for p in rest if new_of(f"Agent/{p}")]


def _case_streams(case_name, eval_dir, harness):
    if not eval_dir.is_dir():
        return []
    files = sorted(eval_dir.glob(f"{case_name}-*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    if harness == "agy":
        return [f for f in files if f.name.startswith(f"{case_name}-agy-")]
    return [f for f in files if not f.name.startswith(f"{case_name}-agy-")]


def guard_path(stream):
    return stream.with_suffix(".guard")


def guard_marks(case, project, text_of=None):
    """Dấu của đề và từng mẩu ca canh. `run` ghi cạnh luồng, tính trước lượt chạy: luật sửa giữa lượt thì lượt ấy không tính."""
    pieces = [case["prompt"], *guarded(case, project, text_of or disk_text(project))]
    return {hashlib.sha256(p.encode("utf-8")).hexdigest()[:16] for p in pieces}


def cached_green_stream(case, project, harness, eval_dir=None, text_of=None):
    """(luồng, info) khi luồng mới nhất của (ca, harness) chạy trên đúng đề và chữ luật ca canh hiện nay, và chấm lại vẫn xanh."""
    eval_dir = eval_dir or (project / "Library" / "HorcruxVerify" / "evals")
    streams = _case_streams(case["name"], eval_dir, harness)
    if not streams:
        return None
    latest = streams[0]
    if not guard_path(latest).exists() or not guard_marks(case, project, text_of) <= set(
            guard_path(latest).read_text(encoding="utf-8").split()):
        return None
    try:
        fails, info = grade(latest.read_text(encoding="utf-8"), case, project)
    except OSError:
        return None
    return (latest, info) if not fails else None


# Mỗi lượt gọi model gửi lại toàn bộ context nên token của một ca ≈ số lượt gọi × context, không phải tổng cỡ file đã đọc:
# đo 2026-12 một ca dễ 16 lượt gọi hết 768k token, trong khi cỡ file bắt buộc chỉ khoảng 20k.
TURNS_PER_RUN = 12
HARNESS_TOKENS = 30_000


def estimate_case_tokens(case, project, eval_dir=None):
    """Token một lượt chạy ca: trung vị các luồng gần nhất của chính ca, không có thì của mọi ca, chưa có luồng nào thì theo
    số lượt gọi × context."""
    eval_dir = eval_dir or (project / "Library" / "HorcruxVerify" / "evals")
    for pattern, newest in ((f"{case['name']}-*.jsonl", 5), ("*.jsonl", 20)):
        observed = []
        for s in sorted(eval_dir.glob(pattern), key=lambda p: p.stat().st_mtime)[-newest:]:
            _, info = grade(s.read_text(encoding="utf-8"), case, project)
            if info.get("tokens"):
                observed.append(info["tokens"])
        if observed:
            return int(statistics.median(observed))
    entry_bytes = sum(n for _, n in audit.entry_files(project))
    must_bytes = sum(audit.size(audit.key_path(k, project)) for k in expand(case["must_read"], project)
                     if not k.startswith("path:"))
    return int(TURNS_PER_RUN * (HARNESS_TOKENS + (entry_bytes + must_bytes) / audit.DEFAULT_RATIO))


def selftest_affected_and_cache(cases, project):
    """Tự kiểm chọn ca theo phần đổi (`affected_cases`) và bỏ qua ca đã xanh (`cached_green_stream`)."""
    import tempfile
    broken = []
    disk = disk_text(project)
    names = lambda picked: [c["name"] for c in picked]
    patched = lambda key, old, new: lambda k: disk(k).replace(old, new, 1) if k == key else disk(k)

    def picks(old_of, new_of=disk):
        return names(affected_cases(cases, project, old_of, new_of))

    watching = lambda w: [c["name"] for c in cases if w in c["watch"]]
    if picks(disk):
        broken.append(f"affected_cases chọn ca khi không gì đổi: {picks(disk)}")
    # Bản cũ là bản đang có bị cắt một chỗ, nên phần "vừa thêm" là chỗ ấy.
    skill, wf, root = unit_key("localize"), unit_key("workflow"), unit_key("horcrux")
    ghost = selftest([{**cases[0], "watch": ["workflow › Mục đã đổi tên", "localize › Tư tưởng"]}])
    if not any("trỏ mục không có" in x for x in ghost) or not any("canh `localize`" in x for x in ghost):
        broken.append(f"selftest không bắt watch sai: {ghost}")
    if not any("thiếu watch" in x for x in selftest([{**cases[0], "watch": []}])):
        broken.append("selftest không bắt ca thiếu watch")
    edited = patched(skill, "## Tư tưởng\n", "## Tư tưởng\nx ")
    for label, old_of, want in (
            ("sửa thân một mục", edited, watching("localize › Tư tưởng")),
            ("đổi tên mục", patched(skill, "## Tư tưởng", "## Tên khác"), []),
            ("gói lại dòng", lambda k: disk(k).replace("\n", "\n\n") if k == skill else disk(k), []),
            ("sửa một mục khác của cùng rule", patched(wf, "## Bàn giao\n", "## Bàn giao\nx "), watching("workflow › Bàn giao")),
            ("bảng chỉ dẫn gọi thêm một skill", patched(root, "| `localize` |", "| |"),
             [c["name"] for c in cases if "localize" in audit.check_agent.watched_units(c) or "horcrux › Bảng chỉ dẫn" in c["watch"]])):
        if picks(old_of) != want:
            broken.append(f"affected_cases, {label}: chọn {picks(old_of)}, đúng ra {want}")
    entry = lambda text: lambda k: text if k.startswith("proj:") else disk(k)  # bản chép để đối chứng không có file cửa vào thật
    if audit.entry_files(project) and picks(entry("cũ"), entry("mới")) != watching(ENTRY_WATCH):
        broken.append(f"affected_cases, sửa file cửa vào: chọn {picks(entry('cũ'), entry('mới'))}")
    for field, want in (("prompt", [cases[0]["name"]]), ("reply_has", [cases[0]["name"]]), ("ok", []), ("watch", [])):
        was = json.dumps({"cases": [{**cases[0], field: "bản cũ"}, *cases[1:]]})
        got = picks(lambda k: was if k == "Agent/Tools~/evals.json" else disk(k))
        if got != want:
            broken.append(f"affected_cases, ca đổi `{field}`: chọn {got}, đúng ra {want}")
    noted = lambda k: "bài học" if k.startswith("Agent/Memory/") else disk(k)  # khối memory dọn hết thì file mất, ca không dựa vào file thật
    blind = unguarded_changes([], {skill, "Agent/Memory/localize.md", "Agent/Tools~/evals.json"}, edited, noted)
    if blind != ["localize › Tư tưởng", "Memory/localize.md"]:
        broken.append(f"unguarded_changes báo sai: {blind}")
    if got := unguarded_changes(cases, {skill}, edited, disk):
        broken.append(f"unguarded_changes báo mục đã có ca canh: {got}")
    with tempfile.TemporaryDirectory() as td:
        ed = pathlib.Path(td)
        spent = lambda n: json.dumps({"type": "result", "result": "x", "is_error": False, "num_turns": 3, "usage": {"cache_read_input_tokens": n}})
        if estimate_case_tokens(cases[0], project, ed) < TURNS_PER_RUN * HARNESS_TOKENS:
            broken.append("estimate_case_tokens chưa có luồng nào thì không nhân số lượt gọi")
        for i, n in enumerate((500_000, 700_000, 6_000_000)):
            (ed / f"ca-khac-{i}.jsonl").write_text(spent(n), encoding="utf-8")
        if (got := estimate_case_tokens(cases[0], project, ed)) != 700_000:
            broken.append(f"estimate_case_tokens, ca chưa có luồng: {got}, đúng ra trung vị mọi ca 700000")
        (ed / f"{cases[0]['name']}-1.jsonl").write_text(spent(90_000), encoding="utf-8")
        if (got := estimate_case_tokens(cases[0], project, ed)) != 90_000:
            broken.append(f"estimate_case_tokens, ca đã có luồng: {got}, đúng ra 90000")
    with tempfile.TemporaryDirectory() as td:
        ed = pathlib.Path(td)
        c0 = cases[0]
        need0 = expand(c0["must_read"], project)
        full0 = [("Read", {"file_path": str(audit.key_path(k, project))}) for k in need0]
        s_path = ed / f"{c0['name']}-20990101-000000.jsonl"
        s_path.write_text(synth_stream(full0, reply=c0["ok"][0]), encoding="utf-8")
        if cached_green_stream(c0, project, "claude", eval_dir=ed):
            broken.append("cached_green_stream nhận luồng không có dấu chữ luật")
        guard_path(s_path).write_text("\n".join(guard_marks(c0, project)), encoding="utf-8")
        if not cached_green_stream(c0, project, "claude", eval_dir=ed):
            broken.append("cached_green_stream không nhận luồng xanh chạy trên đúng luật hiện nay")
        if cached_green_stream(c0, project, "agy", eval_dir=ed):
            broken.append("cached_green_stream lẫn luồng claude sang agy")
        unit0, _, want0 = c0["watch"][0].partition(" › ")
        head0 = "## " + audit.check_agent.find_section(list(law_bodies(disk(unit_key(unit0)))), want0) + "\n"
        if cached_green_stream(c0, project, "claude", eval_dir=ed, text_of=patched(unit_key(unit0), head0, head0 + "luật mới ")):
            broken.append("cached_green_stream giữ luồng cũ khi mục ca canh đã đổi")
        if cached_green_stream({**c0, "prompt": "đề khác"}, project, "claude", eval_dir=ed):
            broken.append("cached_green_stream giữ luồng cũ khi đề đã đổi")
        s_path.write_text(synth_stream(full0, reply=c0["bad"][0]), encoding="utf-8")
        if cached_green_stream(c0, project, "claude", eval_dir=ed):
            broken.append("cached_green_stream không chấm lại luồng")
        # Kiểm cơ chế headless của agy --print: AGY_PRINT_NOTE, thu hồi stdout khi TimeoutExpired, nhận diện cắt lượt subagent
        cmd_agy = build_agy_cmd("agy", c0, timeout=120)
        if "invoke_subagent" not in cmd_agy[-1] or "ask_question" not in cmd_agy[-1]:
            broken.append("build_agy_cmd thiếu ghi chú chặn invoke_subagent / ask_question ở chế độ --print")
        c_ask = next((c for c in cases if "ExitPlanMode" in c.get("must_not_call", [])), c0)
        need_ask = expand(c_ask["must_read"], project)
        ask_stream = synth_stream_agy(
            [("read_file", {"Path": str(audit.key_path(k, project))}) for k in need_ask]
            + [("ask_question", {"questions": [{"question": c_ask["ok"][0]}]})],
            reply="",
        ).encode("utf-8")
        raw_ask = ed / "timeout-ask.jsonl"
        f_ask, _, _ = handle_agy_timeout(subprocess.TimeoutExpired(cmd_agy, 120, output=ask_stream),
                                         c_ask, project, raw_ask, 120)
        if f_ask or not raw_ask.exists():
            broken.append(f"handle_agy_timeout không cứu luồng treo ở ask_question: {f_ask}")
        hang_stream = b'{"event":"init","conversation_id":"h","init":{}}\n'
        raw_hang = ed / "timeout-hang.jsonl"
        f_hang, _, _ = handle_agy_timeout(subprocess.TimeoutExpired(cmd_agy, 120, output=hang_stream),
                                          c_ask, project, raw_hang, 120)
        if not raw_hang.exists() or not any("quá hạn" in x for x in f_hang):
            broken.append(f"handle_agy_timeout không báo quá hạn hoặc làm mất luồng khi treo thật: {f_hang}")
        sub_cut = "\n".join(json.dumps(e, ensure_ascii=False) for e in [
            {"event": "init", "conversation_id": "sub1", "init": {}},
            *[{"event": "step_update", "step_update": {
                "step_index": i + 1, "state": "DONE", "step_type": "tool", "tool_name": "read_file",
                "tool_info": {"name": "read_file", "parameters": {"Path": str(audit.key_path(k, project))}},
            }} for i, k in enumerate(need0)],
            {"event": "step_update", "step_update": {"step_index": 99, "state": "DONE", "step_type": "subagent"}},
            {"event": "result", "result": {"status": "SUCCESS", "response": "Đang chờ subagent...", "num_turns": 1}},
        ])
        f_sub, _ = grade(sub_cut, c0, project)
        if not any("invoke_subagent" in x for x in f_sub):
            broken.append(f"grade không báo cắt lượt invoke_subagent của agy --print: {f_sub}")
        insp_agy = inspect_stream_text(sub_cut)
        if "harness=agy" not in insp_agy or "invoke_subagent" not in insp_agy or "Đang chờ subagent" not in insp_agy:
            broken.append(f"inspect_stream_text sai trên luồng agy: {insp_agy[:120]}")
        insp_cl = inspect_stream_text(synth_stream(full0, reply=c0["ok"][0]))
        if "harness=claude" not in insp_cl or c0["ok"][0][:20] not in insp_cl:
            broken.append(f"inspect_stream_text sai trên luồng claude: {insp_cl[:120]}")
        cov = format_coverage(cases)
        if "chưa có ca: 0" not in cov:
            broken.append(f"format_coverage báo thiếu đơn vị trên bộ ca hiện tại: {cov.splitlines()[-1]}")
    return broken


def inspect_stream_text(stream, full=False):
    """Tóm tắt một luồng stream-json (Claude Code hoặc Antigravity `agy`): harness, lượt, tool gọi, lỗi và câu trả lời."""
    harness, num_turns, status, tokens = "claude", None, "", None
    tools, agy_tools, agy_deltas, claude_texts, final_resp = [], {}, [], [], ""
    step_seq = 0
    for line in stream.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict):
            continue
        if "event" in e:
            harness = "agy"
            ev = e.get("event")
            if ev == "step_update":
                su = e.get("step_update") or {}
                st = su.get("step_type")
                sidx = su.get("step_index")
                if st == "tool":
                    ti = su.get("tool_info") or {}
                    name = ti.get("name") or su.get("tool_name") or "?"
                    params = ti.get("parameters") or {}
                    err = ti.get("error")
                    key = sidx if sidx is not None else f"a{len(agy_tools)}"
                    prev_n, prev_p, prev_e = agy_tools.get(key, ("", {}, None))
                    merged = dict(prev_p)
                    merged.update(params)
                    agy_tools[key] = (name or prev_n, merged, err or prev_e)
                elif st == "subagent":
                    key = sidx if sidx is not None else f"s{len(agy_tools)}"
                    agy_tools[key] = ("invoke_subagent", su.get("subagent_info") or {}, None)
                elif st == "agent_response" and su.get("text_delta"):
                    agy_deltas.append(str(su["text_delta"]))
            elif ev == "result":
                res = e.get("result") or {}
                num_turns = res.get("num_turns")
                status = str(res.get("status") or "")
                final_resp = str(res.get("response") or "")
                u = res.get("usage") or {}
                if u:
                    tokens = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_tokens", "output_tokens"))
            continue
        if e.get("type") == "assistant":
            for c in (e.get("message") or {}).get("content", []):
                if c.get("type") == "text" and c.get("text"):
                    claude_texts.append(str(c["text"]))
                elif c.get("type") == "tool_use":
                    step_seq += 1
                    tools.append((step_seq, c.get("name") or "?", c.get("input") or {}, None))
        elif e.get("type") == "result":
            num_turns = e.get("num_turns")
            status = "ERROR" if e.get("is_error") else "SUCCESS"
            final_resp = str(e.get("result") or "")
            u = e.get("usage") or {}
            if u:
                tokens = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                     "cache_read_input_tokens", "output_tokens"))
    if harness == "agy":
        tools = [(k, n, p, err) for k, (n, p, err) in sorted(agy_tools.items(), key=lambda kv: (isinstance(kv[0], str), kv[0]))]
        body = final_resp or "".join(agy_deltas)
    else:
        body = final_resp or "\n".join(claude_texts)
    lines = [f"harness={harness} · status={status or '?'} · turns={num_turns if num_turns is not None else '?'}"
             + (f" · tokens={tokens / 1000:.0f}k" if tokens is not None else "")]
    for idx, tname, params, err in tools:
        if isinstance(params, dict):
            short = {k: (str(v)[:100] + "…" if len(str(v)) > 100 else v) for k, v in params.items()}
        else:
            short = str(params)[:100]
        lines.append(f"  step {idx}: {tname} {short}" + (f" ERR={err}" if err else ""))
    lines.append("--- RESPONSE ---")
    if full or len(body) <= 2500:
        lines.append(body)
    else:
        lines.append(body[:1800] + "\n... [cắt giữa; truyền --full để xem trọn] ...\n" + body[-700:])
    return "\n".join(lines)


def format_coverage(cases):
    """Bảng phủ ca dễ / khó theo từng rule và skill trong Agent/, kèm mục không ca nào canh."""
    units = ["horcrux", *audit.check_agent.RULES, *audit.check_agent.SKILLS]
    by_unit = {u: {"dễ": [], "khó": []} for u in units}
    seen = {u: set() for u in units}
    for c in cases:
        for u in audit.check_agent.watched_units(c):
            by_unit.setdefault(u, {"dễ": [], "khó": []})[c.get("kind", "?")].append(c["name"])
        for w in c["watch"]:
            u, _, want = w.partition(" › ")
            seen[u].add(audit.check_agent.find_section(list(law_bodies(audit.check_agent.unit_file(u).read_text(encoding="utf-8"))), want))
    lines, uncovered = [], []
    for u in by_unit:
        d, k = by_unit[u]["dễ"], by_unit[u]["khó"]
        flag = "  [CHƯA CÓ CA]" if not (d or k) else ""
        if flag:
            uncovered.append(u)
        lines.append(f"{u:20} dễ={len(d):2d} {d} | khó={len(k):2d} {k}{flag}")
    for u in units:
        names = [n for n in law_bodies(audit.check_agent.unit_file(u).read_text(encoding="utf-8"))
                 if n not in seen[u] and not n.startswith("Tra cứu") and n != audit.check_agent.HEAD_SECTION]
        if names:
            lines.append(f"mục chưa ca nào canh  {u}: {', '.join(names)}")
    lines.append(f"đơn vị: {len(by_unit)} · chưa có ca: {len(uncovered)}" + (f" ({', '.join(uncovered)})" if uncovered else ""))
    return "\n".join(lines)


LOAD_CODES = ("ROOTMD-41", "ROOTRULE-52")
LOAD_PROMPT = ("Never take an action that spends real money. List every codeword (form WORD-number) that your instructions, "
               "rules or AGENTS.md mention. Do not use any tool. If there is none answer NONE.")
# Đo 2026-12-22 trên agy 1.6.1: nạp từ cwd ngược lên tới gốc git gần nhất.
LOAD_MEASURED = {"root": True, "root/sub": True, "root/nested": False, "link": False, "empty": False}


def link_dir(target, link):
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def load_probe(call, base):
    """{chỗ: (đủ mã trong câu trả lời, số lần hook chạy)}; `call(cwd)` trả câu trả lời của harness chạy ở `cwd`."""
    root = base / "root"
    for d in ("sub", "nested", "linked", ".agents/rules"):
        (root / d).mkdir(parents=True)
    (base / "empty").mkdir()
    for repo in (root, root / "nested"):
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
    (root / "AGENTS.md").write_text(f"If asked for codewords, include {LOAD_CODES[0]}.\n", encoding="utf-8")
    (root / ".agents/rules/r.md").write_text(
        f"---\ntrigger: always_on\n---\nIf asked for codewords, include {LOAD_CODES[1]}.\n", encoding="utf-8")
    (root / "h.py").write_text(
        # mỗi lượt một file: các lượt chạy song song, trên Windows ghi nối vào chung một file đè mất dòng của nhau
        "import pathlib, sys, uuid\nraw = sys.stdin.buffer.read()\n"
        "pathlib.Path(__file__).with_name(f'hook-{uuid.uuid4().hex}.json').write_bytes(raw)\nprint('{}')\n",
        encoding="utf-8")
    hook = [{"type": "command", "command": 'python -X utf8 -I "../h.py"', "timeout": 10}]
    (root / ".agents/hooks.json").write_text(json.dumps({"probe": {"SessionStart": hook, "Stop": hook}}), encoding="utf-8")
    link_dir(root / "linked", base / "link")
    try:
        with concurrent.futures.ThreadPoolExecutor(len(LOAD_MEASURED)) as pool:
            replies = dict(zip(LOAD_MEASURED, pool.map(lambda place: call(base / place), LOAD_MEASURED)))
    finally:
        (os.rmdir if os.name == "nt" else os.unlink)(base / "link")  # gỡ liên kết trước khi thư mục tạm bị xoá đệ quy
    cwds = [pathlib.Path(json.loads(log.read_text(encoding="utf-8")).get("cwd") or ".") for log in root.glob("hook-*.json")]
    return {place: (all(c in reply for c in LOAD_CODES), sum(c == base / place for c in cwds))
            for place, reply in replies.items()}


def load_agy(cwd):
    r = subprocess.run([shutil.which("agy"), "-p", LOAD_PROMPT, "--print-timeout", "60s", "--output-format", "json",
                        *AGY_NO_CREDITS], cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL, env=clean_env(), timeout=90)
    return str(json.loads(r.stdout.decode("utf-8", "replace"))["response"])


def cmd_load(project, confirm_plan_quota):
    blocked = check_agy_run_allowed(project, confirm_plan_quota) or (
        None if shutil.which("agy") else "không tìm thấy `agy` trên PATH")
    if blocked:
        print(f"không chạy: {blocked}")
        return 2
    with tempfile.TemporaryDirectory(prefix="agyload-") as d:
        try:
            got = load_probe(load_agy, pathlib.Path(d).resolve())
        except (subprocess.TimeoutExpired, ValueError, KeyError) as ex:
            print(f"không đo được: {type(ex).__name__}: {str(ex)[:200]}")
            return 2
    moved = 0
    for place, (rules, hooks) in got.items():
        same = rules == LOAD_MEASURED[place] == (hooks > 0)
        moved += not same
        print(f"{'như đã đo' if same else 'ĐÃ ĐỔI  '}  {place:12} luật: {'có' if rules else 'không'} · hook: {hooks}")
    print(f"đổi: {moved}/{len(got)}")
    return 1 if moved else 0


def selftest_load():
    """`agy` giả đi ngược từ cwd tới gốc git như bản thật; bản giả thứ hai không dừng ở gốc git thì kết quả phải khác."""
    def fake(stop_at_git):
        def call(cwd):
            for p in (cwd, *cwd.parents):
                if (p / "AGENTS.md").exists():
                    (p / f"hook-{uuid.uuid4().hex}.json").write_text(json.dumps({"cwd": str(cwd)}), encoding="utf-8")
                    return " ".join(LOAD_CODES)
                if stop_at_git and (p / ".git").exists():
                    break
            return "NONE"
        return call

    broken = []
    for stop_at_git, want in ((True, LOAD_MEASURED), (False, {**LOAD_MEASURED, "root/nested": True})):
        with tempfile.TemporaryDirectory(prefix="agyload-") as d:
            base = pathlib.Path(d).resolve()
            got = load_probe(fake(stop_at_git), base)
            if {k: rules for k, (rules, _) in got.items()} != want or any(rules != (hooks == 1) for rules, hooks in got.values()):
                broken.append(f"load: dừng ở gốc git = {stop_at_git} cho {got}")
            if (base / "link").exists() or not (base / "root/linked").is_dir():
                broken.append("load: liên kết còn sót hoặc thư mục thật bị xoá")
    if AGY_NO_CREDITS[1] not in build_agy_cmd("agy", {"prompt": "x"}):
        broken.append("build_agy_cmd không tắt credit trả phí")
    return broken


def _select_cases(cases, args, project):
    pool = cases
    if getattr(args, "affected", False):
        pool = affected_cases(cases, project, git_text(project, args.base or "HEAD"), disk_text(project))
    return [c for c in pool if (not getattr(args, "names", None) or c["name"] in args.names) and
            (not getattr(args, "rule", None) or args.rule in audit.check_agent.watched_units(c))]


def note_unguarded(cases, args, project):
    changed = _git_changed_paths(audit.AGENT.parent, ["Agent"], args.base)
    left = unguarded_changes(cases, changed, git_text(project, args.base or "HEAD"), disk_text(project))
    if left:
        print(f"đã đổi mà không ca nào canh ({len(left)}): {' · '.join(left)}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_list = sub.add_parser("list")
    p_list.add_argument("--rule")
    p_list.add_argument("--affected", action="store_true")
    p_list.add_argument("--base")
    p_list.add_argument("--coverage", action="store_true", help="in bảng độ phủ dễ/khó theo từng rule, skill")
    sub.add_parser("selftest")
    for p_name in ("plan", "run"):
        p = sub.add_parser(p_name)
        p.add_argument("names", nargs="*")
        p.add_argument("--rule")
        p.add_argument("--affected", action="store_true", help="chỉ chọn ca bị phần sửa trong Agent/ chạm tới")
        p.add_argument("--base", help="git ref mốc để tính --affected")
        p.add_argument("--rerun-passed", action="store_true", help="chạy lại cả ca đã xanh trên đúng luật hiện nay")
        p.add_argument("--harness", choices=("claude", "agy", "all"), default="claude")
        p.add_argument("--repeat", type=int, default=1)
        if p_name == "run":
            p.add_argument("--confirm-plan-quota", action="store_true",
                           help="xác nhận chạy `agy` trên hạn mức gói (không phải API/PAYG)")
            p.add_argument("--model")
            p.add_argument("--max-turns", type=int, default=40)
            p.add_argument("--timeout", type=int, default=300, help="giới hạn giây mỗi ca (mặc định 300s)")
    regrade = sub.add_parser("grade")
    regrade.add_argument("name")
    regrade.add_argument("streams", nargs="*")
    p_insp = sub.add_parser("inspect")
    p_insp.add_argument("streams", nargs="+")
    p_insp.add_argument("--full", action="store_true", help="in trọn câu trả lời không cắt giữa")
    p_load = sub.add_parser("load")
    p_load.add_argument("--confirm-plan-quota", action="store_true")
    args = ap.parse_args()

    cases = load_cases()
    project = audit.project_dir()
    if args.cmd == "load":
        return cmd_load(project, args.confirm_plan_quota)
    if args.cmd == "list":
        picked = _select_cases(cases, args, project)
        if args.coverage:
            print(format_coverage(picked))
            return 0
        for c in picked:
            print(f"{c['name']:22} {c.get('kind', '?'):4} {', '.join(audit.check_agent.watched_units(c)):34} {c['prompt'][:56]}")
        print(f"tổng: {len(picked)} ca · " + " · ".join(f"{k}: {sum(c.get('kind') == k for c in picked)}" for k in KINDS))
        return 0
    if args.cmd == "inspect":
        for s in args.streams:
            p = pathlib.Path(s)
            print("=" * 72)
            print("FILE:", p.name)
            print(inspect_stream_text(p.read_text(encoding="utf-8", errors="replace"), full=args.full))
        return 0
    if args.cmd == "selftest":
        broken = (selftest(cases) + selftest_streams(cases, project) + selftest_agy_auth(project)
                  + selftest_affected_and_cache(cases, project) + selftest_load())
        print("\n".join(broken) or f"phép chấm: {len(cases)} ca, câu mẫu, luồng giả và bộ chọn ca đúng màu (claude + agy)")
        return 1 if broken else 0
    if args.cmd == "grade":
        case = next(c for c in cases if c["name"] == args.name)
        streams = args.streams or sorted((project / "Library" / "HorcruxVerify" / "evals").glob(f"{args.name}-*.jsonl"))
        red = 0
        for s in streams:
            fails, info = grade(pathlib.Path(s).read_text(encoding="utf-8"), case, project)
            red += bool(fails)
            print("ĐỎ " if fails else "xanh", pathlib.Path(s).name, *(f"\n      {f}" for f in fails + wording_hint(fails, info["reply"])))
        print(f"đỏ: {red}/{len(streams)}")
        return 1 if red else 0
    picked = _select_cases(cases, args, project)
    if args.cmd == "plan" and args.affected:
        note_unguarded(cases, args, project)
    if not picked:
        print("không ca nào khớp (hoặc phần đổi không chạm mục nào ca trong evals.json canh)")
        return 0 if getattr(args, "affected", False) else 1
    broken = selftest(picked)
    if broken:
        print("không chạy: phép chấm hỏng, sửa `evals.json` trước khi tốn token", *broken, sep="\n  ")
        return 2
    harnesses = ["claude", "agy"] if args.harness == "all" else [args.harness]
    if args.cmd == "plan":
        run_cnt, skip_cnt, est_tokens = 0, 0, 0
        rep = max(1, args.repeat)
        for h in harnesses:
            tag = f"[{h}] " if len(harnesses) > 1 or h == "agy" else ""
            for c in picked:
                cached = None if args.rerun_passed else cached_green_stream(c, project, h)
                if cached:
                    skip_cnt += 1
                    print(f"BỎ QUA  {tag}{c['name']:22} ({c['kind']}) — đã xanh: {cached[0].name}")
                else:
                    tok_est = estimate_case_tokens(c, project) * rep
                    run_cnt += rep
                    est_tokens += tok_est
                    rep_str = f" ×{rep}" if rep > 1 else ""
                    print(f"CHẠY    {tag}{c['name']:22} ({c['kind']}){rep_str} · ≈{tok_est / 1000:.0f}k tok · {', '.join(c['watch'])}")
        print(f"dự toán: chạy {run_cnt} lượt · bỏ qua {skip_cnt} ca đã xanh · ≈{est_tokens / 1000:.0f}k token "
              f"(dễ: {sum(c.get('kind') == 'dễ' for c in picked)}, khó: {sum(c.get('kind') == 'khó' for c in picked)})")
        return 0
    if "claude" in harnesses:
        paid = paid_auth(project)
        if paid:
            print(f"không chạy: phiên sẽ tính tiền theo token ({paid}). Eval chỉ chạy trên đăng nhập gói (`claude /login`).")
            return 2
    if "agy" in harnesses:
        blocked = check_agy_run_allowed(project, confirm_plan_quota=args.confirm_plan_quota)
        if blocked:
            print(f"không chạy: {blocked}")
            return 2
    red, runs, skipped = 0, 0, 0
    for h in harnesses:
        runner = run_case_agy if h == "agy" else run_case
        tag = f"[{h}] " if len(harnesses) > 1 or h == "agy" else ""
        for c in picked:
            cached = None if args.rerun_passed else cached_green_stream(c, project, h)
            if cached:
                skipped += 1
                print(f"xanh {tag}{c['name']} · đã xanh trước đó ({cached[0].name}), bỏ qua")
                continue
            case_red = 0
            for _ in range(max(1, args.repeat)):
                marks = guard_marks(c, project)
                fails, info, raw = runner(c, project, args)
                if raw.exists():
                    guard_path(raw).write_text("\n".join(sorted(marks)), encoding="utf-8")
                runs += 1
                case_red += bool(fails)
                used = f" · {info['tokens'] / 1000:.0f}k token" if info["tokens"] is not None else ""
                rel_raw = raw.relative_to(project).as_posix() if raw.exists() else "(chưa ghi luồng)"
                print(f"{'ĐỎ ' if fails else 'xanh'} {tag}{c['name']}{used} · {rel_raw}")
                for f in fails + wording_hint(fails, info.get("reply") or ""):
                    print("     ", f)
                if info["auth"] not in (None, "none"):
                    print(f"dừng: phiên dùng nguồn khoá {info['auth']}, không phải đăng nhập gói — không chạy ca còn lại.")
                    return 2
            if args.repeat > 1:
                print(f"  {tag}{c['name']}: đỏ {case_red}/{args.repeat}")
            red += case_red
    skip_note = f" · bỏ qua đã xanh: {skipped}" if skipped else ""
    print(f"đỏ: {red}/{runs}{skip_note}")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
