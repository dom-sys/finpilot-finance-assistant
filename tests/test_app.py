from io import BytesIO

import pytest

from app import app

HEADER = "Date,Description,Category,Amount\n"


@pytest.fixture
def make_client(tmp_path):
    app.config.update(TESTING=True, UPLOAD_FOLDER=tmp_path)
    return app.test_client


def upload(client, text, name="mine.csv"):
    return client.post(
        "/upload",
        data={"file": (BytesIO(text.encode()), name)},
        follow_redirects=True,
    ).get_data(as_text=True)


@pytest.mark.parametrize("query", [
    "",
    "?period=all",
    "?period=2026-07",                     # first month, nothing to compare
    "?period=custom&start=2026-10-10&end=2026-11-05",
    "?period=custom&start=2030-01-01&end=2031-01-01",
    "?period=custom&start=nonsense",
    "?period=nonsense&category=nonsense&type=nonsense",
    "?category=Dining",
    "?type=income",
    "?category=Income&type=expense",       # matches nothing
])
def test_sample_data_works_with_every_filter(make_client, query):
    assert make_client().get("/" + query).status_code == 200


def test_upload_replaces_sample_data_and_can_be_deleted(make_client, tmp_path):
    client = make_client()

    page = upload(client, HEADER + "2026-10-01,My own shop,Food,-12.50\n")
    assert "Uploaded 1 transaction." in page
    assert "My own shop" in page

    client.post("/reset")
    assert "My own shop" not in client.get("/").get_data(as_text=True)
    assert list(tmp_path.iterdir()) == []


def test_visitors_cannot_see_each_others_uploads(make_client):
    first, second = make_client(), make_client()
    upload(first, HEADER + "2026-10-01,Private purchase,Food,-12.50\n")

    assert "Private purchase" not in second.get("/").get_data(as_text=True)


def test_bad_upload_explains_the_problem_and_keeps_old_data(make_client):
    client = make_client()
    upload(client, HEADER + "2026-10-01,Good data,Food,-5\n")

    page = upload(client, HEADER + "2026-10-01,Coffee,Food,hello\n")

    assert "Amount is not a number in row 2" in page
    assert "Good data" in page


def test_uploaded_text_cannot_run_as_code(make_client):
    attack = "</script><script>alert(1)</script>"
    page = upload(make_client(), HEADER + f"2026-10-01,{attack},{attack},-5\n")

    assert attack not in page
