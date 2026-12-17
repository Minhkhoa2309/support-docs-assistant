"""Turn one Help Center article (HTML) into a clean Markdown Article file.

Two steps:
1. Clean the HTML with BeautifulSoup (strip styling, turn callout tables into
   blockquotes, turn embedded videos into links, canonicalise article links).
2. Convert the cleaned HTML to Markdown with markdownify.
"""

from __future__ import annotations

import hashlib
import html
import re

from bs4 import BeautifulSoup, Tag
from markdownify import markdownify

from .models import ArticleFile
from .zendesk import RawArticle

ARTICLE_URL = "https://support.optisigns.com/hc/en-us/articles/{id}"
ARTICLE_LINK = re.compile(r"^https?://support\.optisigns\.com/hc/en-us/articles/(\d+)")
CALLOUT_LABELS = {"NOTE", "TIP", "IMPORTANT", "IMPORTANT NOTE", "WARNING", "CAUTION"}
INLINE_LABEL = re.compile(r"^(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\s*:\s*", re.IGNORECASE)
VIDEO_PROVIDERS = {"youtube": "YouTube", "canva": "Canva", "wistia": "Wistia", "vimeo": "Vimeo"}
MAX_SLUG = 60


def build_article_file(raw: RawArticle, section_name: str | None) -> ArticleFile:
    article_id = str(raw["id"])
    url = ARTICLE_URL.format(id=article_id)
    updated = raw["edited_at"][:10]  # YYYY-MM-DD
    header = (
        f"# {raw['title'].strip()}\n"
        f"Article URL: {url}\n"
        f"Section: {section_name or 'Uncategorized'} · Updated: {updated}\n"
    )
    markdown = header + "\n" + html_to_markdown(raw["body"]) + "\n"
    return ArticleFile(
        article_id=article_id,
        title=raw["title"].strip(),
        url=url,
        filename=f"{article_id}-{slugify(raw['title'])}.md",
        markdown=markdown,
        sha256=hashlib.sha256(markdown.encode()).hexdigest(),
    )


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug[:MAX_SLUG].rstrip("-")


def html_to_markdown(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    _strip_noise(soup)
    _callouts_to_blockquotes(soup)
    _embeds_to_links(soup)
    _canonicalise_links(soup)
    markdown = markdownify(str(soup), heading_style="ATX", bullets="-", code_language="")
    return _tidy(markdown)


def _strip_noise(soup: BeautifulSoup) -> None:
    for tag in soup.find_all(True):
        for attr in ("style", "class", "id", "data-list-item-id"):
            tag.attrs.pop(attr, None)
    for span in soup.find_all("span"):
        span.unwrap()
    for anchor in soup.find_all("a"):
        if not anchor.get("href") and not anchor.get_text(strip=True):
            anchor.decompose()  # empty named anchors like <a name="Permissions"></a>


def _callouts_to_blockquotes(soup: BeautifulSoup) -> None:
    """One-column tables used as NOTE/TIP boxes become "> **Note:** ..." blockquotes.

    Two shapes appear in the help center:
    - a label row ("NOTE", "Note:", "IMPORTANT NOTE") followed by content rows;
    - a single cell whose text starts with the label ("NOTE: This feature ...").
    """
    for table in soup.find_all("table"):
        cells = [row.find_all(["td", "th"]) for row in table.find_all("tr")]
        if not cells or any(len(c) != 1 for c in cells):
            continue
        first = cells[0][0]
        label = _label_of(first.get_text(" ", strip=True))
        if label and len(cells) > 1:
            body = [child for cell in cells[1:] for child in list(cell[0].contents)]
        else:
            label = _strip_inline_label(first)
            if not label:
                continue
            body = list(first.contents)
        container = table.parent if table.parent and table.parent.name == "figure" else table
        container.replace_with(_blockquote(soup, label, body))


def _label_of(text: str) -> str | None:
    """The callout label if `text` is only a label ("NOTE", "Note:", "IMPORTANT NOTE")."""
    normalized = " ".join(text.upper().rstrip(":").split())
    return normalized.capitalize() if normalized in CALLOUT_LABELS else None


def _strip_inline_label(cell: Tag) -> str | None:
    """If the cell text starts with "NOTE:" (etc.), remove that prefix and return the label."""
    match = INLINE_LABEL.match(cell.get_text(" ", strip=True))
    if not match:
        return None
    first_text = cell.find(string=lambda t: t.strip())
    holder = first_text.parent
    if holder is not cell and holder.get_text(strip=True).rstrip(":").upper() == match.group(1).upper():
        holder.decompose()  # <strong>NOTE: </strong>
    else:
        first_text.replace_with(INLINE_LABEL.sub("", first_text.lstrip(), count=1))
    return match.group(1).capitalize()


def _blockquote(soup: BeautifulSoup, label: str, body: list) -> Tag:
    quote = soup.new_tag("blockquote")
    paragraph = soup.new_tag("p")
    intro = soup.new_tag("strong")
    intro.string = f"{label}:"
    paragraph.append(intro)
    paragraph.append(" ")
    for child in body:
        paragraph.append(child)
    quote.append(paragraph)
    return quote


def _embeds_to_links(soup: BeautifulSoup) -> None:
    for embed in soup.find_all(["iframe", "video"]):
        src = embed.get("src") or _first_source(embed)
        if not src:
            embed.decompose()
            continue
        src = html.unescape(src)  # some bodies escape "&" twice
        if src.startswith("//"):
            src = "https:" + src
        link = soup.new_tag("a", href=src)
        link.string = f"Video: {_provider(src)}"
        paragraph = soup.new_tag("p")
        paragraph.append(link)
        embed.replace_with(paragraph)


def _first_source(embed: Tag) -> str | None:
    source = embed.find("source")
    return source.get("src") if source else None


def _provider(src: str) -> str:
    for key, name in VIDEO_PROVIDERS.items():
        if key in src:
            return name
    return "Video"


def _canonicalise_links(soup: BeautifulSoup) -> None:
    for anchor in soup.find_all("a", href=True):
        anchor["href"] = html.unescape(anchor["href"])  # some bodies escape "&" twice
        match = ARTICLE_LINK.match(anchor["href"])
        if match:
            anchor["href"] = ARTICLE_URL.format(id=match.group(1))


def _tidy(markdown: str) -> str:
    markdown = markdown.replace("\xa0", " ")
    lines = [line.rstrip() for line in markdown.splitlines()]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
