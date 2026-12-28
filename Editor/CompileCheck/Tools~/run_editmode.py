#!/usr/bin/env python3
"""Chạy test EditMode trong Editor đang mở, chỉ nhận kết quả đủ mọi test của lượt. verify.sh gọi, mỗi assembly một lần.

  python -X utf8 -I run_editmode.py --cli <unity> --project <gốc> --label <asm> --timeout <giây> --stall <giây>
                                    --out <file> (--assembly <tên> | --class <lớp> [--class <lớp>]...)

Mỗi --class một lượt `test run`: bộ lọc testName của Unity CLI chỉ nhận một chuỗi con. Đủ mọi lượt thì ghi --out, mỗi lượt
một dòng object {Summary: {Total}, Results: [{FullName, Status, Message}]}.
Mã thoát: 0 đủ kết quả · 1 hỏng, chạy lại ngay cũng vậy · 3 lượt mất hay thiếu kết quả, gọi lại được.

Editor chạy lệnh CLI lần lượt, mỗi lúc một lệnh: `test run` đứng chờ kết quả thì lệnh hỏi tiến độ và lệnh huỷ xếp hàng tới
khi nó xong. Vì vậy gửi lượt test ở kiểu không chờ (--async_tests) rồi hỏi `test status`.
Hạn giờ của `test run` và lệnh `test cancel` chỉ bỏ nơi nhận kết quả, lượt trong Editor vẫn chạy: gửi lượt thứ hai lúc đó
thì hai lượt chen nhau, nơi nhận mới có thể nhận phần đuôi của lượt cũ rồi báo xong. Vì vậy trước khi gửi phải chắc không
lượt nào đang chạy, và lượt chậm khác lượt treo: chỉ huỷ khi Editor trả lời mà số test đã xong đứng yên --stall giây.
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
OK, FAIL, AGAIN = 0, 1, 3
BUSY = "busy"        # Editor không trả lời: lệnh khác đang giữ hàng, một test dài, domain reload, hoặc hộp thoại chờ bấm
GONE = "gone"        # CLI không thấy Editor: đã đóng, crash, hoặc vài giây sau domain reload
UNKNOWN = "unknown"  # Test Framework bản khác, test_state.cs không đọc được: không kết luận gì về lượt đang chạy
CODES = {"EDITOR_NOT_RUNNING": GONE, "COMMAND_FAILED": UNKNOWN, "REMOTE_COMMAND_NOT_FOUND": UNKNOWN}
POLL_EVERY = 2       # giây giữa hai lần hỏi đã có kết quả chưa
PROBE_EVERY = 10     # giây giữa hai lần hỏi tiến độ; mỗi lần là một eval trên luồng chính, chen giữa hai test
STOP_WAIT = 60       # giây chờ Editor xác nhận đã dừng lượt vừa huỷ


def first_json(text):
    """Object JSON đầu tiên. CLI in thêm một dòng hint sau JSON nên không json.loads thẳng."""
    try:
        obj, _ = json.JSONDecoder().raw_decode(text[text.index("{"):])
        return obj
    except ValueError:
        return {}


def refusal(obj):
    """Lý do CLI không chạy được lệnh: BUSY, GONE, UNKNOWN."""
    return CODES.get((obj.get("errors") or [{}])[0].get("code"), BUSY)


class Sent:
    """Lượt gửi không chờ. `poll` trả None khi chưa xong, rồi (object kết quả, output thô); object rỗng là lượt đã mất."""
    watched = True

    def __init__(self, editor, reply, raw):
        self.editor, self.refused = editor, None if reply.get("result") == "running" else ({}, raw)

    def poll(self):
        if self.refused:
            return self.refused
        obj, raw = self.editor.ask("test", "status")
        status = obj.get("status")
        if status == "completed":
            return {"Summary": {"Total": obj["summary"]["total"]}, "Results": obj["results"]}, raw
        # malformed: đọc trúng lúc Editor đang ghi file kết quả
        if status in ("running", "malformed") or not status and refusal(obj) == BUSY:
            return None
        return {}, raw


class Waiting:
    """Lượt mà lệnh CLI đứng chờ tới khi xong; `poll` như Sent. Nó giữ hàng lệnh nên không hỏi tiến độ giữa chừng được."""
    watched = False

    def __init__(self, command, limit):
        # Output ra file tạm: kết quả vài trăm test dài hơn bộ đệm của pipe.
        self.file, self.until = tempfile.TemporaryFile(), time.monotonic() + limit
        self.process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=self.file, stderr=subprocess.STDOUT)

    def poll(self):
        if self.process.poll() is None:
            if time.monotonic() < self.until:
                return None
            self.process.kill()
            self.process.wait()
        self.file.seek(0)
        raw = self.file.read().decode("utf8", "replace")
        tests = [json.loads(line) for line in raw.splitlines() if line.startswith('{"fullName"')]
        if not tests:
            return {}, raw
        return {"Summary": {"Total": len(tests)}, "Results": [
            {"FullName": t["fullName"], "Status": t.get("status"), "Message": t.get("message")} for t in tests]}, raw


class Editor:
    """Cửa duy nhất ra Unity CLI, và đồng hồ. Selftest thay `ask`, `wait_for`, `clock`, `sleep` bằng Editor giả."""
    clock = staticmethod(time.monotonic)
    sleep = staticmethod(time.sleep)
    wait_for = staticmethod(Waiting)

    def __init__(self, cli, project):
        # Git Bash đưa đường dẫn không đuôi .exe; which thêm đuôi theo PATHEXT.
        self.base = [shutil.which(cli) or cli, "cmd", "--project-path", project]
        self.rows = False

    def ask(self, *command, limit=10):
        """Chạy một lệnh ngắn, trả (object JSON, output thô). Quá hạn thì object rỗng, refusal() đọc là BUSY."""
        try:
            r = subprocess.run([*self.base, "--result-only", "--timeout", str(limit), *command], stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limit + 20)
        except subprocess.TimeoutExpired:
            return {}, "lệnh %s quá hạn" % " ".join(command[:2])
        raw = r.stdout.decode("utf8", "replace")
        return first_json(raw), raw

    def start(self, kind, name, timeout):
        """Hai kiểu lệnh test. CLI cũ: --filter_type, gửi không chờ. CLI mới (báo `no parameter --filter_type` với kiểu cũ):
        --filter-type, lệnh đứng chờ rồi in mỗi test một dòng."""
        if not self.rows:
            reply, raw = self.ask("test", "run", "--mode", "EditMode", "--filter_type", kind, "--filter", name,  # unity-cli: bản cũ
                                  "--async_tests", "true", limit=60)
            if "no parameter --filter_type" not in raw:
                return Sent(self, reply, raw)
            self.rows = True
        return self.wait_for([*self.base, "--format", "json", "test", "run", "--mode", "editor", "--filter-type", kind,  # unity-cli: ≥1.0
                              "--filter", name, "--timeout", str(timeout)], timeout + 30)

    def run_file(self, name):
        """Chạy một file .cs cạnh script này trong Editor, trả {"success", "result"} hay object lỗi của CLI. com.unity.pipeline
        1.0 bỏ `script eval_file`, thay bằng `script eval --file` và in trần giá trị trả về; bản cũ không nhận `--file`."""
        path = str(HERE / name)
        obj, raw = self.ask("script", "eval", "--file", path)  # unity-cli: ≥1.0
        if "INVALID_COMMAND_ARGS" in raw or "no parameter --file" in raw:
            return self.ask("script", "eval_file", "--file", path)[0]  # unity-cli: bản cũ
        try:
            value, _ = json.JSONDecoder().raw_decode(raw.lstrip())
        except ValueError:
            return obj
        return value if isinstance(value, dict) else {"success": True, "result": value}

    def state(self):
        """(số lượt test đang chạy, số test đã xong của chúng), hoặc BUSY, GONE, UNKNOWN."""
        obj = self.run_file("test_state.cs")
        return tuple(int(n) for n in str(obj["result"]).split()) if obj.get("success") else refusal(obj)

    def cancel(self):
        """Dừng lượt trong Editor, rồi `test cancel` bỏ nơi nhận kết quả của lượt đó."""
        self.run_file("test_cancel.cs")
        self.ask("test", "cancel")


def idle(seen):
    return not isinstance(seen, str) and seen[0] == 0


def wait_idle(editor, label, limit, say):
    """Chờ Editor hết lượt test đang chạy (phiên khác, hoặc lượt trước mất kết nối mà vẫn chạy). Trả mã thoát."""
    began, waited = editor.clock(), False
    while True:
        seen = editor.state()
        spent = editor.clock() - began
        if seen == UNKNOWN or idle(seen):
            if waited:
                say("tests %s: Editor rảnh sau %d s" % (label, spent))
            return OK
        if seen == GONE:
            return AGAIN
        why = "Editor không trả lời (lệnh khác đang chạy, hoặc hộp thoại đang mở)" if seen == BUSY else "Editor đang chạy một lượt test khác"
        if spent >= limit:
            say("tests %s: %s, đã chờ %d s, CHƯA chạy test" % (label, why, spent))
            return FAIL
        if not waited:
            say("tests %s: %s, chờ tối đa %d s" % (label, why, limit))
            waited = True
        editor.sleep(5)


def stop(editor):
    """Huỷ lượt đang chạy, True khi Editor xác nhận không còn lượt nào."""
    editor.cancel()
    until = editor.clock() + STOP_WAIT
    while editor.clock() < until:
        seen = editor.state()
        if seen == UNKNOWN:
            return False
        if idle(seen):
            return True
        editor.sleep(2)
    return False


def run_filter(editor, label, kind, name, timeout, stall, say):
    """(mã thoát, object kết quả khi mã 0). Lý do hỏng in qua `say`."""
    code = wait_idle(editor, label, timeout, say)
    if code != OK:
        return code, None
    began = editor.clock()
    run = editor.start(kind, name, timeout)
    seen, moved, answered, warned, ran, probe_at = None, began, began, False, False, began + PROBE_EVERY
    while True:
        editor.sleep(POLL_EVERY)
        answer, now = run.poll(), editor.clock()
        if answer or run.watched and now - began >= timeout:
            break
        if not run.watched or now < probe_at:
            continue
        last, seen = seen, editor.state()
        now = editor.clock()
        probe_at = now + PROBE_EVERY
        if seen != BUSY:
            answered = now
        elif now - answered >= stall and not warned:
            say("tests %s: Editor không trả lời %d s: một test chạy dài, hoặc hộp thoại đang chờ bấm (scene chưa lưu thì Test Runner hỏi lưu)" % (label, now - answered))
            warned = True
        if seen != last or isinstance(seen, str):
            moved = now
        elif ran and idle(seen):
            say("tests %s: lượt test dừng giữa chừng, không có kết quả" % label)
            return AGAIN, None
        elif now - moved >= stall:
            if stop(editor):
                say("tests %s: lượt treo, đứng ở %d test đã xong suốt %d s; đã huỷ" % (label, seen[1], now - moved))
                return AGAIN, None
            say("tests %s: lượt treo, đứng ở %d test đã xong suốt %d s, và Editor không nhận lệnh huỷ. Khởi động lại Editor rồi chạy lại" % (label, seen[1], now - moved))
            return FAIL, None
        ran = ran or not isinstance(seen, str) and seen[0] > 0

    spent = editor.clock() - began
    result, raw = answer or ({}, "")
    total = (result.get("Summary") or {}).get("Total")
    if total is None and spent >= timeout - 5:
        stopped = stop(editor)
        say("tests %s: chưa xong sau %d s, %s. Không có hộp thoại nào đang mở thì tăng --timeout" % (
            label, spent, "đã huỷ lượt" if stopped else "Editor không xác nhận đã huỷ lượt"))
        return FAIL, None
    if total is None:
        say("tests %s: lượt test mất kết quả sau %d s (%s)" % (label, spent, " ".join(raw.split())[:200] or "không có output"))
        return AGAIN, None
    count = len(result["Results"])
    if count < total:
        say("tests %s: Editor báo xong %d test mà chỉ trả kết quả của %d, bỏ lượt này" % (label, total, count))
        return AGAIN, None
    # Vào Play giữa lượt: Test Runner ném trước khi có cây test, CLI vẫn báo xong với 0 test. Lớp thì 0 test là thật
    # (lớp helper trong file test).
    if kind == "assembly" and total == 0:
        say("tests %s: 0 test chạy — Editor vào Play giữa lượt, hoặc assembly không có test. Dừng Play rồi chạy lại" % label)
        return FAIL, None
    return OK, result


def main():
    ap = argparse.ArgumentParser()
    for name in ("--cli", "--project", "--label", "--out"):
        ap.add_argument(name, required=True)
    ap.add_argument("--timeout", type=int, required=True)
    ap.add_argument("--stall", type=int, required=True)
    ap.add_argument("--assembly")
    ap.add_argument("--class", dest="classes", action="append", default=[])
    args = ap.parse_args()
    filters = [("assembly", args.assembly)] if args.assembly else [("testName", c) for c in args.classes]
    if not filters:
        ap.error("cần --assembly hoặc --class")
    editor, results = Editor(args.cli, args.project), []
    for kind, name in filters:
        code, result = run_filter(editor, args.label, kind, name, args.timeout, args.stall, lambda line: print(line, flush=True))
        if code != OK:
            return code
        results.append(result)
    pathlib.Path(args.out).write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in results), encoding="utf8")
    return OK


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
