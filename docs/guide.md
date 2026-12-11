# Ledger of Record guide

Predictions about technology are easy to make and hard to revisit. This ledger keeps the original words, the date and deadline, and the evidence for what happened. It covers AI, startups, compute, operations research, energy, and other frontier technologies.

Browse the ledger directly on GitHub: [overview](../views/README.md), [by speaker](../views/by-speaker.md), [by topic](../views/by-topic.md), [by status](../views/by-status.md), [upcoming and unresolved](../views/upcoming.md), or [by year](../views/by-year.md).

Open the [HTML reader](https://bayzhan8.github.io/ledger-of-record/) after Pages is configured, or download [timeline.html](../timeline.html) for offline use. The [raw event log](../data/events.jsonl), [source registry](../data/source-registry.csv), and [collection notes](collection.md) are public.

## How to read a claim

Start with the **quote and source**. The statement below it says what the editor understood to be testable; the **resolution rule** says what evidence to look for. The target date is not the recording date. A **forecast** is an expectation, a **target** is an intended milestone, and a **projection** depends on a defined method or scenario. We record a probability only when the speaker gives one.

After the target day ends in UTC, an editor can append a judgment with a link and a reason. **True** means the evidence supports the claim under its rule; **false** means it contradicts it; **partial** means only part held. **Unresolvable** means a documented obstacle prevents a verdict. **Pending** means no judgment has been recorded, even if the date has passed. Corrections are appended, not substituted.

This is a selected, partly retrospective archive. It cannot rank speakers or measure their overall accuracy. A hash protects against undetected edits within a checked history; it does not prove authorship or truth. [The note on Balaji Srinivasan's proposal](balaji-accountability.md) explains the distinction.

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

## Contribute

### Inclusion standard

Include a **substantive, consequential forward-looking claim by a named, high-signal speaker**. Attribute it to someone with relevant responsibility or expertise, not a host summarizing a guest or an unnamed contributor. For official projections, the named issuer is the accountable source. The outcome should matter beyond routine administration or release logistics: exclude comment-period deadlines, event dates, minor feature previews, and undated aspirations without a checkable window.

Quote a **full sentence** verbatim from the public source. Include enough context to preserve conditions and uncertainty; don't turn a possibility into a confident forecast. A statement can be interesting but still unsuitable if there is no defensible deadline or no way to tell what happened. Repair an incomplete quotation with a revision from the same source; retract a record with an editorial reason when it does not qualify. The timeline and speaker view offer a disclosure for retracted records; default totals exclude them.

- Start with a signed or bylined essay, original interview transcript, technical roadmap, or statistical release. Choose a concrete claim with an attributable speaker and a testable outcome. A source can be worth following without having made a claim that belongs here. Keep a short exact excerpt and the original URL; no bulk transcripts, paywall bypass, or private material. Keep raw working material in ignored `archive-data/`.
- Use the actual publication date and write down how the outcome can be checked. Document inferred target dates and preserve conditions. Separate predictions, targets, and projections. Don't infer private motives.
- A probability is optional and must be explicitly stated by the speaker for the claim. Other percentages and extraction confidence are not probabilities. Read the source and judgment evidence before appending. If the evidence is missing, leave the claim pending; if permanent ambiguity prevents a verdict, document why.
- No prediction-market sources, money, tokens, or single-number speaker rankings. This is a retrospective, selective record, not an estimate of anyone's forecasting skill.

## Event format

Drafts are JSONL with `kind` and `payload`. The CLI adds a UTC recording timestamp and hashes the envelope (minus `sha256`) using SHA-256 of sorted, compact UTF-8 JSON.

- **claim:** `speaker`, `speaker_type`, `source_url`, `published_on`, `target_on`, `quote` (maximum 280 characters), `statement`, `resolution_rule`, and `kind` (`forecast`, `target`, or `projection`). Optional: `target_basis` and a paired `probability_pct` and `probability_quote`.
- **revision:** `replaces` (prior claim hash), a changed replacement `claim`, and `reason`. Only the latest version appears by default. Old versions and their verdicts remain available in the speaker view and timeline archives.
- **retraction:** `claim` (the claim version's hash) and `reason`. Retraction withdraws the record from default presentation without deleting the quote or earlier judgments. It is not a verdict.
- **judgment:** `claim` (claim hash), `verdict` (`true`, `false`, `partial`, or `unresolvable`), `judge`, `evidence_url`, and `reason`. Record judgments only after the target day ends in UTC. A revised judgment also supplies `replaces` (the latest judgment hash). No judgment means pending, even after the target date.

An optional `suggest` command sends a local public excerpt to a model you specify via OpenRouter only if `OPENROUTER_API_KEY` is set. It returns draft notes, never writes the ledger, and requires manual fact checking.
