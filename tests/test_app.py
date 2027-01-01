"""Route tests for the Flask app, run against the real aggregated dataset."""

import pytest

from website import create_app
from website.views import df


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture()
def known_name():
    return df["Name"].iloc[0]


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.data == b"ok"


def test_home_lists_every_instructor(client, known_name):
    response = client.get("/")
    assert response.status_code == 200
    assert response.data.count(b"<option ") == len(df)
    assert known_name in response.get_data(as_text=True)


def test_professor_page_renders(client, known_name):
    response = client.get("/professor", query_string={"name": known_name})
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert known_name in html
    assert "Grade distribution" in html
    assert "Courses taught" in html


def test_professor_name_is_trimmed(client, known_name):
    response = client.get("/professor", query_string={"name": f"  {known_name}  "})
    assert response.status_code == 200


def test_unknown_professor_redirects_home_with_message(client):
    response = client.get("/professor", query_string={"name": "Nobody, Nobody"})
    assert response.status_code == 302
    assert "not_found=Nobody" in response.headers["Location"]

    followed = client.get(response.headers["Location"])
    assert "not found" in followed.get_data(as_text=True)


def test_not_found_message_is_escaped(client):
    response = client.get("/", query_string={"not_found": "<script>alert(1)</script>"})
    assert b"<script>alert(1)</script>" not in response.data
