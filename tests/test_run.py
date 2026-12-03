"""Røyktest av run.py uten nett: én kilde virker, én feiler."""
import json
from datetime import datetime, timedelta

from importer import run
from importer.model import Event, OSLO


def test_run_keeps_previous_on_error(tmp_path, monkeypatch):
    src = tmp_path / "s.yaml"
    src.write_text("- {id: a, name: A, region: Vestland, adapter: ok, url: x}\n- {id: b, name: B, region: Rogaland, adapter: bad, url: y}\n", encoding="utf-8")
    soon = datetime.now(OSLO) + timedelta(days=3)
    old = {"events": [{"id": "b-1", "organizer_id": "b", "title": "Gammelt", "start": soon.isoformat(), "end": None,
                       "all_day": False, "url": "u"}]}
    (tmp_path / "events.json").write_text(json.dumps(old), encoding="utf-8")

    def ok(s, h, t):
        return [Event("a", "Møte", soon.replace(tzinfo=None), "https://a/1"),
                Event("a", "Gammelt møte", (soon - timedelta(days=30)).replace(tzinfo=None), "https://a/0")]

    def bad(s, h, t):
        raise RuntimeError("nede")

    monkeypatch.setattr(run, "ADAPTERS", {"ok": ok, "bad": bad})
    code = run.main(["--sources", str(src), "--out", str(tmp_path)])
    d = json.loads((tmp_path / "events.json").read_text(encoding="utf-8"))
    assert code == 1
    assert [e["title"] for e in d["events"]] == ["Møte", "Gammelt"] or sorted(e["title"] for e in d["events"]) == ["Gammelt", "Møte"]
    assert d["sources"][1]["kept_from_last_run"] == 1
    assert "BEGIN:VEVENT" in (tmp_path / "events.ics").read_text(encoding="utf-8")
