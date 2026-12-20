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
    assert payload == {"service": "dyfile-local", "state": "ready", "api_version": 2}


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


def test_authenticated_import_copies_bytes_and_preserves_upload_source(local_service, tmp_path):
    base, token = local_service
    source = tmp_path / "new-report.txt"
    source.write_bytes(b"DyFile import API\x00payload")
    original = source.read_bytes()
    request = Request(
        base + "/v1/import",
        data=original,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/octet-stream",
            "X-DyFile-Filename": "new-report.txt",
            "Origin": base,
        },
        method="POST",
    )
    with urlopen(request) as response:
        payload = json.loads(response.read())
        assert response.status == 201
    assert payload["name"] == "new-report.txt"
    assert payload["size"] == len(original)
    assert payload["source_policy"] == "copy-only"
    assert source.read_bytes() == original


def test_export_returns_authenticated_verified_original_bytes(local_service):
    base, token = local_service
    headers = {"Authorization": f"Bearer {token}"}
    with urlopen(Request(base + "/v1/assets", headers=headers)) as response:
        asset = json.loads(response.read())["items"][0]
    request = Request(base + f"/v1/assets/{asset['asset_id']}/export", headers=headers)
    with urlopen(request) as response:
        exported = response.read()
        assert response.status == 200
        assert response.headers["Content-Disposition"].endswith("source.txt")
    assert exported == b"local service acceptance"


def test_import_rejects_cross_origin_and_unsafe_filename(local_service):
    base, token = local_service
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/octet-stream",
        "X-DyFile-Filename": "../escape.txt",
        "Origin": "http://evil.invalid",
    }
    request = Request(base + "/v1/import", data=b"nope", headers=headers, method="POST")
    with pytest.raises(HTTPError) as denied:
        urlopen(request)
    assert denied.value.code == 403
