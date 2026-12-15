from docsync.zendesk import ARTICLES_URL, SECTIONS_URL, fetch_articles

PAGE_2 = ARTICLES_URL + "&page=2"


def article(id_: int, draft: bool = False) -> dict:
    return {
        "id": id_,
        "title": f"Article {id_}",
        "body": "<p>x</p>",
        "section_id": 7,
        "edited_at": "2026-11-25T10:00:00Z",
        "draft": draft,
    }


def fake_get_json(pages: dict[str, dict]):
    def get_json(url: str) -> dict:
        return pages[url]

    return get_json


def default_pages(**overrides) -> dict[str, dict]:
    pages = {
        ARTICLES_URL: {"articles": [article(1), article(2)], "next_page": PAGE_2},
        PAGE_2: {"articles": [article(3)], "next_page": None},
        SECTIONS_URL: {"sections": [{"id": 7, "name": "Apps"}], "next_page": None},
    }
    pages.update(overrides)
    return pages


def test_follows_pagination():
    articles, _ = fetch_articles(fake_get_json(default_pages()))
    assert [a["id"] for a in articles] == [1, 2, 3]


def test_skips_drafts():
    pages = default_pages(**{PAGE_2: {"articles": [article(3, draft=True)], "next_page": None}})
    articles, _ = fetch_articles(fake_get_json(pages))
    assert [a["id"] for a in articles] == [1, 2]


def test_reads_sections():
    _, sections = fetch_articles(fake_get_json(default_pages()))
    assert sections == {7: "Apps"}
