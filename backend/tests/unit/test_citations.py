import pytest

from app.agents.citations import locate_quote
from app.domain.documents import Page

PAGES = (
    Page(page_number=1, text='Maple Leaf Financial Group ("Client") agrees.'),
    Page(page_number=2, text="All invoices are due within fifteen (15)\ndays of invoice date."),
)


def test_finds_page_of_exact_quote():
    match = locate_quote("agrees.", PAGES)

    assert match is None  # too short to be meaningful evidence
    assert locate_quote("Leaf Financial Group", PAGES).page_number == 1


def test_returns_original_text_when_line_wrapping_differs():
    match = locate_quote("due within fifteen (15) days of invoice date", PAGES)

    assert match.page_number == 2
    assert match.text == "due within fifteen (15)\ndays of invoice date"


def test_tolerates_curly_quotes():
    match = locate_quote("Financial Group (“Client”)", PAGES)

    assert match.text == 'Financial Group ("Client")'


@pytest.mark.parametrize(
    "quote",
    [
        "due within thirty (30) days of invoice date",
        "DUE WITHIN FIFTEEN (15) DAYS",
        "",
        None,
    ],
)
def test_rejects_quotes_that_are_not_in_the_contract(quote):
    assert locate_quote(quote, PAGES) is None
