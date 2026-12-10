import json
from pathlib import Path

import pytest

from ledger_of_record.__main__ import main
from ledger_of_record.ledger import append, by_speaker, canonical, check, fingerprint, read, retractions
from ledger_of_record.timeline import render
from ledger_of_record.topics import claim_topics
from ledger_of_record.views import render_views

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
    assert 'data-status="partial" data-year="2020" data-speaker="A &lt; B"' in page
    assert 'id="filter-form"' in page
    assert 'id="search"' in page
    assert 'id="speakers"' in page and '>1 pending<' in page
    assert 'data-superseded hidden' in page and 'Show superseded (1)' in page
    views = render_views(events)
    assert "The project launches." not in views["by-status.md"] and new[0] in views["upcoming.md"]
    default, archive = views["by-speaker.md"].split("<summary>Show 1 superseded versions</summary>")
    assert old[0] not in default and old[0] in archive
    assert 'card.dataset.speaker, card.dataset.topics' in page
    assert r'.split(/\s+/)' in page
    assert 'terms.every(term => content.includes(term))' in page


def test_superseded_markdown_permalinks_survive_topic_and_status_changes(tmp_path):
    path = tmp_path / "events.jsonl"
    original, = append(path, [("claim", dict(CLAIM, statement="A fusion reactor launches."))],
                       recorded_at=STAMP)
    first, = append(path, [("revision", dict(replaces=original["sha256"], reason="Clarified.",
                    claim=dict(CLAIM, statement="A new GPU chip launches.")))], recorded_at=STAMP)
    current, = append(path, [("revision", dict(replaces=first["sha256"], reason="Clarified.",
                    claim=dict(CLAIM, statement="A different GPU chip launches.")))], recorded_at=STAMP)
    append(path, [("judgment", dict(claim=current["sha256"], verdict="true", judge="Editor",
                                    evidence_url="https://example.org/release", reason="Released."))],
           recorded_at=STAMP)
    views = render_views(read(path))
    for old in (original, first):
        code = old["sha256"]
        for page in ("by-status.md", "by-year.md", "upcoming.md"):
            assert views[page].count(f'<a name="{code}"></a>') == 1
    assert f'<a name="energy-and-fusion-{original["sha256"]}"></a>' in views["by-topic.md"]
    assert f'(by-speaker.md#{current["sha256"]})' in views["by-topic.md"]
    assert f'(by-speaker.md#{current["sha256"]})' in views["upcoming.md"]


def test_new_no_op_revision_is_rejected_but_historical_prefix_is_valid(tmp_path):
    path = tmp_path / "events.jsonl"
    original, = append(path, [("claim", CLAIM)], recorded_at=STAMP)
    payload = dict(replaces=original["sha256"], claim=CLAIM, reason="No change.")
    with pytest.raises(ValueError, match="must change"):
        append(path, [("revision", payload)], recorded_at=STAMP)
    legacy = dict(kind="revision", recorded_at=STAMP, payload=payload)
    code = fingerprint(legacy)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(canonical(dict(legacy, sha256=code)) + "\n")
    assert code in check(read(path))
    assert by_speaker(read(path))[CLAIM["speaker"]][0][3] is None
    append(path, [("retraction", {"claim": code, "reason": "Duplicate."})], recorded_at=STAMP)
    assert original["sha256"] in render_views(read(path))["upcoming.md"]
    assert code not in render_views(read(path))["upcoming.md"]


def test_judgment_requires_the_full_utc_target_day_to_pass(tmp_path):
    path = tmp_path / "events.jsonl"
    item, = append(path, [("claim", CLAIM)], recorded_at="2020-12-31T00:00:00Z")
    judgment = dict(claim=item["sha256"], verdict="false", judge="Editor",
                    evidence_url="https://example.org/release", reason="Deadline passed.")
    with pytest.raises(ValueError, match="target date has ended"):
        append(path, [("judgment", judgment)], recorded_at="2021-01-02T00:30:00+01:00")
    assert read(path) == [item]
    assert len(append(path, [("judgment", judgment)], recorded_at="2021-01-02T00:00:00Z")) == 1


def test_retractions_preserve_history_and_hide_default_records(tmp_path):
    path = tmp_path / "events.jsonl"
    item, = append(path, [("claim", CLAIM)], recorded_at=STAMP)
    code = item["sha256"]
    judgment = dict(claim=code, verdict="true", judge="Editor",
                    evidence_url="https://example.org/release", reason="Released.")
    append(path, [("judgment", judgment)], recorded_at=STAMP)
    before = path.read_bytes()
    with pytest.raises(ValueError, match="known, unretracted"):
        append(path, [("retraction", {"claim": "unknown", "reason": "Out of scope."})], recorded_at=STAMP)
    reason = "Routine & administrative."
    append(path, [("retraction", {"claim": code, "reason": reason})], recorded_at=STAMP)
    with pytest.raises(ValueError, match="known, unretracted"):
        append(path, [("retraction", {"claim": code, "reason": "Duplicate."})], recorded_at=STAMP)
    assert path.read_bytes().startswith(before)
    events = read(path)
    assert retractions(events) == {code: reason}
    assert by_speaker(events)["A < B"][0][2]["payload"] == judgment
    page = render(events)
    assert 'data-retracted hidden>' in page and 'Show retracted (1)' in page
    assert '0 shown' in page and 'Routine &amp; administrative' in page
    views = render_views(events)
    assert code not in views["by-status.md"] and code not in views["upcoming.md"]
    speaker, archive = views["by-speaker.md"].split('<details id="retracted">')
    assert code not in speaker and code in archive and "Retraction reason:" in archive


