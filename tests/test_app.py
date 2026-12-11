from io import BytesIO, StringIO
from urllib.parse import urlencode
from wsgiref.util import setup_testing_defaults

import pytest
import requests

from app import app
from src.x_search import RECENT_SEARCH_URL


def call_app(path="/", fields=None, headers=None):
    environ = {"PATH_INFO": path, "wsgi.errors": StringIO()}
    setup_testing_defaults(environ)
    for name, value in (headers or {}).items():
        environ["HTTP_" + name.upper().replace("-", "_")] = value
    if fields is not None:
        body = urlencode(fields).encode()
        environ.update(
            REQUEST_METHOD="POST",
            CONTENT_TYPE="application/x-www-form-urlencoded",
            CONTENT_LENGTH=str(len(body)),
            **{"wsgi.input": BytesIO(body)},
        )
    result = {}

    def start_response(status, headers, exc_info=None):
        result.update(status=int(status.split()[0]), headers=dict(headers))

    body_iter = app(environ, start_response)
    try:
        return result["status"], result["headers"], b"".join(body_iter).decode()
    finally:
        if hasattr(body_iter, "close"):
            body_iter.close()


@pytest.fixture
def upstream(monkeypatch):
    monkeypatch.setenv("X_BEARER_TOKEN", "test-only")

    def mock_reply(*, payload=None, status=200, error=None):
        calls = []

        class Reply:
            status_code = status

            def json(self):
                return payload

        def get(url, **kwargs):
            calls.append((url, kwargs))
            if error is not None:
                raise error
            return Reply()

        monkeypatch.setattr("src.x_search.requests.get", get)
        return calls

    return mock_reply


COORDS = {"latitude": "0", "longitude": "24.125"}


def test_index_and_static_script():
    status, headers, body = call_app()
    assert status == 200
    assert headers["Cache-Control"] == "no-store"
    assert '<form action="/map" method="post">' in body
    assert call_app("/static/map.js")[0] == 200


@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"latitude": "", "longitude": "0"},
        {"latitude": "91", "longitude": "0"},
        {"latitude": "0", "longitude": "-181"},
        {"latitude": "nan", "longitude": "0"},
        {"latitude": "0", "longitude": "inf"},
        {"latitude": "not a coordinate", "longitude": "0"},
    ],
)
def test_invalid_coordinates_do_not_call_x(upstream, fields):
    calls = upstream()
    status, _, body = call_app("/map", fields)
    assert status == 400
    assert 'role="alert"' in body
    assert not calls


def test_unconfigured_search(monkeypatch):
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)
    status, _, body = call_app("/map", COORDS)
    assert status == 503
    assert "Search is not configured" in body


@pytest.mark.parametrize(
    "source",
    [
        {},
        {"Origin": "http://localhost:8080"},
        {"Referer": "http://localhost:8080/search"},
    ],
)
def test_allowed_search_sources(upstream, source):
    calls = upstream(payload={"meta": {"result_count": 0}})
    status, _, _ = call_app("/map", COORDS, {"Host": "localhost:8080", **source})
    assert status == 200
    assert len(calls) == 1


@pytest.mark.parametrize(
    ("forwarded_host", "origin", "expected"),
    [
        ("public.example", "https://public.example", 200),
        ("PUBLIC.EXAMPLE, internal", "https://public.example", 200),
        ("public.example, internal", "https://internal", 200),
        ("unrelated.example", "https://internal:8080", 200),
        ("public.example, internal", "https://other.example", 403),
    ],
)
def test_proxied_search_sources(upstream, forwarded_host, origin, expected):
    calls = upstream(payload={"meta": {"result_count": 0}})
    status, _, _ = call_app(
        "/map",
        COORDS,
        {
            "Host": "internal:8080",
            "X-Forwarded-Host": forwarded_host,
            "Origin": origin,
        },
    )
    assert status == expected
    assert len(calls) == (1 if expected == 200 else 0)


@pytest.mark.parametrize(
    "source",
    [
        {"Origin": "https://other.example", "Referer": "http://localhost:8080/"},
        {"Referer": "https://other.example/form"},
        {"Origin": "http://localhost:8081"},
        {"Origin": "null"},
        {"Origin": "https://[invalid"},
    ],
)
def test_cross_site_search_is_rejected_without_calling_x(upstream, source):
    calls = upstream()
    status, _, body = call_app("/map", COORDS, {"Host": "localhost:8080", **source})
    assert status == 403
    assert "Submit searches from this site." in body
    assert not calls


def test_mixed_results_keep_every_post_and_plot_only_exact_points(upstream):
    calls = upstream(payload={
        "data": [
            {
                "id": "123",
                "author_id": "1",
                "text": "Café <script>alert(1)</script>",
                "geo": {"coordinates": {"type": "Point", "coordinates": [24.25, 0]}},
            },
            {"id": "456", "text": "Place only", "geo": {"place_id": "abc"}},
        ],
        "includes": {"users": [{"id": "1", "username": "example"}]},
    })
    status, _, body = call_app("/map", COORDS)
    assert status == 200
    assert 'id="results-map"' in body
    assert body.count("data-post-latitude") == 1
    assert 'data-post-latitude="0" data-post-longitude="24.25"' in body
    assert "Café &lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert "<script>alert(1)</script>" not in body
    assert "@example" in body
    assert "https://x.com/i/web/status/123" in body
    assert "Place only" in body
    assert len(calls) == 1
    url, options = calls[0]
    assert url == RECENT_SEARCH_URL
    assert options["headers"]["Authorization"] == "Bearer test-only"
    assert options["params"]["query"] == "point_radius:[24.125000 0.000000 10km]"
    assert options["params"]["max_results"] == 25
    assert options["params"]["tweet.fields"] == "author_id,geo"
    assert options["timeout"] == (3.05, 8)
    assert options["allow_redirects"] is False


def test_place_only_results_do_not_load_map(upstream):
    upstream(payload={"data": [{"id": "456", "text": "Place only", "geo": {"place_id": "abc"}}]})
    status, _, body = call_app("/map", COORDS)
    assert status == 200
    assert "Place only" in body
    assert "None of these posts has exact coordinates" in body
    assert "leaflet" not in body


def test_no_results(upstream):
    upstream(payload={"meta": {"result_count": 0}})
    status, _, body = call_app("/map", COORDS)
    assert status == 200
    assert "No recent posts were found" in body
    assert "leaflet" not in body


@pytest.mark.parametrize(
    ("status_code", "error", "expected", "message"),
    [
        (401, None, 503, "X denied the search"),
        (402, None, 503, "X denied the search"),
        (403, None, 503, "X denied the search"),
        (429, None, 503, "X search quota exceeded"),
        (500, None, 502, "X search is unavailable"),
        (200, None, 502, "X returned an unreadable search response"),
        (None, requests.Timeout("upstream detail"), 504, "X search timed out"),
        (None, requests.ConnectionError("upstream detail"), 502, "Could not reach X search"),
    ],
)
def test_upstream_errors_are_safe(upstream, status_code, error, expected, message):
    upstream(status=status_code, error=error)
    status, _, body = call_app("/map", COORDS)
    assert status == expected
    assert message in body
    assert "upstream detail" not in body
    assert "test-only" not in body
