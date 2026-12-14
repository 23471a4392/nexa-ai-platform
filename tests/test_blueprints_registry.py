"""Tests verifying Flask Blueprint modularization, registration, and route integrity."""
from collections import Counter


def test_all_eleven_blueprints_registered():
    from app import app
    from blueprints import ALL_BLUEPRINTS

    assert len(ALL_BLUEPRINTS) == 11
    for bp in ALL_BLUEPRINTS:
        assert bp.name in app.blueprints


def test_no_duplicate_method_route_pairs():
    from app import app

    pairs = []
    for rule in app.url_map.iter_rules():
        for method in rule.methods - {"HEAD", "OPTIONS"}:
            pairs.append((rule.rule, method))
    counts = Counter(pairs)
    duplicates = {pair: cnt for pair, cnt in counts.items() if cnt > 1}
    assert duplicates == {}, f"Duplicate route registrations detected: {duplicates}"


def test_app_factory_line_count_is_compact():
    import os

    app_py = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend", "app.py"))
    with open(app_py, encoding="utf-8") as f:
        lines = f.readlines()
    assert len(lines) < 100
