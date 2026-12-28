"""Kiểm run_editmode.py đứng cạnh file này bằng một Editor giả chạy theo đồng hồ giả: không chờ thật, không chạm Editor.

    python -X utf8 -I run_editmode_test.py

Editor giả giữ đúng tính chất quyết định của Editor thật: lệnh chạy lần lượt, lệnh trước chưa xong thì lệnh sau hết hạn.
"""
import importlib.util
import json
import pathlib
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("run_editmode", HERE / "run_editmode.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

TIMEOUT, STALL = 600, 60
REFUSED = "error: no parameter --filter_type"


def tests(count, total=None):
    return {"Summary": {"Total": count if total is None else total},
            "Results": [{"FullName": "N.A.T%d" % i, "Status": "Passed"} for i in range(count)]}


def error(code):
    return {"success": False, "errors": [{"code": code}]}


class Job:
    """Một lượt trong Editor giả: mỗi giây xong một test, kẹt ở `stuck` test, hết sau `length` giây (None: không hết).
    `begins`: có thật sự bắt đầu không."""

    def __init__(self, length, stuck=None, begins=True):
        self.length, self.stuck, self.begins, self.begin, self.cancelled = length, stuck, begins, 0, False

    def active(self, now):
        return self.begins and not self.cancelled and (self.length is None or now < self.begin + self.length)

    def finished_tests(self, now):
        return min(int(now - self.begin), 10 ** 6 if self.stuck is None else self.stuck)


class Editor(R.Editor):
    """answer: kết quả khi `job` hết (None: không bao giờ có kết quả) · status: câu `test status` trả thay kết quả ·
    held: lệnh của phiên khác giữ hàng tới giây này · deaf: sau khi nhận lượt test thì không trả lời ngần ấy giây ·
    reads: Test Framework đọc được trạng thái · obeys: nhận lệnh huỷ · new: CLI kiểu mới."""

    def __init__(self, answer, job, other=None, status=None, held=0, deaf=0, gone=False, reads=True, obeys=True, new=False):
        self.now, self.rows, self.base = 0, False, ["unity"]
        self.answer, self.job, self.jobs, self.status = answer, job, [other] if other else [], status
        self.held, self.deaf, self.gone, self.reads, self.obeys, self.new = held, deaf, gone, reads, obeys, new
        self.started, self.cancels, self.dropped, self.torn = [], 0, False, True

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

    def ask(self, *command, limit=10):
        obj = self.serve(command, limit)
        return (obj, json.dumps(obj)) if isinstance(obj, dict) else ({}, obj)

    def serve(self, command, limit):
        if self.gone:
            return error("EDITOR_NOT_RUNNING")
        if self.held > self.now + limit:
            self.now += limit
            return error("EDITOR_TIMEOUT")
        self.now = max(self.now + 1, self.held)
        line = " ".join(command)
        if line.startswith("test run"):
            if self.new:
                return REFUSED
            self.begin()
            if "--async_tests true" in line:
                self.held = self.now + self.deaf
                return {"success": True, "result": "running"}
            self.held = self.now + min(self.job.length or 10 ** 6, limit)
            return dict(self.answer or {}, success=True)
        if line == "test status":
            return self.report()
        if line == "test cancel":
            self.dropped = True
            return {"status": "cancelled"}
        # gói cũ chỉ có `script eval_file`, trả object; gói 1.0 chỉ có `script eval --file`, in trần giá trị
        if line.startswith("script eval_file" if self.new else "script eval --file"):
            return error("REMOTE_COMMAND_NOT_FOUND" if self.new else "INVALID_COMMAND_ARGS")
        if not self.reads:
            return error("COMMAND_FAILED")
        if line.endswith("test_cancel.cs"):
            self.cancels += 1
            for job in self.jobs:
                job.cancelled = job.cancelled or self.obeys
            value = 1
        else:
            active = [j for j in self.jobs if j.active(self.now)]
            value = "%d %d" % (len(active), sum(j.finished_tests(self.now) for j in active))
        return json.dumps(value) if self.new else {"success": True, "result": value}

    def begin(self):
        self.started.append(self.now)
        self.job.begin = self.now
        self.jobs.append(self.job)

    def report(self):
        if self.job.length is None or self.job.active(self.now) or not (self.answer or self.status):
            return {"status": "running"}
        if self.torn:
            self.torn = False
            return {"status": "malformed", "raw": ""}
        return self.status or {"status": "completed", "summary": {"total": self.answer["Summary"]["Total"]}, "results": self.answer["Results"]}

    def wait_for(self, command, limit):
        """Lệnh kiểu mới: đứng chờ, giữ hàng lệnh tới khi lượt hết hoặc tới hạn của nó."""
        self.begin()
        editor, ends, timeout = self, self.now + (self.job.length or 10 ** 6), int(command[-1])
        self.held = min(ends, self.now + timeout)

        class Command:
            watched, until = False, self.held

            def poll(self):
                return None if editor.now < self.until else (editor.answer, "") if ends <= self.until else ({}, "timed out")
        return Command()


# tên: (Editor giả, loại lọc, mã, số lần gửi, số lần huỷ, các đoạn chữ phải in, giây tối đa)
CASES = {
    "lượt thường": (Editor(tests(40), Job(23)), "assembly", 0, 1, 0, [], 40),
    "chậm mà còn tiến thì chờ, không huỷ": (Editor(tests(400), Job(400)), "assembly", 0, 1, 0, [], 420),
    "treo thì huỷ thật rồi cho gửi lại": (Editor(None, Job(None, stuck=12)), "assembly", 3, 1, 1, ["treo", "12 test", "đã huỷ"], 120),
    "gửi xong Editor không bắt đầu lượt nào": (Editor(None, Job(None, begins=False)), "assembly", 3, 1, 1, ["treo", "0 test"], 120),
    "treo mà Editor không nhận lệnh huỷ": (Editor(None, Job(None, stuck=12), obeys=False), "assembly", 1, 1, 1, ["không nhận lệnh huỷ"], 220),
    "lượt biến mất giữa chừng": (Editor(None, Job(35)), "assembly", 3, 1, 0, ["dừng giữa chừng"], 80),
    "một test dài làm Editor im lặng": (Editor(tests(5), Job(200), deaf=190), "assembly", 0, 1, 0, ["không trả lời"], 220),
    "Test Framework lạ: không đoán lượt treo": (Editor(tests(5), Job(400, stuck=1), reads=False), "assembly", 0, 1, 0, [], 420),
    "đang có lượt khác thì chờ nó hết": (Editor(tests(40), Job(23), other=Job(90)), "assembly", 0, 1, 0, ["lượt test khác", "rảnh sau"], 130),
    "lệnh của phiên khác giữ hàng": (Editor(tests(40), Job(23), held=90), "assembly", 0, 1, 0, ["lệnh khác đang chạy", "rảnh sau"], 130),
    "lượt khác không bao giờ hết": (Editor(tests(40), Job(23), other=Job(None)), "assembly", 1, 0, 0, ["CHƯA chạy test"], 620),
    "Editor đã đóng": (Editor(tests(40), Job(23), gone=True), "assembly", 3, 0, 0, [], 5),
    "kết quả thiếu test không được coi là xong": (Editor(tests(92, 430), Job(23)), "assembly", 3, 1, 0, ["430", "92"], 40),
    "Editor báo lượt hỏng": (Editor(None, Job(23), status={"status": "error", "message": "did not complete"}), "assembly", 3, 1, 0, ["did not complete"], 40),
    "quá hạn thì huỷ lượt còn chạy": (Editor(None, Job(None)), "assembly", 1, 1, 1, ["chưa xong", "đã huỷ"], 640),
    "0 test ở cả assembly là hỏng": (Editor(tests(0), Job(1)), "assembly", 1, 1, 0, ["0 test"], 20),
    "0 test ở một lớp là thật": (Editor(tests(0), Job(1)), "testName", 0, 1, 0, [], 20),
    "CLI đổi kiểu lệnh": (Editor(tests(3), Job(23), new=True), "assembly", 0, 1, 0, [], 40),
    "CLI kiểu mới quá hạn": (Editor(None, Job(None), new=True), "assembly", 1, 1, 1, ["chưa xong", "đã huỷ"], 640),
}


def simulated():
    for name, (editor, kind, code, starts, cancels, words, limit) in CASES.items():
        said = []
        try:
            got, result = R.run_filter(editor, "Asm", kind, "Asm", TIMEOUT, STALL, said.append)
        except Exception as e:
            yield name, False, "ném %r" % e
            continue
        text = "\n".join(said)
        good = (got, len(editor.started), editor.cancels) == (code, starts, cancels) and all(w in text for w in words) \
            and bool(said) == bool(words) and editor.now <= limit and result == (editor.answer if code == 0 else None) \
            and editor.dropped == (cancels > 0)
        yield name, good, "mã %d, gửi %d, huỷ %d, %d s · %s" % (got, len(editor.started), editor.cancels, editor.now, text or "không in gì")
    for name in ("đang có lượt khác thì chờ nó hết", "lệnh của phiên khác giữ hàng"):
        first = CASES[name][0].started[:1]
        yield name + ": không gửi trước lúc đó", bool(first) and first[0] >= 90, "gửi ở giây %s" % first


def real_process():
    """Phần chạm tiến trình thật: đọc output, bỏ tiến trình quá hạn, đổi kiểu dòng của CLI mới."""
    def ask(code, limit=10):
        editor = R.Editor(sys.executable, "p")
        editor.base = [sys.executable, "-X", "utf8", "-I", "-c", code]
        return editor.ask("test", "status", limit=limit)[0], editor

    def wait(code, limit=30):
        run = R.Waiting([sys.executable, "-I", "-c", code], limit)
        while (answer := run.poll()) is None:
            time.sleep(0.1)
        return answer[0], run

    long, _ = ask("import json; print(json.dumps({'results': ['x' * 300000]})); print('hint {plugin}')")
    yield "output 300 KB kèm dòng hint", len((long.get("results") or [""])[0]) == 300000, "%d ký tự" % len(str(long))
    try:
        late = R.refusal(ask("import time; time.sleep(20)", limit=-19)[0])
    except Exception as e:
        late = "ném %s" % type(e).__name__
    yield "lệnh ngắn không tự thoát thì là bận", late == R.BUSY, late
    rows, _ = wait("import json; [print(json.dumps({'fullName': n, 'status': s}, separators=(',', ':'))) for n, s in (('N.A', 'Passed'), ('N.B', 'Failed'))]")
    want = {"Summary": {"Total": 2}, "Results": [{"FullName": "N.A", "Status": "Passed", "Message": None}, {"FullName": "N.B", "Status": "Failed", "Message": None}]}
    yield "mỗi test một dòng đổi về một object", rows == want, str(rows)
    began = time.monotonic()
    late, run = wait("import time; time.sleep(20)", limit=1)
    yield "lệnh đứng chờ không tự thoát thì bỏ", late == {} and run.process.returncode is not None and time.monotonic() - began < 15, "%.0f s" % (time.monotonic() - began)
    answers = {'{"success": true, "result": "1 37"}': (1, 37), '{"success": false, "errors": [{"code": "COMMAND_FAILED"}]}': R.UNKNOWN,
               '{"success": false, "errors": [{"code": "EDITOR_NOT_RUNNING"}]}': R.GONE, '{"success": false, "errors": [{"code": "EDITOR_TIMEOUT"}]}': R.BUSY,
               "không phải JSON": R.BUSY}
    for text, state in answers.items():
        _, editor = ask("print(%r)" % text)
        got = editor.state()
        yield "trạng thái từ %s" % text[:70], got == state, str(got)


def several_classes():
    """Hai lớp trong một lần gọi: mỗi lớp một lượt, đủ cả hai mới có --out."""
    for name, answer, code, lines in (("hai lớp gộp vào một file", tests(3), 0, 2), ("một lớp thiếu kết quả thì không ghi file", tests(3, 9), 3, None)):
        editor = Editor(answer, Job(23))
        with tempfile.TemporaryDirectory(prefix="run_editmode_") as temp:
            out = pathlib.Path(temp) / "out.json"
            real, R.Editor = R.Editor, lambda cli, project: editor
            sys.argv = ["x", "--cli", "u", "--project", "p", "--label", "Asm", "--timeout", "600", "--stall", "60", "--out", str(out), "--class", "A", "--class", "B"]
            try:
                got = R.main()
            finally:
                R.Editor = real
            written = [json.loads(line) for line in out.read_text(encoding="utf8").splitlines()] if out.exists() else None
        yield name, got == code and written == (None if lines is None else [answer] * lines), "mã %d, %s lượt trong file" % (got, written and len(written))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    red = count = 0
    for name, good, detail in [*simulated(), *real_process(), *several_classes()]:
        count += 1
        red += not good
        print("%s %s: %s" % ("ok  " if good else "FAIL", name, detail.replace("\n", " | ")))
    print("selftest: " + ("đỏ %d" % red if red else "xanh (%d phép kiểm)" % count))
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
