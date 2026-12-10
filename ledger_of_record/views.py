import re
from collections import Counter, defaultdict

from .ledger import by_speaker
from .timeline import STATUSES, link
from .topics import claim_topics


PAGES = {
    "by-speaker.md": "By speaker",
    "by-topic.md": "By topic",
    "by-status.md": "By status",
    "upcoming.md": "Upcoming and unresolved",
    "by-year.md": "By year",
}
BADGES = dict(true="✅", partial="🟡", false="❌", pending="⏳", unresolvable="⚪")


def plain(value):
    return re.sub(r"[&<>\\`*_~|\[\]#!{}():+\-.=]", lambda m: f"&#{ord(m[0])};", " ".join(value.split()))


def status(row):
    return row[2]["payload"]["verdict"] if row[2] else "pending"


def nav(current):
    pages = {"README.md": "Overview", **PAGES}
    return " · ".join(f"[{label}]({name})" for name, label in pages.items() if name != current)


def card(row, prefix="", heading="###"):
    code, claim, judgment, replacement = row
    anchor = prefix + code
    lines = [
        f'<a name="{anchor}"></a>',
        "",
        f"{heading} {plain(claim['statement'])}",
        "",
        f"{plain(claim['speaker'])} · {claim['published_on']} · target {claim['target_on']} "
        f"· {claim['kind']} · **{BADGES[status(row)]} {status(row)}** · [Permalink](#{anchor})",
        "",
        "<details>",
        "<summary>Exact quote, resolution rule and evidence</summary>",
        "",
        f"> {plain(claim['quote'])}",
        "",
        link(claim["source_url"], "Original source"),
    ]
    if "probability_pct" in claim:
        lines[-1] += f" · {claim['probability_pct']:g}% stated probability"
    lines += ["", f"**Resolution rule:** {plain(claim['resolution_rule'])}"]
    if judgment:
        record = judgment["payload"]
        lines += ["", f"{link(record['evidence_url'], 'Evidence')} · "
                  f"{plain(record['reason'])} — {plain(record['judge'])}"]
    if replacement:
        lines += ["", f"[Revised claim](by-speaker.md#{replacement}); judgments do not carry over."]
    lines += ["", "</details>"]
    return "\n".join(lines)


def render_views(events):
    speakers = by_speaker(events)
    rows = [row for claims in speakers.values() for row in claims]
    counts = Counter(map(status, rows))
    topics, statuses, issued, due = (defaultdict(list) for _ in range(4))
    for row in rows:
        _, claim, _, _ = row
        for topic in claim_topics(claim):
            topics[topic].append(row)
        statuses[status(row)].append(row)
        issued[claim["published_on"][:4]].append(row)
        due[claim["target_on"][:4]].append(row)

    def section(title, groups, *, compact=False, topic=False):
        parts = [f"## {title}"] if title else []
        for label, members in groups.items():
            heading = "###" if title else "##"
            parts.append(f"{heading} {plain(label)} ({len(members)})")
            if compact:
                parts.append("| Target | Claim | Status |\n| --- | --- | --- |\n" + "\n".join(
                    f"| {row[1]['target_on']} | [{plain(row[1]['statement'])}](#{row[0]}) | "
                    f"{BADGES[status(row)]} {status(row)} |" for row in members))
            else:
                prefix = re.sub(r"[^a-z]+", "-", label.lower()) + "-" if topic else ""
                parts.extend(card(row, prefix, heading + "#") for row in members)
        return "\n\n".join(parts)

    def target_order(row):
        return row[1]["target_on"], row[1]["published_on"], row[0]

    overview = [
        f"**{len(rows)} claim versions** from **{len(speakers)} speaker labels** "
        f"and **{len({row[1]['source_url'] for row in rows})} original claim sources**.",
        "| Status | Count |\n| --- | ---: |\n" + "\n".join(
            f"| {BADGES[label]} {label.title()} | {counts[label]} |" for label in STATUSES),
        "Counts include superseded versions. Pending means no judgment is recorded; "
        "it does not mean wrong. These selected claims are not a ranking.",
        "[Raw JSONL](../data/events.jsonl) · [Source registry](../data/source-registry.csv) "
        "· [Live HTML timeline](https://bayzhan8.github.io/ledger-of-record/)",
    ]
    bodies = {
        "README.md": "\n\n".join(overview),
        "by-speaker.md": section("", speakers),
        "by-topic.md": (
            "Topics are assigned by transparent keyword rules. A claim can appear under multiple topics.\n\n"
            + section("", dict(sorted(topics.items())), topic=True)
        ),
        "by-status.md": section("", {key.title(): statuses[key] for key in STATUSES}),
        "upcoming.md": (
            "All pending versions, soonest target first. Past targets without a judgment remain listed.\n\n"
            + section("", {"Pending": sorted(statuses["pending"], key=target_order)})
        ),
        "by-year.md": "\n\n".join([
            section("Target year", {year: sorted(due[year], key=target_order) for year in sorted(due)},
                    compact=True),
            section("Publication year", {year: issued[year] for year in sorted(issued, reverse=True)}),
        ]),
    }
    pages = {"README.md": "Ledger views", **PAGES}
    summary = " · ".join(f"{BADGES[label]} {counts[label]} {label}" for label in STATUSES)
    return {page: f"# {pages[page]}\n\n{nav(page)}\n\n"
            + (f"**{len(rows)} claim versions** · {summary}\n\n" if page != "README.md" else "")
            + f"{body.rstrip()}\n"
            for page, body in bodies.items()}
