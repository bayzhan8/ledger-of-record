# Ledger of Record

What people said about the future, and what actually happened.

[![Ledger of Record reader showing archive totals, filters, and original quotes](docs/assets/ledger-light.webp)](views/README.md)

**Archive snapshot:** 238 visible claims · 97 speaker labels · 144 original sources

[By speaker](views/by-speaker.md) · [By topic](views/by-topic.md) · [By verdict](views/by-status.md) · [Upcoming](views/upcoming.md) · [By year](views/by-year.md)

- Read the exact quote, who said it, and when the claim was due.
- Follow the evidence behind each verdict. Unjudged claims stay pending.
- Inspect corrections and retractions without losing the original record.

<details>
<summary>Dark mode and mobile previews</summary>

| Dark mode | Mobile |
| --- | --- |
| ![Ledger reader in dark mode](docs/assets/ledger-dark.webp) | <img src="docs/assets/ledger-mobile.webp" width="220" alt="Ledger reader at mobile width"> |

</details>

## Quick start

Browse the [GitHub views](views/README.md) without installing anything. To verify or rebuild the standalone reader with Python 3.11+:

```sh
python -m ledger_of_record verify
python -m ledger_of_record render timeline.html
```

[Project guide](docs/guide.md) · [Inclusion standard](docs/guide.md#inclusion-standard) · [Collection notes](docs/collection.md) · [Raw ledger](data/events.jsonl)
