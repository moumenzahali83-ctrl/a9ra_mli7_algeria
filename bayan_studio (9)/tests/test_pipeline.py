"""Pipeline tests with LOCAL MOCK Elicit and OpenAI servers. They never call the real services.
Run:  python -m unittest discover tests
"""
import io, json, os, sys, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TMP = tempfile.mkdtemp()
os.environ.update(DB_PATH=TMP + "/t.db", UNI_DIR=TMP + "/u", SECRET_KEY="test", GEN_PER_HOUR="1000",
                  DEMO_DELAY="0", ELICIT_OPTIONAL="", ELICIT_API_KEY="elicit-test", OPENAI_API_KEY="openai-test",
                  OPENAI_MODEL="mock-model", AI_API_URL="", GEMINI_API_KEY="")
calls, mode = [], {}
PAPER = {"title": "Mock paper about the Moon", "authors": ["Ada Test", "Bo Sample"], "year": 2020,
         "venue": "Mock Journal", "doi": "10.0000/mock", "abstract": "Mock abstract.", "urls": []}
ARABIC = "القمر جرم سماوي يدور حول الأرض ويؤثر في المد والجزر بشكل واضح ومنتظم [1]. " * 3


class Mock(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path.endswith("/search/papers"):
            stage = "research"
            result = {"papers": [PAPER], "warnings": []}
        else:
            prompt = body["input"] if "input" in body else body["contents"][0]["parts"][0]["text"]
            if "Copy-edit" in prompt:
                stage, text = "edit", prompt.split("<data>\n", 1)[1].rsplit("\n</data>", 1)[0]
                if mode.get("bad_edit"):
                    text = text.replace("[1]", "")
            elif "You are the reviewer" in prompt:
                stage = "review"
                text = json.dumps({"text": prompt.split("Draft:\n", 1)[1], "notes": ["mock note"]})
            elif "Help the student master" in prompt:
                stage, text = "prepare", '{"verify":["v"],"questions":["q"]}'
            elif "Reply with JSON only" in prompt:
                stage, text = "outline", '{"chapters":[{"title":"فصل","sections":[{"title":"قسم","topics":["موضوع"]}]}]}'
            else:
                stage, text = "draft", ARABIC
            result = {"status": "completed",
                      "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}]}
        if self.path.endswith(":generateContent"):
            result = {"candidates": [{"finishReason": mode.get("finish", "STOP"), "content": {"parts": [
                {"text": "hidden thinking", "thought": True}, {"text": text}]}}]}
        calls.append((stage, self.headers["Authorization"] or self.headers["x-goog-api-key"], body))
        status = mode.get(stage)
        if status == "slow":
            time.sleep(1)
            status = None
        self.send_response(status or 200)
        self.end_headers()
        try:
            self.wfile.write(json.dumps({"error": "mock"} if status else result).encode())
        except BrokenPipeError:
            pass


server = ThreadingHTTPServer(("127.0.0.1", 0), Mock)
threading.Thread(target=server.serve_forever, daemon=True).start()
os.environ["ELICIT_BASE_URL"] = os.environ["OPENAI_BASE_URL"] = os.environ["GEMINI_BASE_URL"] = f"http://127.0.0.1:{server.server_port}"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as A                      # noqa: E402
os.environ["GEMINI_API_KEY"] = ""     # never use a real key from gemini.env in tests
from services import common, elicit, validation  # noqa: E402
A.app.logger.setLevel(60)
common.log.setLevel(60)
common.time = type("NoWait", (), {"sleep": staticmethod(lambda s: None)})  # no waiting between retries


class Pipeline(unittest.TestCase):
    def setUp(self):
        calls.clear()
        mode.clear()
        os.environ.update(ELICIT_API_KEY="elicit-test", ELICIT_OPTIONAL="")
        self.c = self.user(f"u{time.time_ns()}")

    def user(self, name):
        client = A.app.test_client()
        self.post(client, "/register", username=name, name=name, password="password1")
        return client

    def post(self, client, url, **data):
        client.get("/login")
        with client.session_transaction() as s:
            data["csrf"] = s["csrf"]
        return client.post(url, data=data, follow_redirects=True)

    def make(self, **extra):
        spec = dict(member=["A"], subject="s", teacher="t", wilaya="16", institution="other",
                    institution_other="x", title="القمر", field="فلك", citation="apa", kind="report",
                    lang="ar", chapters="1", sections="1", subsections="1", pages="3")
        spec.update(extra)
        pid = int(self.post(self.c, "/new", **spec).request.path.split("/")[-1])
        return pid, self.wait(pid)

    def wait(self, pid):
        for _ in range(300):
            state = self.c.get(f"/project/{pid}/status").json
            if state["status"] != "generating":
                return state
            time.sleep(.05)
        self.fail("job did not finish")

    def error(self, pid):
        return A.q("SELECT error FROM projects WHERE id=?", (pid,), one=True)["error"]

    def test_success_order_versions_exports(self):
        pid, state = self.make()
        self.assertEqual((state["status"], state["phase"]), ("ready", "completed"))
        order = [c[0] for c in calls]
        self.assertEqual(order[0], "research")
        self.assertLess(max(i for i, s in enumerate(order) if s == "draft"), order.index("review"))
        self.assertLess(max(i for i, s in enumerate(order) if s == "review"), order.index("edit"))
        self.assertEqual(order[-1], "prepare")
        self.assertEqual(calls[0][1], "Bearer elicit-test")
        self.assertEqual(calls[0][2]["query"], "القمر (فلك)")   # no names or institution sent
        self.assertFalse(calls[1][2]["store"])
        names = {r["name"] for r in A.q("SELECT name FROM versions WHERE project_id=?", (pid,))}
        self.assertEqual(names, {"research", "draft", "reviewed", "final"})
        for name in names:
            self.assertEqual(self.c.get(f"/project/{pid}/version/{name}").status_code, 200)
        page = self.c.get(f"/project/{pid}").text
        self.assertIn("(Test, 2020)", page)
        self.assertIn("https://doi.org/10.0000/mock", page)
        from docx import Document
        text = "\n".join(p.text for p in Document(io.BytesIO(self.c.get(f"/project/{pid}/word").data)).paragraphs)
        self.assertIn("Ada Test, Bo Sample (2020).", text)
        self.assertIn("Elicit, OpenAI mock-model", text)

    def test_missing_elicit_key_fails_loudly(self):
        os.environ["ELICIT_API_KEY"] = ""
        pid, state = self.make()
        self.assertEqual(state["status"], "failed")
        self.assertEqual(self.error(pid), "elicit:missing_key")
        self.assertEqual(calls, [])
        os.environ["ELICIT_OPTIONAL"] = "1"
        self.post(self.c, f"/project/{pid}/retry")
        self.assertEqual(self.wait(pid)["status"], "ready")
        self.assertIn("research_skipped", A.q("SELECT data FROM projects WHERE id=?", (pid,), one=True)["data"])

    def test_invalid_key_rate_limit_and_server_error(self):
        for stage, status, code in [("research", 401, "elicit:bad_key"), ("research", 429, "elicit:rate_limited"),
                                    ("outline", 401, "openai:bad_key"), ("draft", 500, "openai:server_error"),
                                    ("edit", 429, "openai:rate_limited")]:
            mode.clear()
            calls.clear()
            mode[stage] = status
            pid, state = self.make()
            self.assertEqual((state["status"], self.error(pid)), ("failed", code))
            if stage == "research" and status == 429:
                self.assertEqual(len(calls), 1)      # Elicit blocks for 5 minutes: no hammering

    def test_timeout(self):
        mode["research"] = "slow"
        with self.assertRaises(common.ServiceError) as ctx:
            common.post_json("elicit", os.environ["ELICIT_BASE_URL"] + "/search/papers", "k",
                             {"query": "q"}, timeout=.2, attempts=1)
        self.assertEqual(ctx.exception.code, "timeout")

    def test_retry_keeps_finished_work(self):
        mode["review"] = 500
        pid, state = self.make()
        self.assertEqual(state["status"], "failed")
        mode.clear()
        calls.clear()
        self.post(self.c, f"/project/{pid}/retry")
        self.assertEqual(self.wait(pid)["status"], "ready")
        self.assertFalse({"research", "outline", "draft"} & {c[0] for c in calls})

    def test_bad_edit_is_rejected_and_flagged(self):
        mode["bad_edit"] = True
        pid, state = self.make()
        data = json.loads(A.q("SELECT data FROM projects WHERE id=?", (pid,), one=True)["data"])
        self.assertIn("[1]", data["intro"]["text"])       # reviewed text kept
        self.assertIn("edit_rejected", {w["issue"] for w in data["warnings"]})
        self.assertIn("badge failed", self.c.get(f"/project/{pid}").text)

    def test_regenerate_section(self):
        pid, _ = self.make()
        calls.clear()
        self.post(self.c, f"/project/{pid}/part/0-0-0", action="regen")
        self.assertEqual([c[0] for c in calls], ["draft", "review", "edit"])

    def test_other_users_are_locked_out(self):
        pid, _ = self.make()
        other = self.user(f"o{time.time_ns()}")
        for url in ["", "/status", "/word", "/version/final"]:
            self.assertEqual(other.get(f"/project/{pid}{url}").status_code, 404)
        self.assertEqual(self.post(other, f"/project/{pid}/part/intro", action="regen").status_code, 404)

    def test_old_database_is_migrated(self):
        import sqlite3
        path, original = TMP + "/old.db", A.DB_PATH
        con = sqlite3.connect(path)
        con.executescript("CREATE TABLE projects(id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, spec TEXT,"
                          "data TEXT, status TEXT, progress INTEGER, updated TEXT);"
                          "INSERT INTO projects(title,status) VALUES('keep me','ready');")
        con.close()
        A.DB_PATH = path
        try:
            A.init_db()
            A.init_db()
            row = A.q("SELECT * FROM projects", one=True)
            self.assertEqual((row["title"], row["phase"]), ("keep me", None))
        finally:
            A.DB_PATH = original

    def test_gemini_pipeline(self):
        os.environ["GEMINI_API_KEY"] = "gemini-test"
        try:
            pid, state = self.make()
            self.assertEqual(state["status"], "ready")
            writing = [c for c in calls if c[0] != "research"]
            self.assertTrue(writing and all(c[1] == "gemini-test" and "contents" in c[2] for c in writing))
            page = self.c.get(f"/project/{pid}").text
            self.assertIn("Google Gemini gemini-3.8-flash", page)
            self.assertNotIn("hidden thinking", page)
            mode["finish"] = "MAX_TOKENS"
            pid, state = self.make()
            self.assertEqual(self.error(pid), "gemini:incomplete")
            mode.clear()
            mode["outline"] = 403
            pid, state = self.make()
            self.assertEqual(self.error(pid), "gemini:not_allowed")
        finally:
            os.environ["GEMINI_API_KEY"] = ""

    def test_validation(self):
        base = "The results of the study are shown in this table and are used for the report [1]. " * 3 + "In 2020."
        check = lambda after, **k: validation.check(base, after, "en", 1, **k)
        self.assertEqual(check(base, strict=True), [])
        self.assertIn("empty", check(" "))
        self.assertIn("citations_lost", check(base.replace("[1]", "")))
        self.assertIn("unknown_citation", check(base + " [7]"))
        self.assertIn("length", check("Too short [1]."))
        self.assertIn("language", check(ARABIC))
        self.assertIn("numbers_changed", check(base.replace("2020", "2021"), strict=True))


if __name__ == "__main__":
    unittest.main()
