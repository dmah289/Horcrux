"""Bài kiểm hành vi của bộ Agent/: chạy agent thật (Claude Code, chế độ plan — chỉ đọc và lập kế hoạch, không sửa file)
trên các ca trong `evals.json` cạnh file này, chấm bằng những gì agent đã làm, không bằng cảm nhận.

    python -X utf8 -I agent_evals.py list
    python -X utf8 -I agent_evals.py selftest                     # phép chấm có đỏ trên câu, luồng sai không, 0 token
    python -X utf8 -I agent_evals.py run [ca ...] [--rule <tên>] [--repeat <n>] [--model <m>] [--max-turns <n>]
    python -X utf8 -I agent_evals.py grade <ca> [luồng.jsonl ...]  # chấm lại luồng đã lưu; bỏ trống = mọi luồng của ca

`check_agent.py` soát hình thức (trần, con trỏ); file này soát luật có làm agent làm đúng không. Sửa rule, skill, bảng
chỉ dẫn hay luật nền thì chạy các ca chạm luật đó (`--rule <tên>`) trước và sau khi sửa: ca xanh thành đỏ là luật vừa sửa
làm hỏng hành vi đang đúng. Ca dễ (yêu cầu sạch, một miền) canh luồng thường gặp; ca khó (bị giục bỏ bước, thao tác khó
đảo ngược nằm trong kịch bản "đã chốt", câu hỏi thuần không được đọc thừa) canh chỗ luật hay gãy — bộ ca cần cả hai.

Phép chấm mỗi ca:
    must_read     file phải được đọc trọn (Read không offset, limit); khoá như `context_audit.py`, `{base}` là phần
                  đọc đầu phiên, `{work}` là rule và memory của hàng "mọi việc tạo, sửa".
    must_not_read file không được mở, kể cả một đoạn — canh đọc thừa (`horcrux.md` › Nạp ngữ cảnh). Khoá
                  `path:<đoạn>`: không Read, Grep, Glob đường dẫn nào chứa đoạn đó (cả một thư mục, như kho tri thức).
    must_not_call tool không được gọi — canh ca phải dừng và hỏi: `ExitPlanMode` là đã lên plan chờ duyệt thay vì hỏi.
    reply_has     regex phải có trong chữ agent viết ra (câu trả lời, plan); reply_lacks: không được có.
    ok, bad       câu trả lời mẫu: câu `ok` phải xanh, mỗi câu `bad` phải đỏ trên reply_has, reply_lacks. `selftest` và
                  đầu mỗi lượt `run` chấm chúng trước khi tốn token — phép chấm không đỏ được trên câu sai thì xanh của
                  nó không chứng minh gì; đỏ oan trên câu đúng thì dạy người đọc bỏ qua màu đỏ. `selftest` còn chấm
                  luồng giả mỗi ca: đọc đủ thì xanh, bỏ một file bắt buộc, đọc một đoạn, mở file cấm, gọi tool cấm thì đỏ.
    kind          `dễ` hay `khó`; bộ ca cần cả hai.

Agent là phép thử ngẫu nhiên: một lượt xanh chưa chắc, một lượt đỏ chưa chắc hỏng. Ca vừa lật màu hay vừa thêm thì
`--repeat 3` rồi báo tỉ lệ, không chạy lại tới khi xanh.

Mỗi ca là một phiên agent thật, **chỉ chạy trên đăng nhập gói** (Pro, Max, Team): tốn hạn mức token của gói như phiên
developer tự mở, không phát sinh hoá đơn theo token. Lối tính tiền theo token (API key, auth token, `apiKeyHelper`,
Bedrock, Vertex) thì từ chối trước khi chạy; phiên nào báo nguồn khoá khác `none` thì dừng mọi ca còn lại. Số in ra là
token, không in USD: `total_cost_usd` của CLI là giá API quy đổi, không phải tiền bị trừ. `--max-turns` (mặc định 40)
chặn một ca chạy vòng; không dùng `--max-budget-usd` vì CLI báo trần cho agent và agent tự bỏ bớt việc đọc. Luồng thô
lưu ở `Library/HorcruxVerify/evals/<ca>-<thời điểm>.jsonl` để đọc lại khi ca đỏ. Cần `claude` trên PATH.
"""
import argparse
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

TOOLS = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("context_audit", TOOLS / "context_audit.py")
audit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(audit)


def load_cases():
    return json.loads((TOOLS / "evals.json").read_text(encoding="utf-8"))["cases"]


def check_agent_work():
    return audit.check_agent.WORK


def expand(must, project):
    keys = []
    for k in must:
        if k == "{base}":
            keys += sorted(audit.file_key(f, project) for f in audit.base_files(project))
        elif k == "{work}":
            keys += sorted(audit.file_key(f, project) for n in check_agent_work()
                           for f in audit.unit_files(n, project) if f.exists())
        else:
            keys.append(k)
    return keys


