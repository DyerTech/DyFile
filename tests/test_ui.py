import json
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"

class AssetParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = []
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "script" and values.get("src"):
            self.assets.append(values["src"])
        if tag == "link" and values.get("href"):
            self.assets.append(values["href"])

def test_dyview_assets_exist_and_are_local():
    parser = AssetParser()
    parser.feed((UI / "index.html").read_text(encoding="utf-8"))
    assert parser.assets
    assert all(not asset.startswith(("http://", "https://", "//")) for asset in parser.assets)
    for asset in parser.assets:
        assert (UI / asset.removeprefix("./")).is_file()

def test_dyview_manifest_is_valid():
    manifest = json.loads((UI / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert manifest["name"] == "DyFile DyView"
    assert manifest["display"] == "standalone"

def test_dyview_has_no_external_runtime_assets():
    html = (UI / "index.html").read_text(encoding="utf-8")
    css = (UI / "styles.css").read_text(encoding="utf-8")
    js = (UI / "app.js").read_text(encoding="utf-8")
    assert "https://" not in html + css + js
    assert "@import" not in css
    assert "Core service not connected" in html
    assert 'id="import-button"' in html
    assert 'id="import-button" disabled' not in html
