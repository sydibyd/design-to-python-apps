import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app as web  # noqa: E402

FORM = {"amount": "120", "period": "March 2026", "name1": "Saeii", "days1": "20",
        "name2": "Mahi", "days2": "25"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(web, "REPORTS_DIR", tmp_path)
    return web.app.test_client()


def test_home_page_links_to_bill_form(client):
    page = client.get("/")
    assert page.status_code == 200
    assert b'href="/bill"' in page.data and b"Flatmates Bill" in page.data


def test_bill_form_page_has_all_fields(client):
    page = client.get("/bill").get_data(as_text=True)
    for field in ("amount", "period", "name1", "days1", "name2", "days2"):
        assert f'name="{field}"' in page
    assert "Calculate" in page and 'action="/results"' in page


def test_results_page_shows_split_and_pdf_link(client, tmp_path):
    page = client.post("/results", data=FORM).get_data(as_text=True)
    assert "53.33" in page and "66.67" in page and "120.00" in page
    pdfs = list(tmp_path.glob("march-2026-*.pdf"))
    assert len(pdfs) == 1
    download = client.get(f"/reports/{pdfs[0].name}")
    assert download.status_code == 200 and download.data.startswith(b"%PDF")
    assert "flatmates-bill-march-2026.pdf" in download.headers["Content-Disposition"]


def test_bad_input_returns_to_form_with_message(client):
    page = client.post("/results", data={**FORM, "amount": "abc"})
    assert page.status_code == 400
    text = page.get_data(as_text=True)
    assert "as a number" in text and 'value="Saeii"' in text


def test_zero_days_rejected(client):
    page = client.post("/results", data={**FORM, "days1": "0", "days2": "0"})
    assert page.status_code == 400 and b"more than zero days" in page.data


def test_results_page_only_accepts_the_form(client):
    assert client.get("/results").status_code == 405


@pytest.mark.parametrize("name", ["../app.py", "x.txt", "missing.pdf"])
def test_report_route_serves_only_existing_pdfs(client, name):
    assert client.get(f"/reports/{name}").status_code == 404
