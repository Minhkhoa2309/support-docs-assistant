# OptiBot clone

A support assistant that answers OptiSigns customer questions only from the published OptiSigns Help Center articles, with citations.

## Language

**Article**:
One published en-us OptiSigns Help Center page, identified by its permanent Zendesk article id.
_Avoid_: Doc, page, post

**Article URL**:
The canonical address of an Article, `https://support.optisigns.com/hc/en-us/articles/<id>` with no slug or query string. It's what the assistant cites.
_Avoid_: Link, source, html_url

**Article file**:
The cleaned Markdown copy of one Article, named `<id>-<slug>.md`, beginning with its title and Article URL.
_Avoid_: Markdown doc, scraped file

**Store document**:
The indexed copy of one Article file in the Gemini file search store, tagged with its Article id, Article URL and content hash.
_Avoid_: Vector, embedding, upload

**Sync run**:
One execution of the daily job, which brings the store in line with the Help Center and reports added, updated, skipped, removed and failed Articles.
_Avoid_: Crawl, refresh, job run
