# support-docs-assistant

A support chatbot that answers only from a public help center and cites its articles. A daily job turns every article into clean Markdown and syncs only the changes into a Gemini File Search store; a Next.js chat answers from that store.

![Assistant answering "How do I add a YouTube video?" with an Article URL citation](docs/screenshot.jpg)

**Daily job logs:** [last run result](runs/last_run.json) · [last run log](runs/last_run.log) · [workflow runs](../../actions/workflows/daily-sync.yml)

## Setup

- Python 3.12, Docker, Node 20+ with pnpm, and a [Gemini API key](https://aistudio.google.com/apikey).
- `cp sync/.env.sample .env` and fill in `API_KEY`. Leave `FILE_SEARCH_STORE` empty on the first run; the job creates the store and prints its name.
- `cp web/.env.local.example web/.env.local` with the same `API_KEY` and the printed `FILE_SEARCH_STORE`.

## Run locally

```bash
# sync job (scrape → Markdown → delta upload), once
cd sync && python -m venv .venv && .venv/bin/pip install -r requirements.txt
set -a && . ../.env && set +a && .venv/bin/python main.py

# same job in Docker: runs once, exits 0
docker build -t support-docs-sync sync/
docker run -e API_KEY=... -e FILE_SEARCH_STORE=... support-docs-sync main.py

# chat UI at http://localhost:3000
cd web && pnpm install && pnpm dev

# tests
cd sync && .venv/bin/pytest      # converter + delta sync (offline)
cd web && pnpm test              # citation builder + error messages
```

## How it works

- **Scrape:** all ~400 published articles come from the help center's public Zendesk API, which returns only article bodies, so there is no nav or ads to strip.
- **Convert** (`sync/docsync/convert.py`): BeautifulSoup cleanup, then markdownify. Headings, lists and code blocks are kept; NOTE/TIP boxes become blockquotes, videos become links, and links between articles become canonical URLs, while `#anchor` links stay. Each file is `<id>-<slug>.md` and starts with its title and an `Article URL:` line.
- **Vector store and chunking:** a Gemini File Search store, uploaded through the API (`sync/docsync/store.py`), chunked at 300 words with 40 words of overlap. Most how-to sections fit in one chunk, so a procedure stays together. The API doesn't report chunk counts, so the log shows an estimate from the same rule (`chunks_embedded≈`).
- **Delta** (`sync/docsync/sync.py`): each stored document carries its article id, URL and the SHA-256 of its Markdown, so the store itself is the state. New or changed articles are uploaded, removed ones are deleted, the rest are skipped, and the log reports added / updated / skipped / removed / failed. A run that scrapes less than half the store stops, so an outage can't wipe it.
- **Chat** (`web/`): the Vercel AI SDK with Gemini's File Search tool and the required system prompt. Citations come from the URLs of the chunks actually retrieved (at most 3), so they always point at real articles.
- **Why not AI Studio:** File Search isn't available in AI Studio's UI, so the assistant is configured in code and the screenshot shows this app.

## Daily job

`.github/workflows/daily-sync.yml` builds the `sync/` image and runs it daily at 02:00 UTC (and on demand) with the `GEMINI_API_KEY` secret as `API_KEY`, then commits `runs/last_run.json` and `runs/last_run.log`. **Why GitHub Actions:** it runs the same Docker image on a schedule for free, and anyone can read each run's result in the repo without logging in. Moving to Cloud Run Jobs, Render or Railway would change only the scheduler, not the image or `main.py`.
