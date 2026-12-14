"""Frontend asset serving, accessibility contract, JS syntax, and API route parity tests."""
import os
import re
import shutil
import subprocess

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")


def test_frontend_static_assets_served(client):
    for path, expected_sub in (
        ("/", "NexaAI"),
        ("/styles.css", ".skip-link"),
        ("/app.js", "NexaApp"),
    ):
        res = client.get(path)
        assert res.status_code == 200
        assert expected_sub in res.get_data(as_text=True)


def test_html_contains_required_landmarks_and_a11y_attributes():
    with open(os.path.join(FRONTEND_DIR, "index.html"), encoding="utf-8") as fh:
        html = fh.read()
    for required in (
        'class="skip-link"',
        'role="dialog"',
        'aria-modal="true"',
        'aria-live="polite"',
        'id="btnLandingDemoSend"',
        'id="btnSubmitContact"',
        'id="contactCompany"',
        'id="contactTopic"',
    ):
        assert required in html, f"Missing expected frontend markup: {required}"


def test_frontend_js_parses_with_node_if_available():
    node_bin = shutil.which("node")
    if not node_bin:
        return
    res = subprocess.run([node_bin, "--check", os.path.join(FRONTEND_DIR, "app.js")], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


def test_frontend_api_endpoints_exist_in_flask_url_map():
    from app import app

    with open(os.path.join(FRONTEND_DIR, "app.js"), encoding="utf-8") as fh:
        js = fh.read()

    # Extract static leading prefixes referenced via apiFetch('/foo/bar') or fetch('/api/foo/bar')
    calls = re.findall(r"apiFetch\(['\"](/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*)", js)
    registered_rules = [rule.rule for rule in app.url_map.iter_rules()]

    for ep in set(calls):
        full_prefix = f"/api{ep}"
        matched = any(
            rule == full_prefix or rule.startswith(full_prefix + "/") or "<" in rule and rule.split("/<")[0] == full_prefix
            for rule in registered_rules
        )
        assert matched, f"Frontend calls {full_prefix} which does not match any Flask route"


def test_frontend_has_no_hardcoded_demo_passwords():
    with open(os.path.join(FRONTEND_DIR, "index.html"), encoding="utf-8") as fh:
        html = fh.read()
    with open(os.path.join(FRONTEND_DIR, "app.js"), encoding="utf-8") as fh:
        js = fh.read()

    for forbidden in ("data-pwd", "roleCreds", 'value="admin123"'):
        assert forbidden not in html
        assert forbidden not in js