def test_speakers_export_excludes_retracted_versions(tmp_path, capsys):
    path = tmp_path / "events.jsonl"
    active, withdrawn, only_withdrawn = append(path, [
        ("claim", CLAIM),
        ("claim", dict(CLAIM, statement="A withdrawn claim.")),
        ("claim", dict(CLAIM, speaker="Only withdrawn")),
    ], recorded_at=STAMP)
    append(path, [("retraction", {"claim": item["sha256"], "reason": "Out of scope."})
                  for item in (withdrawn, only_withdrawn)], recorded_at=STAMP)

    assert main(["--ledger", str(path), "speakers"]) == 0
    speakers = json.loads(capsys.readouterr().out)
    assert list(speakers) == [CLAIM["speaker"]]
    assert [row[0] for row in speakers[CLAIM["speaker"]]] == [active["sha256"]]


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
    for name, body in render_views(events).items():
        assert (root / "views" / name).read_text(encoding="utf-8") == body


def test_timeline_uses_monospace_headings():
    assert 'h1,h2,h3,.speaker-index summary{font-family:var(--mono)}' in render([])


def test_views_group_claims_and_preserve_evidence(tmp_path):
    path = tmp_path / "events.jsonl"
    late, judged, early = append(path, [
        ("claim", {**CLAIM, "statement": "The AI solver launches.", "target_on": "2030-02-01"}),
        ("claim", CLAIM),
        ("claim", {**CLAIM, "statement": "Expansion launches.", "target_on": "2029-02-01"}),
    ], recorded_at=STAMP)
    append(path, [("judgment", dict(claim=judged["sha256"], verdict="true", judge="Editor",
                                   evidence_url="https://example.org/release", reason="Released."))],
           recorded_at=STAMP)
    output = tmp_path / "views"
    assert main(["--ledger", str(path), "views", str(output)]) == 0
    topics = (output / "by-topic.md").read_text()
    assert f'#ai-{late["sha256"]}' in topics
    assert f'#operations-research-{late["sha256"]}' in topics
    statuses = (output / "by-status.md").read_text()
    assert "## True (1)" in statuses
    assert "**True**" in statuses
    assert "<details>" in statuses
    assert '[Permalink](#' + judged["sha256"] + ')' in statuses
    assert '<a href="https://example.org/release">Evidence</a>' in statuses
    upcoming = (output / "upcoming.md").read_text()
    assert judged["sha256"] not in upcoming
    assert upcoming.index(early["sha256"]) < upcoming.index(late["sha256"])
    year = (output / "by-year.md").read_text()
    assert "## Target year\n\n### 2021 (1)" in year
    assert "## Publication year\n\n### 2020 (3)" in year
    assert "A &#60; B" in year


def test_views_refuses_to_overwrite_input_ledger(tmp_path, capsys):
    path = tmp_path / "by-year.md"
    append(path, [("claim", CLAIM)], recorded_at=STAMP)
    original = path.read_bytes()
    with pytest.raises(SystemExit, match="2"):
        main(["--ledger", str(path), "views", str(tmp_path)])
    assert "Views output must not overwrite the input ledger" in capsys.readouterr().err
    assert path.read_bytes() == original
    assert not (tmp_path / "README.md").exists()


def test_views_refuses_to_overwrite_handwritten_readme(tmp_path, capsys, monkeypatch):
    ledger = tmp_path / "events.jsonl"
    append(ledger, [("claim", CLAIM)], recorded_at=STAMP)
    readme = tmp_path / "README.md"
    readme.write_text("# Handwritten README\n")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="2"):
        main(["--ledger", str(ledger), "views", "."])
    assert "must not overwrite a non-generated file" in capsys.readouterr().err
    assert readme.read_text() == "# Handwritten README\n"
    assert not (tmp_path / "by-speaker.md").exists()


@pytest.mark.parametrize(("speaker", "statement", "quote", "topic"), [
    ("IBM", "A processor ships.", "Kookaburra launches.", "Quantum"),
    ("IBM", "A processor ships.", "Cockatoo launches.", "Quantum"),
    ("Google", "A headset ships.", "Android XR arrives.", "AR and VR"),
    ("Hyundai", "Atlas deploys.", "The factory will use Atlas.", "Robotics and autonomous vehicles"),
    ("A", "A new system.", "A quantum processor.", "Quantum"),
])
def test_topics_include_product_names_and_original_quotes(speaker, statement, quote, topic):
    assert topic in claim_topics({"speaker": speaker, "statement": statement, "quote": quote})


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
