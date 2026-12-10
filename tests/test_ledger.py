import json
from pathlib import Path

import pytest

from ledger_of_record.__main__ import main
from ledger_of_record.ledger import append, by_speaker, check, read
from ledger_of_record.timeline import render

CLAIM = dict(speaker="A < B", speaker_type="scientist", source_url="https://example.org/source",
             published_on="2020-01-01", target_on="2021-01-01", quote="I give it a 60% chance.",
             statement="The project launches.", resolution_rule="Check the public release notes.",
             kind="forecast", probability_pct=60, probability_quote="60% chance")
STAMP = "2022-01-02T00:00:00Z"


def test_append_retry_hashes_and_mutation(tmp_path):
    path = tmp_path / "events.jsonl"
    append(path, [("claim", CLAIM)], recorded_at=STAMP)
    original = path.read_bytes()
    assert append(path, [("claim", CLAIM)]) == []
    assert path.read_bytes() == original
    events = read(path)
    assert list(by_speaker(events)) == ["A < B"]
    events[0]["payload"]["quote"] += " Changed."
    with pytest.raises(ValueError, match="SHA-256"):
        check(events)


def test_read_preserves_unicode_line_separators_in_quotes(tmp_path):
    path = tmp_path / "events.jsonl"
    claim = {**CLAIM, "quote": "I give it a 60% chance.\u2028New line.\u2029New paragraph."}
    events = append(path, [("claim", claim)], recorded_at=STAMP)
    assert read(path) == events


def test_append_separates_existing_record_without_final_newline(tmp_path):
    path = tmp_path / "events.jsonl"
    first, = append(path, [("claim", CLAIM)], recorded_at=STAMP)
    original = path.read_bytes().removesuffix(b"\n")
    path.write_bytes(original)
    assert append(path, [("claim", CLAIM)]) == []
    assert path.read_bytes() == original

    second, = append(path, [("claim", {**CLAIM, "statement": "Another launch."})], recorded_at=STAMP)
    assert path.read_bytes().startswith(original + b"\n")
    assert read(path) == [first, second]


def test_claim_revision_preserves_original_judgment(tmp_path):
    path = tmp_path / "events.jsonl"
    item, = append(path, [("claim", CLAIM)], recorded_at=STAMP)
    ref = item["sha256"]
    judgment = dict(claim=ref, verdict="true", judge="Editor",
                    evidence_url="https://example.org/release", reason="Released.")
    with pytest.raises(ValueError, match="before the target date"):
        append(path, [("judgment", judgment)], recorded_at="2020-12-31T00:00:00Z")
    first, = append(path, [("judgment", judgment)], recorded_at=STAMP)
    with pytest.raises(ValueError, match="latest judgment"):
        append(path, [("judgment", {**judgment, "verdict": "partial"})], recorded_at=STAMP)
    append(path, [("judgment", {**judgment, "verdict": "partial", "replaces": first["sha256"]}),
                  ("revision", {"replaces": ref, "claim": {**CLAIM, "statement": "Qualified statement."},
                                "reason": "Restored qualifier."})], recorded_at=STAMP)
    events = read(path)
    new, old = reversed(by_speaker(events)["A < B"])
    assert new[2] is None and old[2]["payload"]["verdict"] == "partial"
    assert old[3] == new[0]
    page = render(events)
    assert all(text in page for text in ("A &lt; B", "partial", "pending", "60% stated probability"))


def test_judgment_requires_the_full_utc_target_day_to_pass(tmp_path):
    path = tmp_path / "events.jsonl"
    item, = append(path, [("claim", CLAIM)], recorded_at="2020-12-31T00:00:00Z")
    judgment = dict(claim=item["sha256"], verdict="false", judge="Editor",
                    evidence_url="https://example.org/release", reason="Deadline passed.")
    with pytest.raises(ValueError, match="target date has ended"):
        append(path, [("judgment", judgment)], recorded_at="2021-01-02T00:30:00+01:00")
    assert read(path) == [item]
    assert len(append(path, [("judgment", judgment)], recorded_at="2021-01-02T00:00:00Z")) == 1


def test_cli_rejects_unquoted_probability_and_keyless_suggestions(tmp_path, monkeypatch):
    path, drafts = tmp_path / "events.jsonl", tmp_path / "drafts.jsonl"
    drafts.write_text(json.dumps({"kind": "claim", "payload": {**CLAIM, "probability_pct": 85}}))
    with pytest.raises(SystemExit, match="2"):
        main(["--ledger", str(path), "append", str(drafts)])
    assert not path.exists()
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="2"):
        main(["suggest", str(tmp_path / "nope"), "--model", "a/b"])


def test_published_ledger_and_timeline_agree():
    root = Path(__file__).resolve().parents[1]
    events = read(root / "data/events.jsonl")
    assert any(event["kind"] == "judgment" for event in events)
    speakers = by_speaker(events)
    assert any(judgment is None for claims in speakers.values() for _, _, judgment, _ in claims)
    assert (root / "timeline.html").read_text(encoding="utf-8") == render(events)


def test_render_refuses_to_overwrite_input_ledger(tmp_path, capsys):
    path = tmp_path / "events.jsonl"
    append(path, [("claim", CLAIM)], recorded_at=STAMP)
    original = path.read_bytes()
    alias = tmp_path / "alias.html"
    alias.hardlink_to(path)
    for output in (path, alias):
        with pytest.raises(SystemExit, match="2"):
            main(["--ledger", str(path), "render", str(output)])
        assert "Render output must not overwrite the input ledger" in capsys.readouterr().err
        assert path.read_bytes() == original
