import hashlib
import json
import re
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

CLAIM_REQUIRED = {"speaker", "speaker_type", "source_url", "published_on", "target_on",
                  "quote", "statement", "resolution_rule", "kind"}
CLAIM_OPTIONAL = {"probability_pct", "probability_quote", "target_basis", "legacy_id"}
KINDS = {"forecast", "target", "projection"}
VERDICTS = {"true", "false", "partial", "unresolvable"}
PROBABILITY = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*%")


def canonical(row):
    return json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def fingerprint(row):
    return hashlib.sha256(canonical(row).encode("utf-8")).hexdigest()


def day(value):
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Use a date in YYYY-MM-DD format")
    return parsed


def stamp(value):
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("Timestamp requires a timezone")
    return parsed.astimezone(timezone.utc)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fields(row, required, optional=()):
    if not required <= row.keys() or row.keys() - required - set(optional):
        raise ValueError(f"Invalid fields: expected {sorted(required)}, optional {sorted(optional)}")
    for key, value in row.items():
        if key != "probability_pct" and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"{key} must be nonempty text")


def public_url(value):
    url = urlsplit(value)
    if url.scheme not in {"https", "http"} or not url.hostname or url.username or url.password:
        raise ValueError("A public HTTP(S) URL without credentials is required")


def validate_claim(row):
    fields(row, CLAIM_REQUIRED, CLAIM_OPTIONAL)
    public_url(row["source_url"])
    if row["kind"] not in KINDS or day(row["target_on"]) <= day(row["published_on"]):
        raise ValueError("Use a supported claim kind and a target after publication")
    if len(row["quote"]) > 280:
        raise ValueError("Quotes must be short (at most 280 characters)")
    if "probability_pct" in row or "probability_quote" in row:
        pct, excerpt = row.get("probability_pct"), row.get("probability_quote")
        if (type(pct) not in (int, float) or not 0 <= pct <= 100 or not excerpt
                or excerpt not in row["quote"] or float(pct) not in
                {float(value) for value in PROBABILITY.findall(excerpt)}):
            raise ValueError("A stated probability requires its exact supporting excerpt and percentage")


def check(events):
    claims, known, superseded, judgments, withdrawn = {}, set(), set(), {}, set()
    for event in events:
        if set(event) != {"kind", "recorded_at", "payload", "sha256"}:
            raise ValueError("Invalid event envelope")
        at = stamp(event["recorded_at"])
        code = event["sha256"]
        if code in known or code != fingerprint({k: v for k, v in event.items() if k != "sha256"}):
            raise ValueError("Duplicate event or invalid SHA-256")
        known.add(code)
        kind, record = event["kind"], event["payload"]
        if kind in {"claim", "revision"}:
            claim = record if kind == "claim" else record["claim"]
            if kind == "revision":
                if set(record) != {"claim", "replaces", "reason"} or not record["reason"].strip():
                    raise ValueError("A revision requires the replacement claim and a reason")
                previous = record["replaces"]
                if previous not in claims or previous in superseded or previous in withdrawn:
                    raise ValueError("Revision must reference an earlier, unrevised and unretracted claim")
                if claim != claims[previous]:
                    superseded.add(previous)
            validate_claim(claim)
            if day(claim["published_on"]) > at.date():
                raise ValueError("Publication cannot follow the ledger timestamp")
            claims[code] = claim
        elif kind == "retraction":
            fields(record, {"claim", "reason"})
            target = record["claim"]
            if target not in claims or target in withdrawn:
                raise ValueError("Retraction must reference a known, unretracted claim")
            withdrawn.add(target)
        elif kind == "judgment":
            fields(record, {"claim", "verdict", "judge", "evidence_url", "reason"}, {"replaces"})
            target, previous = record["claim"], record.get("replaces")
            if target not in claims or target in withdrawn or record["verdict"] not in VERDICTS:
                raise ValueError("Judgment requires a known, unretracted claim and a supported verdict")
            if at.date() <= day(claims[target]["target_on"]):
                raise ValueError("Judgments cannot be recorded before the target date has ended (UTC)")
            public_url(record["evidence_url"])
            prior = judgments.get(target)
            if previous != prior:
                raise ValueError("A revised judgment must reference the latest judgment")
            judgments[target] = code
        else:
            raise ValueError(f"Unknown event kind: {kind}")
    return claims


def read(path):
    with Path(path).open(encoding="utf-8", newline="\n") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def append(path, drafts, *, recorded_at=None):
    path = Path(path)
    old = read(path) if path.exists() else []
    seen = {(event["kind"], canonical(event["payload"])) for event in old}
    additions = []
    for kind, payload in drafts:
        key = kind, canonical(payload)
        if key in seen:
            continue
        event = dict(kind=kind, recorded_at=recorded_at or now(), payload=payload)
        additions.append({**event, "sha256": fingerprint(event)})
        seen.add(key)
    claims = check(old + additions)
    if any(event["kind"] == "revision" and event["payload"]["claim"] == claims[event["payload"]["replaces"]]
           for event in additions):
        raise ValueError("A revision must change the claim")
    if additions:
        with path.open("a+b") as stream:
            if stream.seek(0, 2):
                stream.seek(-1, 2)
                if stream.read(1) != b"\n":
                    stream.write(b"\n")
            stream.write("".join(canonical(event) + "\n" for event in additions).encode("utf-8"))
    return additions


def by_speaker(events):
    claims = check(events)
    groups, latest, replaced = defaultdict(list), {}, {}
    for event in events:
        code, record = event["sha256"], event["payload"]
        if event["kind"] == "judgment":
            latest[record["claim"]] = event
        elif event["kind"] == "revision" and record["claim"] != claims[record["replaces"]]:
            replaced[record["replaces"]] = code
    for code, claim in sorted(claims.items(), key=lambda pair: pair[1]["published_on"], reverse=True):
        groups[claim["speaker"]].append((code, claim, latest.get(code), replaced.get(code)))
    return dict(sorted(groups.items(), key=lambda pair: pair[0].casefold()))


def retractions(events):
    return {e["payload"]["claim"]: e["payload"]["reason"] for e in events if e["kind"] == "retraction"}