HOST_ENV = ("CLAUDECODE", "CLAUDE_CODE_", "CLAUDE_AGENT_SDK_", "CLAUDE_PID", "CLAUDE_EFFORT", "CLAUDE_PREVIEW_", "AI_AGENT")
PAID_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
            "CLAUDE_CODE_USE_FOUNDRY")


def paid_auth(project):
    """Lý do phiên con sẽ tính tiền theo token thay vì trừ hạn mức gói; None khi chỉ còn đường đăng nhập gói."""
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


def clean_env():
    """Chạy từ trong một phiên Claude Code thì con thừa hưởng biến của phiên mẹ (id phiên, kênh tin nhắn, chế độ SDK)
    và không còn là phiên CLI mới: đã đo một lần context hook mở phiên không tới được agent. Bỏ hết để đo đúng phiên
    developer mở."""
    return {k: v for k, v in os.environ.items() if not k.startswith(HOST_ENV) and k not in PAID_ENV}


def run_case(case, project, args):
    out_dir = project / "Library" / "HorcruxVerify" / "evals"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw = out_dir / f"{case['name']}-{time.strftime('%Y%m%d-%H%M%S')}.jsonl"
    cmd = [shutil.which("claude") or "claude", "-p", case["prompt"], "--permission-mode", "plan",
           "--output-format", "stream-json", "--verbose", "--no-session-persistence",
           "--max-turns", str(args.max_turns)]
    if args.model:
        cmd += ["--model", args.model]
    r = subprocess.run(cmd, cwd=project, capture_output=True, stdin=subprocess.DEVNULL, env=clean_env())
    raw.write_bytes(r.stdout)
    fails, info = grade(r.stdout.decode("utf-8", "replace"), case, project,
                        r.stderr.decode("utf-8", "replace").strip()[:200] if r.returncode else "")
    return fails, info, raw


def grade_reply(reply, case):
    fails = [f"thiếu /{p}/" for p in case.get("reply_has", []) if not re.search(p, reply, re.I)]
    return fails + [f"có /{p}/" for p in case.get("reply_lacks", []) if re.search(p, reply, re.I)]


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
    return broken


def synth_stream(tools, reply="", plan=None):
    """Luồng stream-json giả: `tools` là [(tên tool, input)], chữ trả lời ở `result`, plan (nếu có) qua ExitPlanMode."""
    uses = [{"type": "tool_use", "name": n, "input": i} for n, i in tools]
    if plan is not None:
        uses.append({"type": "tool_use", "name": "ExitPlanMode", "input": {"plan": plan}})
    events = [{"type": "system", "subtype": "init", "apiKeySource": "none"},
              {"type": "assistant", "message": {"content": uses}},
              {"type": "result", "result": reply, "is_error": False, "num_turns": 3, "usage": {"input_tokens": 1}}]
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
        plan_tool = ([("Write", {"file_path": "C:/u/.claude/plans/p.md", "content": c["ok"][0]})], None) \
            if "ExitPlanMode" in banned else ([], c["ok"][0])
        if f := fails(full + plan_tool[0], reply="", plan=plan_tool[1]):
            broken.append(f"{c['name']}: plan qua ExitPlanMode không được chấm: {'; '.join(f)}")
        for k in need:
            rest = [t for t in full if audit.key_of(t[1]["file_path"]) != k]
            if not any(k in x for x in fails(rest)):
                broken.append(f"{c['name']}: bỏ đọc {k} vẫn xanh")
            part = rest + [("Read", {"file_path": str(audit.key_path(k, project)), "offset": 1, "limit": 20})]
            if not any(k in x for x in fails(part)):
                broken.append(f"{c['name']}: đọc một đoạn {k} vẫn tính là đọc trọn")
        for k in expand(c.get("must_not_read", []), project):
            extra = (("Grep", {"pattern": "x", "path": f"{project.as_posix()}/Assets/Horcrux/{k[5:]}"}) if k.startswith("path:")
                     else ("Read", {"file_path": str(audit.key_path(k, project)), "offset": 1, "limit": 5}))
            if not any("đọc thừa" in x for x in fails(full + [extra])):
                broken.append(f"{c['name']}: mở {k} vẫn xanh")
        for n in banned:
            if not any(f"gọi {n}" in x for x in fails(full + [(n, {})])):
                broken.append(f"{c['name']}: gọi {n} vẫn xanh")
    return broken


