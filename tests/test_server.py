import json
import threading
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import pytest

from dyfile.core import initialize, import_file
from dyfile.server import create_server

PASSWORD = "Correct-Horse-Battery-Staple-2026!"


@pytest.fixture
def local_service(tmp_path):
    vault = tmp_path / "library"
    initialize(vault, PASSWORD)
    source = tmp_path / "source.txt"
    source.write_text("local service acceptance", encoding="utf-8")
    import_file(vault, source, PASSWORD)
    httpd, token = create_server(vault, PASSWORD, port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{httpd.server_port}"
    try:
        yield base, token
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def test_health_is_non_sensitive_and_available(local_service):
    base, _ = local_service
    with urlopen(base + "/health") as response:
        payload = json.loads(response.read())
    assert payload == {"service": "dyfile-local", "state": "ready", "api_version": 1}


def test_assets_require_bearer_and_return_real_library_data(local_service):
    base, token = local_service
    with pytest.raises(HTTPError) as denied:
        urlopen(base + "/v1/assets")
    assert denied.value.code == 401
    request = Request(base + "/v1/assets", headers={"Authorization": f"Bearer {token}"})
    with urlopen(request) as response:
        payload = json.loads(response.read())
    assert payload["count"] == 1
    assert payload["items"][0]["name"] == "source.txt"


def test_search_is_bounded_and_returns_matches(local_service):
    base, token = local_service
    request = Request(base + "/v1/assets?q=source", headers={"Authorization": f"Bearer {token}"})
    with urlopen(request) as response:
        payload = json.loads(response.read())
    assert payload["count"] == 1
    assert payload["items"][0]["name"] == "source.txt"
    too_long = Request(base + "/v1/assets?q=" + ("x" * 257), headers={"Authorization": f"Bearer {token}"})
    with pytest.raises(HTTPError) as denied:
        urlopen(too_long)
    assert denied.value.code == 400


def test_local_service_refuses_non_loopback_bind(tmp_path):
    vault = tmp_path / "library"
    initialize(vault, PASSWORD)
    with pytest.raises(ValueError):
        create_server(vault, PASSWORD, host="0.0.0.0", port=8741)


def test_server_serves_local_dyview_assets(local_service):
    base, _ = local_service
    with urlopen(base + "/") as response:
        page = response.read().decode("utf-8")
    assert "DyFile" in page
    assert "https://" not in page
