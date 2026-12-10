# Ledger of Record

What did someone predict, when did they say it, and what happened? Keep the exact words and a public link, then append an evidence-linked judgment when the target date passes. If a prediction or judgment needs correcting, preserve the earlier version. [Balaji's proposal and its limits](docs/balaji-accountability.md) explain the inspiration.

Browse the ledger directly on GitHub: [overview](views/README.md), [by speaker](views/by-speaker.md), [by topic](views/by-topic.md), [by status](views/by-status.md), [upcoming and unresolved](views/upcoming.md), or [by year](views/by-year.md).

Open the [live HTML timeline](https://bayzhan8.github.io/ledger-of-record/) after GitHub Pages is configured, or download [timeline.html](timeline.html) for offline use. The [raw JSONL events](data/events.jsonl), [source registry](data/source-registry.csv), and [collection notes](docs/collection.md) are also available.

## Run locally

Python 3.11+, no runtime dependencies, no model key needed. From this repository:

```sh
python -m ledger_of_record verify
python -m ledger_of_record speakers
python -m ledger_of_record render timeline.html
python -m ledger_of_record views
python -m ledger_of_record --ledger data/events.jsonl append drafts.jsonl
```

Open the generated HTML locally. Use one writer at a time. `verify` checks formatting, content hashes, dates and references; it cannot verify whether an excerpt is faithful or a verdict is right.

After appending events, regenerate both the HTML timeline and Markdown views. To publish the HTML, a repository maintainer selects **Settings → Pages → Build and deployment → Source → GitHub Actions**. The Pages workflow deploys the checked-in timeline from `main`; it can also be dispatched manually from `main`.

## Editorial rules

- Collect only attributable, dated, testable public statements. Keep the short exact excerpt and original URL; no bulk transcripts, paywall bypass, or scraped private material. Keep raw working material in ignored `archive-data/`.
- Use the actual publication date and write down how the outcome can be checked. Document inferred target dates and preserve conditions. Separate predictions, targets, and projections. Don't infer private motives.
- A probability is optional and must be explicitly stated by the speaker for the claim. Other percentages and extraction confidence are not probabilities. Read the source and judgment evidence before appending. If the evidence is missing, leave the claim pending; if permanent ambiguity prevents a verdict, document why.
- No prediction-market sources, money, tokens, or single-number speaker rankings. This is a retrospective, selective record, not an estimate of anyone's forecasting skill.

## Event format

Drafts are JSONL with `kind` and `payload`. The CLI adds a UTC recording timestamp and hashes the envelope (minus `sha256`) using SHA-256 of sorted, compact UTF-8 JSON.

- **claim:** `speaker`, `speaker_type`, `source_url`, `published_on`, `target_on`, `quote` (maximum 280 characters), `statement`, `resolution_rule`, and `kind` (`forecast`, `target`, or `projection`). Optional: `target_basis` and a paired `probability_pct` and `probability_quote`.
- **revision:** `replaces` (prior claim hash), a complete replacement `claim`, and `reason`. Old verdicts remain attached to the version they judged.
- **judgment:** `claim` (claim hash), `verdict` (`true`, `false`, `partial`, or `unresolvable`), `judge`, `evidence_url`, and `reason`. Record judgments only after the target day ends in UTC. A revised judgment also supplies `replaces` (the latest judgment hash). No judgment means pending, even after the target date.

An optional `suggest` command sends a local public excerpt to a model you specify via OpenRouter only if `OPENROUTER_API_KEY` is set. It returns draft notes, never writes the ledger, and requires manual fact checking.