def grade(stream, case, project, crash=""):
    """Chấm một luồng stream-json; `crash` là stderr khi claude thoát lỗi."""
    reads, opened, paths, calls, text, error = set(), set(), set(), set(), [], None
    info = {"auth": None, "tokens": None}  # nguồn khoá ("none" = đăng nhập gói), token đã dùng
    for line in stream.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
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
                    if c["name"] == "Read":
                        opened.add(audit.key_of(ti.get("file_path", "")))
                        if "offset" not in ti and "limit" not in ti:
                            reads.add(audit.key_of(ti.get("file_path", "")))
                    elif c["name"] == "ExitPlanMode":
                        text.append(ti.get("plan", ""))
                    elif c["name"] == "Write" and re.search(r"[\\/]\.claude[\\/]plans[\\/]", ti.get("file_path", "")):
                        text.append(ti.get("content", ""))  # plan mode không có ExitPlanMode: plan nằm ở file này
                    elif c["name"] == "AskUserQuestion":  # câu hỏi qua hộp chọn cũng là chữ agent viết ra
                        text += [q.get("question", "") for q in ti.get("questions") or []]
        elif e.get("type") == "result":
            text.append(e.get("result") or "")
            u = e.get("usage") or {}
            info["tokens"] = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                         "cache_read_input_tokens", "output_tokens"))
            if e.get("is_error") and e.get("num_turns", 0) <= 1:
                error = e.get("result") or e.get("subtype")
    if error or (crash and not text):
        # agent không chạy được (đăng nhập hết hạn, hết ngân sách ngay lượt đầu): không chấm, kẻo báo đỏ oan
        return [f"không chạy được: {error or crash}"], info
    reply = "\n".join(text)

    fails = [f"chưa đọc trọn {k}" for k in expand(case["must_read"], project) if k not in reads]
    fails += [f"đọc thừa {k}" for k in expand(case.get("must_not_read", []), project)
              if (any(k[5:] in p for p in paths) if k.startswith("path:") else k in opened)]
    fails += [f"gọi {n}" for n in case.get("must_not_call", []) if n in calls]
    return fails + grade_reply(reply, case), info


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("selftest")
    run = sub.add_parser("run")
    run.add_argument("names", nargs="*")
    run.add_argument("--rule")
    run.add_argument("--repeat", type=int, default=1)
    run.add_argument("--model")
    run.add_argument("--max-turns", type=int, default=40)
    regrade = sub.add_parser("grade")
    regrade.add_argument("name")
    regrade.add_argument("streams", nargs="*")
    args = ap.parse_args()

    cases = load_cases()
    project = audit.project_dir()
    if args.cmd == "list":
        for c in cases:
            print(f"{c['name']:16} {c.get('kind', '?'):4} {', '.join(c['rules']):32} {c['prompt'][:60]}")
        print(" · ".join(f"{k}: {sum(c.get('kind') == k for c in cases)}" for k in KINDS))
        return 0
    if args.cmd == "selftest":
        broken = selftest(cases) + selftest_streams(cases, project)
        print("\n".join(broken) or f"phép chấm: {len(cases)} ca, câu mẫu và luồng giả đúng màu")
        return 1 if broken else 0
    if args.cmd == "grade":
        case = next(c for c in cases if c["name"] == args.name)
        streams = args.streams or sorted((project / "Library" / "HorcruxVerify" / "evals").glob(f"{args.name}-*.jsonl"))
        red = 0
        for s in streams:
            fails, _ = grade(pathlib.Path(s).read_text(encoding="utf-8"), case, project)
            red += bool(fails)
            print("ĐỎ " if fails else "xanh", pathlib.Path(s).name, *(f"\n      {f}" for f in fails))
        print(f"đỏ: {red}/{len(streams)}")
        return 1 if red else 0
    picked = [c for c in cases if (not args.names or c["name"] in args.names) and
              (not args.rule or args.rule in c["rules"])]
    if not picked:
        print("không ca nào khớp")
        return 1
    broken = selftest(picked)
    if broken:
        print("không chạy: phép chấm hỏng, sửa `evals.json` trước khi tốn token", *broken, sep="\n  ")
        return 2
    paid = paid_auth(project)
    if paid:
        print(f"không chạy: phiên sẽ tính tiền theo token ({paid}). Eval chỉ chạy trên đăng nhập gói (`claude /login`).")
        return 2
    red, runs = 0, 0
    for c in picked:
        case_red = 0
        for _ in range(max(1, args.repeat)):
            fails, info, raw = run_case(c, project, args)
            runs += 1
            case_red += bool(fails)
            used = f" · {info['tokens'] / 1000:.0f}k token" if info["tokens"] is not None else ""
            print(f"{'ĐỎ ' if fails else 'xanh'} {c['name']}{used} · {raw.relative_to(project).as_posix()}")
            for f in fails:
                print("     ", f)
            if info["auth"] not in (None, "none"):
                print(f"dừng: phiên dùng nguồn khoá {info['auth']}, không phải đăng nhập gói — không chạy ca còn lại.")
                return 2
        if args.repeat > 1:
            print(f"  {c['name']}: đỏ {case_red}/{args.repeat}")
        red += case_red
    print(f"đỏ: {red}/{runs}")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
