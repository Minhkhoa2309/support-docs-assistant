# support-docs-assistant

A support chatbot that answers only from a public help center and cites its articles.
A daily job scrapes every article to clean Markdown and syncs only the changes into a Gemini File Search store; a Next.js chat answers from that store.

![Assistant answering "How do I add a YouTube video?" with an Article URL citation](docs/screenshot.jpg)

**Daily job logs:** [last run result](runs/last_run.json) · [last run log](runs/last_run.log) · [workflow runs](../../actions/workflows/daily-sync.yml)

## Setup

- Python 3.12 (dependencies pinned in `sync/requirements.txt`), Docker, Node 20+ with pnpm, and a [Gemini API key](https://aistudio.google.com/apikey).
- `cp sync/.env.sample .env` and fill in `API_KEY`. Leave `FILE_SEARCH_STORE` empty on the first run; the job creates the store `support-docs-articles` and prints its name.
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

- **Vector store:** Gemini File Search, Gemini's managed vector store (the "Gemini equivalent" the brief allows). `sync/docsync/store.py` uploads each article through the API; Gemini chunks (300/40), embeds and indexes it, and the chat retrieves the top 5 chunks by similarity.
- **Scrape:** all ~400 published articles come from the help center's public Zendesk API, which returns only article bodies, so there is no nav or ads to strip.
- **Convert** (`sync/docsync/convert.py`): BeautifulSoup cleanup, then markdownify.
  - Styling is stripped, NOTE/TIP tables become blockquotes, embedded videos become links, and code becomes fenced blocks.
  - In-page `#anchor` links are kept. Links between articles become canonical article URLs.
  - Each file is `<id>-<slug>.md` and starts with its title and an `Article URL:` line.
- **Delta** (`sync/docsync/sync.py`): each stored document carries `article_id`, `url` and the SHA-256 of its Markdown as metadata, so the store itself is the state.
  - Each run uploads new or changed articles (new version first, then the old one is deleted), deletes removed ones, and skips the rest.
  - It logs `added / updated / skipped / removed / failed`, files embedded and chunks embedded.
  - It refuses to run if a scrape returns less than half the store, so an outage can't wipe it.
- **Chunking:** 300 words with 40 words of overlap.
  - Most how-to sections fit in one chunk, so a procedure stays together, and the overlap keeps sentences that cross a boundary.
  - One article is one document, which the delta needs.
  - The API doesn't report chunk counts, so the log shows an estimate computed from the same rule (`chunks_embedded≈`).
- **Chat** (`web/`): the Vercel AI SDK with Gemini's File Search tool (top 5 chunks) and the required system prompt.
  - The citation list under each answer is built from the `url` metadata of the chunks actually retrieved (at most 3, deduplicated), so it always points at real articles. The model may also write its own `Article URL:` lines, as the system prompt asks; those appear in the answer text as written.
  - The default model is `gemini-3.6-flash`; set `GEMINI_MODEL` to change it.
- **Why not AI Studio:** Gemini File Search isn't available in AI Studio's UI, so the assistant is configured in code and the screenshot shows this app.

## Daily job

`.github/workflows/daily-sync.yml` runs at 02:00 UTC (and on demand). It builds the `sync/` Docker image, runs it with the repo secret `GEMINI_API_KEY` (passed in as `API_KEY`) and the variable `FILE_SEARCH_STORE`, and commits `runs/last_run.json` and `runs/last_run.log`.
