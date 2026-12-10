import argparse
from pathlib import Path

from ledger_of_record.ledger import append, read


EXCLUDED = {"Ray Kurzweil", "Sam Broner", "Mason Hall", "Transcript speaker not verified",
            "Attribution not independently verified"}


def import_legacy(path, output):
    events = read(path)
    claims = {}
    for event in events:
        if event["type"] != "claim":
            continue
        row = event["record"]
        if row["speaker"] in EXCLUDED:
            continue
        claims[row["id"]] = dict(
            legacy_id=row["id"], speaker=row["speaker"], speaker_type=row.get("speaker_type") or "unknown",
            source_url=row["source_url"], published_on=row["date_said"], target_on=row["target_date"],
            quote=row["quote"], statement=row["claim"],
            target_basis=row.get("target_date_basis") or "Target date supplied by the original editor.",
            resolution_rule="Evaluate the statement by its target date, preserving the quoted qualifiers.",
            kind="projection" if row["speaker"] in {"IEA", "EIA"} else "forecast",
        )
    append(output, (("claim", claim) for claim in claims.values()))
    refs = {event["payload"]["legacy_id"]: event["sha256"] for event in read(output)
            if event["kind"] == "claim" and "legacy_id" in event["payload"]}
    judgments = []
    for event in events:
        if event["type"] != "judgment":
            continue
        row = event["record"]
        if row["claim_id"] not in refs or row["status"] not in {"true", "false", "partial"}:
            continue
        judgments.append(("judgment", dict(claim=refs[row["claim_id"]], verdict=row["status"],
                                           judge=row["judged_by"], evidence_url=row["evidence_url"],
                                           reason=row["rationale"])))
    append(output, judgments)


def main():
    parser = argparse.ArgumentParser(description="Import reviewed Foresight accountability exports")
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    import_legacy(args.input, args.output)


if __name__ == "__main__":
    main()
