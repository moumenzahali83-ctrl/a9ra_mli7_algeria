"""Central orchestrator: research -> draft -> review -> language edit -> preparation.

Runs in a background thread. Everything is saved as it goes, so a retry only does what is missing.
`env` is the web application module (database helpers and prompt functions).
"""
import json
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from . import elicit, gemini, openai_api, validation
from .common import ServiceError

log = logging.getLogger("services")


class Deleted(Exception):
    pass


def save_version(env, pid, name, content, provider):
    """Versions are written once and never overwritten."""
    env.q("INSERT OR IGNORE INTO versions(project_id,name,content,provider,created) VALUES(?,?,?,?,?)",
          (pid, name, json.dumps(content, ensure_ascii=False), provider, env.now()))


def run(env, pid):
    row = env.q("SELECT * FROM projects WHERE id=?", (pid,), one=True)
    if not row:
        return
    spec, data = json.loads(row["spec"]), json.loads(row["data"])
    data.setdefault("warnings", [])
    engine = ("mock" if env.DEMO else
              f"gemini:{gemini.model()}" if gemini.key() else
              f"openai:{openai_api.model()}" if openai_api.key() else f"custom:{env.AI_MODEL or 'AI'}")

    def save(stage, phase, progress, status="generating"):
        data["stage"] = stage
        # phase first: anyone who sees the final status must also see the final phase
        env.q("UPDATE projects SET phase=?, provider=?, error=NULL, completed=? WHERE id=?",
              (phase, engine, env.now() if status == "ready" else None, pid))
        if not env.save_project(pid, data, status, progress):
            raise Deleted

    def warn(part, issues):
        data["warnings"] += [{"part": part, "issue": i} for i in issues
                             if {"part": part, "issue": i} not in data["warnings"]]

    def parallel(stage, phase, start, span, items, finished, work, apply):
        todo = [item for item in items if not finished(item[2])]
        done = len(items) - len(todo)
        save(stage, phase, start + span * done // max(len(items), 1))
        pool = ThreadPoolExecutor(max_workers=3)
        try:
            jobs = {pool.submit(work, path, node): (part, node) for part, path, node in todo}
            for job in as_completed(jobs):
                apply(*jobs[job], job.result())
                done += 1
                save(stage, phase, start + span * done // len(items))
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    try:
        # ── stage 1: research (Elicit), then the first draft ──
        if "research" not in data:
            save(1, "researching", 2)
            research = {"status": "done", "papers": []}
            if spec["kind"] == "story":
                research["status"] = "not_needed"
            elif elicit.key():
                research["papers"] = elicit.search(spec["title"], spec.get("field", ""))
                if not research["papers"]:
                    warn("research", ["no_sources"])
            elif env.DEMO:
                research["status"] = "mock"
            elif env.elicit_optional():
                research["status"] = "skipped"
                warn("research", ["research_skipped"])
            else:
                raise ServiceError("elicit", "missing_key")
            data["research"], data["sources"] = research["status"], research["papers"]
            save_version(env, pid, "research", research,
                         "elicit" if research["status"] == "done" else research["status"])
            save(1, "research_done", 8)

        if not data.get("chapters"):
            data.update(env.make_outline(spec))
        parts = list(env.leaves(data))
        words = max(40, spec["pages"] * env.WORDS_PER_PAGE // len(parts))
        outline = env.outline_text(data)
        sources = data.get("sources", [])
        notes = env.source_notes(sources)

        def draft(path, node, context=""):
            return env.write_part(spec, path, words, outline, notes + context)

        def keep_draft(part, node, text):
            if not str(text).strip():
                raise ServiceError("writer", "empty")
            node["text"] = text
            if any(n > len(sources) or n < 1 for n in validation.citations(text)):
                warn(part, ["unknown_citation"])

        body = [p for p in parts if p[0] not in ("intro", "end")]
        edges = [p for p in parts if p[0] in ("intro", "end")]
        parallel(1, "researching", 10, 30, body, lambda n: n["text"], draft, keep_draft)
        if edges:
            summary = "\nWhat the chapters say:\n" + "\n".join(n["text"][:500] for *_, n in body)[:12000]
            parallel(1, "researching", 40, 6, edges, lambda n: n["text"],
                     lambda path, node: draft(path, node, summary), keep_draft)
        save_version(env, pid, "draft", env.snapshot(data), engine)

        # ── stage 2: academic review ──
        overview = "\n".join(f"{p[1][-1]}: {p[2]['text'][:300]}" for p in parts)[:9000]

        def review(path, node):
            return env.review_part(spec, path, node["text"], words, outline + "\n\nSummary of all parts:\n" + overview)

        def apply_review(part, node, result):
            text, change_notes, reviewed = result
            issues = validation.check(node["text"], text, spec["lang"], len(sources)) if reviewed and not env.DEMO else []
            blocking = set(issues) & {"empty", "malformed", "unknown_citation", "language", "length"}
            if blocking or not reviewed:
                reviewed = False
                warn(part, sorted(blocking) or ["not_reviewed"])
            else:
                node["text"] = text
                warn(part, issues)
            node["notes"], node["reviewed"] = change_notes, reviewed

        parallel(2, "correcting", 46, 28, parts, lambda n: "reviewed" in n, review, apply_review)
        save_version(env, pid, "reviewed", env.snapshot(data), engine)
        save(2, "correction_done", 75)

        # ── stage 3: language and readability, then the student's checklist ──
        def edit(path, node):
            return env.edit_part(spec, path, node["text"])

        def apply_edit(part, node, text):
            issues = [] if env.DEMO else validation.check(node["text"], text, spec["lang"], len(sources), strict=True)
            if issues:
                warn(part, ["edit_rejected"] + issues)  # the reviewed text is kept
            else:
                node["text"] = text
            node["edited"] = True

        parallel(3, "editing", 76, 18, parts, lambda n: n.get("edited"), edit, apply_edit)
        if any(not node["text"].strip() for *_, node in parts):
            raise ServiceError("validation", "missing_part")
        if "prep" not in data:
            data["prep"] = env.prepare(spec, data)
        data["ai_date"] = datetime.now().strftime("%Y-%m-%d")
        data["ai_tools"] = ", ".join((["Elicit"] if data.get("research") == "done" else []) +
                                     [engine.replace("gemini:", "Google Gemini ").replace("openai:", "OpenAI ").replace("custom:", "")])
        save_version(env, pid, "final", env.snapshot(data), engine)
        save(3, "completed", 100, "ready")
    except Deleted:
        pass
    except Exception as error:
        code = f"{error.service}:{error.code}" if isinstance(error, ServiceError) else "internal:error"
        # the type and code only: no prompts, documents or keys in the log
        log.error("project %s failed: %s (%s)", pid, code, type(error).__name__)
        env.q("UPDATE projects SET status='failed', phase='failed', error=? WHERE id=?", (code, pid))
