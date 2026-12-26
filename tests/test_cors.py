"""The browser may send every request the API answers.

On your own computer the dashboard (localhost:3000) and the API
(localhost:8000) are two origins, so before anything but a plain GET or POST
the browser asks the API whether that method is allowed. PUT was missing from
the answer: a patient's tick (PUT /me/tasks/{key}) was blocked before it left
the browser and never saved. On Vercel both share one address, so it only
showed locally. The server-side tests could not see it either: they do not go
through a browser.
"""

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.core.config import settings


def _requests() -> list[tuple[str, str]]:
    """Every (method, path) the API answers, from its own schema."""
    return sorted((method.upper(), path) for path, item in app.openapi()["paths"].items()
                  for method in item)


def _preflight(method: str, path: str, origin: str):
    return TestClient(app).options(path.replace("{", "").replace("}", ""), headers={
        "Origin": origin,
        "Access-Control-Request-Method": method,
        "Access-Control-Request-Headers": "authorization, content-type",
    })


def test_the_tick_is_one_of_the_requests_checked():
    assert ("PUT", "/me/tasks/{key}") in _requests()


@pytest.mark.parametrize("method, path", _requests())
def test_the_dashboard_may_send_every_request_the_api_answers(method, path):
    origin = settings.cors_origin_list[0]
    answer = _preflight(method, path, origin)
    assert answer.status_code == 200, answer.text
    assert answer.headers["access-control-allow-origin"] == origin
    assert method in answer.headers["access-control-allow-methods"]


def test_another_site_may_send_none_of_them():
    answer = _preflight("PUT", "/me/tasks/{key}", "https://elsewhere.example")
    assert "access-control-allow-origin" not in answer.headers
