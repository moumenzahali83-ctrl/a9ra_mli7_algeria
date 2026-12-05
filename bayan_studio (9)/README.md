# إقرى مليح - academic project builder

## 1. Architecture
- Backend: Python 3.10+, Flask, one process, background threads (`app.py`)
- Frontend: server-rendered Jinja templates, CSS and plain JavaScript (`app.py`, `static/`)
- Database: SQLite (`studio.db`); accounts with hashed passwords, sessions, CSRF protection
- AI pipeline: `services/` (pipeline, elicit, openai_api, validation, citations)

## 2. The pipeline
| Stage | Service | What happens | Saved version |
|---|---|---|---|
| Research | Elicit `POST /search/papers` | Real paper records for the topic and field | research |
| Draft | OpenAI Responses API | Writes from the abstracts, cites only [n] from that list | draft |
| Review | OpenAI | Corrects, flags unsupported claims; checked before it is accepted | reviewed |
| Language and readability | OpenAI | Copy-edit only; rejected if citations or numbers change | final |
| Preparation | OpenAI | Claims to verify and likely teacher questions | - |

Statuses: pending, researching, research_done, correcting, correction_done, editing, completed, failed.
A failed project can be continued; finished steps are not repeated.

## 3. Status of each service
- **Elicit: implemented, tested only against a local mock.** Needs a Pro plan or higher. It does not write
  projects, so OpenAI writes the draft from its sources. Only title and field are sent (their terms forbid
  personal data). Limit 100 requests/minute; a 429 blocks for 5 minutes. Read https://elicit.com/operations/api-terms
- **OpenAI: implemented, tested only against a local mock.** Paid API key and a model name required.
  Requests use `store: false`. Check OpenAI's terms and age rules before minors use it.
- **Undetectable AI: not integrated, by decision.** Its purpose is getting AI text past detectors.
  Stage 3 is a disclosed language edit by OpenAI instead.

## Google Gemini
Put GEMINI_API_KEY in `gemini.env` (or `.env`), then run `check_gemini.bat` (or `python check_gemini.py`).
When set, Gemini does the draft, review, language edit and preparation instead of OpenAI.
Implemented and tested against a local mock only. Google's terms require users to be 18 or older and
forbid services aimed at, or likely used by, under-18s: https://ai.google.dev/gemini-api/terms
On the free tier Google may use and human-review what is sent. Do not send personal data.

## 4. Configuration
Copy `.env.example` to `.env` and fill it in. `.env` is not part of updates; never upload it.
Without OPENAI_API_KEY (or the older AI_API_URL) the site runs in mock mode. Mock mode never invents references.
The older AI_API_URL / AI_API_KEY / AI_MODEL settings still work for writing when no OpenAI key is set.
Other settings: SECRET_KEY, HTTPS=1, HOST, PORT, DB_PATH, UNI_DIR, APP_NAME, TEACHER_CODE.

## 5. Run
Windows: double-click `start.bat`. Otherwise:

    pip install -r requirements.txt
    python app.py          # http://127.0.0.1:5000

## 6. Test
    python -m unittest discover tests     # local mocks only, no keys or cost

Then a real check with keys: create a one-chapter project, open several sources, compare them with the
sentences citing them, download Word and PDF, and look at the usage pages of both providers.

## 7. Database changes
New table `versions` (one row per project and stage, never overwritten). New columns on `projects`:
phase, error, provider, created, completed. Added automatically at start; back up studio.db first.

## 8. Limits
- "Found by Elicit" means the record exists there, not that it supports the claim. Students must check.
- Citation styles are simplified. Automatic checks cannot judge whether content is true.
- No password reset, no separate content moderation, one server process only.
- PDF export is the browser's Print to PDF.
- methodology.py is not an official ministry text.

## University logos and templates
None included. Set TEACHER_CODE, open /teacher, then "University templates". Stored in `universities/`.

## Fonts
Cinzel loads from Google Fonts. Put a licensed `AH-Moharram-Bold.ttf` in `static/fonts/`.

## College formats and Gemini
Set TEACHER_CODE (in `.env` or `gemini.env`), open /teacher, then "University templates". Each institution has its own
logo, header, footer, colours, font, size, line spacing, margins, citation style and written rules. Gemini receives the
rules and citation style while writing, reviewing and editing. "Read with Gemini" proposes values from an official guide
(PDF, DOCX, TXT or pasted text); nothing is saved until you press Save. Templates are per institution, not per faculty.

## Reviews
The Reviews page holds one 1-5 star rating per account and any number of comments. Authors can delete their comments;
a signed-in teacher can delete any.
