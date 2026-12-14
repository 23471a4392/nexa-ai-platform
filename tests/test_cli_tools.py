"""Tests for scripts/nexa_cli.py and scripts/quality_gate.py operational tooling."""
import json
import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)


def test_nexa_cli_health_migrate_routes(capsys):
    import nexa_cli

    assert nexa_cli.main(["health"]) == 0
    health_out = json.loads(capsys.readouterr().out)
    assert "status" in health_out

    assert nexa_cli.main(["migrate"]) == 0
    mig_out = json.loads(capsys.readouterr().out)
    assert mig_out["status"]["pending_count"] == 0

    assert nexa_cli.main(["routes"]) == 0
    routes_out = capsys.readouterr().out
    assert "/api/health" in routes_out
    assert "/api/openapi.json" in routes_out


def test_nexa_cli_backup_creates_valid_checksum(tmp_path):
    import nexa_cli
    from services.backup_service import verify_snapshot_checksum

    out_file = tmp_path / "cli_snap.json"
    assert nexa_cli.main(["backup", "--out", str(out_file)]) == 0
    payload = json.loads(out_file.read_text(encoding="utf-8"))
    assert verify_snapshot_checksum(payload) is True


def test_quality_gate_python_checks():
    import quality_gate

    assert quality_gate.check_python_sources() >= 100
