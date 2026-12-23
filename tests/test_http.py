import pytest
import requests

from mflib._http import USER_AGENT, HttpClient
from mflib.exceptions import AccessDeniedError, FetchError, NetworkError

BROKE_OFF = requests.exceptions.ChunkedEncodingError("IncompleteRead")


class FakeSession:
    def __init__(self, *answers):
        self.answers, self.headers, self.calls = list(answers), {}, 0

    def request(self, method, url, json, timeout):
        self.calls += 1
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        response = requests.Response()
        response.status_code, wait = answer if isinstance(answer, tuple) else (answer, None)
        if wait:
            response.headers["Retry-After"] = wait
        return response


def client(*answers):
    session, naps = FakeSession(*answers), []
    return HttpClient(session=session, sleep=naps.append), session, naps


def test_it_says_who_it_is():
    _, session, _ = client()
    assert session.headers["User-Agent"] == USER_AGENT
    assert "Mozilla" not in USER_AGENT


def test_a_passing_fault_is_retried():
    http, session, naps = client(BROKE_OFF, 503, 200)
    assert http.get("https://x.test/a").status_code == 200
    assert session.calls == 3
    assert [n for n in naps if n > 1] == [2, 4]


def test_the_wait_a_site_asks_for_is_respected():
    http, _, naps = client((429, "30"), 200)
    assert http.get("https://x.test/a").status_code == 200
    assert naps[0] == 30


@pytest.mark.parametrize("wait", ["3600", "Fri, 31 Dec 2100 00:00:00 GMT"])
def test_a_long_wait_is_an_error_not_a_hang(wait):
    http, session, naps = client((429, wait), 200)
    with pytest.raises(NetworkError, match="Try again in"):
        http.get("https://x.test/a")
    assert (session.calls, naps) == (1, [])


def test_a_bad_certificate_is_not_retried():
    http, session, _ = client(requests.exceptions.SSLError("expired"), 200)
    with pytest.raises(FetchError, match="certificate"):
        http.get("https://x.test/a")
    assert session.calls == 1


def test_a_lasting_fault_is_a_network_error():
    http, _, _ = client(500, 500, 502)
    with pytest.raises(NetworkError, match=r"HTTP 502\. Tried 3 times") as caught:
        http.get("https://x.test/a")
    assert caught.value.status_code == 502


@pytest.mark.parametrize("status", [401, 403, 406])
def test_a_refusal_is_never_retried(status):
    http, session, _ = client(status, 200)
    with pytest.raises(AccessDeniedError, match="read_file"):
        http.get("https://x.test/a")
    assert session.calls == 1


def test_a_missing_page_is_a_fetch_error():
    http, _, _ = client(404)
    with pytest.raises(FetchError, match="HTTP 404"):
        http.get("https://x.test/a")


def test_requests_to_one_site_are_spaced_out():
    http, _, naps = client(200, 200, 200)
    http.get("https://x.test/a")
    http.get("https://other.test/a")
    assert naps == []
    http.get("https://x.test/b")
    assert 0.5 < naps[0] <= 1.0
