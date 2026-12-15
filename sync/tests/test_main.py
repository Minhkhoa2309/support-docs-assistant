import json

import main


def test_publish_writes_to_last_run_path(tmp_path, monkeypatch):
    target = tmp_path / "runs" / "last_run.json"
    monkeypatch.setenv("LAST_RUN_PATH", str(target))
    main.publish({"run": "2026-12-16T02:00:00Z", "failed": 0})
    assert json.loads(target.read_text()) == {"run": "2026-12-16T02:00:00Z", "failed": 0}


def test_missing_key_exits_1(monkeypatch, capsys):
    monkeypatch.delenv("API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "old-name-must-be-ignored")
    assert main.main() == 1
    assert "API_KEY not set" in capsys.readouterr().out
