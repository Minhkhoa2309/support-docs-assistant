import hashlib

from docsync.convert import build_article_file, html_to_markdown


def raw(body: str = "<p>Hi</p>", **overrides) -> dict:
    article = {
        "id": 360051014713,
        "title": "Play YouTube videos",
        "body": body,
        "section_id": 7,
        "edited_at": "2026-11-25T10:00:00Z",
    }
    article.update(overrides)
    return article


def test_header():
    article = build_article_file(raw(), "Apps")
    assert article.markdown.startswith(
        "# Play YouTube videos\n"
        "Article URL: https://support.optisigns.com/hc/en-us/articles/360051014713\n"
        "Section: Apps · Updated: 2026-11-25\n"
        "\n"
        "Hi"
    )
    assert article.filename == "360051014713-play-youtube-videos.md"
    assert article.article_id == "360051014713"
    assert article.url == "https://support.optisigns.com/hc/en-us/articles/360051014713"
    assert article.sha256 == hashlib.sha256(article.markdown.encode()).hexdigest()


def test_unknown_section():
    article = build_article_file(raw(), None)
    assert "\nSection: Uncategorized · Updated: 2026-11-25\n" in article.markdown


def test_slug_is_trimmed_and_capped():
    article = build_article_file(raw(title="  What's New?! " + "x" * 80), "Apps")
    slug = article.filename.removeprefix("360051014713-").removesuffix(".md")
    assert slug.startswith("what-s-new-x")
    assert len(slug) <= 60
    assert not slug.endswith("-")


CALLOUT = (
    '<figure class="wysiwyg-table"><table><tbody>'
    "<tr><td><strong>NOTE</strong></td></tr>"
    "<tr><td>Only on <strong>Pro Plus</strong>.</td></tr>"
    "</tbody></table></figure>"
)


def test_callout_table_to_blockquote():
    md = html_to_markdown(CALLOUT)
    assert "> **Note:** Only on **Pro Plus**." in md
    assert "|" not in md


def test_data_table_kept():
    data_table = (
        "<table><thead><tr><th>Role</th><th>Can edit</th></tr></thead>"
        "<tbody><tr><td>Admin</td><td>Yes</td></tr></tbody></table>"
    )
    md = html_to_markdown(CALLOUT + data_table)
    assert "> **Note:**" in md
    assert "| Role | Can edit |" in md
    assert "| Admin | Yes |" in md


def test_iframe_to_link():
    md = html_to_markdown(
        '<iframe src="//www.youtube-nocookie.com/embed/abc"></iframe>'
        '<iframe src="https://www.canva.com/design/xyz/view?embed"></iframe>'
    )
    assert "[Video: YouTube](https://www.youtube-nocookie.com/embed/abc)" in md
    assert "[Video: Canva](https://www.canva.com/design/xyz/view?embed)" in md


def test_code_block_fenced():
    md = html_to_markdown('<pre class="wysiwyg-code-block"><code class="language-auto">x = 1</code></pre>')
    assert "```\nx = 1\n```" in md


def test_article_links_canonical():
    md = html_to_markdown(
        '<p>See <a href="https://support.optisigns.com/hc/en-us/articles/123-Some-Slug?ref=related">this</a>.</p>'
    )
    assert "[this](https://support.optisigns.com/hc/en-us/articles/123)" in md


def test_anchor_links_kept():
    md = html_to_markdown('<ul><li><a href="#WhatYoullNeed">What You\'ll Need</a></li></ul>')
    assert "[What You'll Need](#WhatYoullNeed)" in md


def test_noise_stripped():
    md = html_to_markdown('<h3 id="h_01"><span style="color: #434343;">Text</span>&nbsp;here</h3>')
    assert "### Text here" in md
    assert "style=" not in md
    assert "\xa0" not in md


def test_images_absolute():
    md = html_to_markdown('<img src="https://support.optisigns.com/hc/article_attachments/9" alt="x">')
    assert "![x](https://support.optisigns.com/hc/article_attachments/9)" in md


def test_blank_lines_collapsed():
    md = html_to_markdown("<p>a</p><p></p><p></p><p>b</p>")
    assert "\n\n\n" not in md


def table(*rows: str) -> str:
    return "<table><tbody>" + "".join(f"<tr><td>{r}</td></tr>" for r in rows) + "</tbody></table>"


def test_callout_header_with_colon():
    md = html_to_markdown(table("<strong><span>Note:</span></strong>", "Restart the player."))
    assert "> **Note:** Restart the player." in md


def test_callout_important_note_header():
    md = html_to_markdown(table("<p><strong>IMPORTANT NOTE</strong></p>", "Back up first."))
    assert "> **Important note:** Back up first." in md


def test_single_cell_callout_bold_label():
    md = html_to_markdown(table("<strong>NOTE: </strong>This feature is on <strong>Pro Plus</strong>."))
    assert "> **Note:** This feature is on **Pro Plus**." in md
    assert "|" not in md


def test_single_cell_callout_plain_label():
    md = html_to_markdown(table("Note: OptiSync is only available on Pro Plus."))
    assert "> **Note:** OptiSync is only available on Pro Plus." in md


def test_heading_table_is_not_a_callout():
    md = html_to_markdown(table("<strong>Use Case</strong>", "Show menus in a cafe."))
    assert ">" not in md
    assert "Use Case" in md


def test_double_escaped_anchor_link_unescaped():
    # Some article bodies escape "&" twice; the link target must still be a plain "&".
    md = html_to_markdown('<p><a href="#Playlist&amp;amp;Schedule">Playlists</a></p>')
    assert md == "[Playlists](#Playlist&Schedule)"


def test_double_escaped_embed_url_unescaped():
    md = html_to_markdown('<iframe src="https://calendar.google.com/embed?height=1080&amp;amp;wkst=1"></iframe>')
    assert "&amp;" not in md
    assert "(https://calendar.google.com/embed?height=1080&wkst=1)" in md
