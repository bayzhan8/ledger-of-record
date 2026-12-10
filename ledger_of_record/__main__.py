import argparse
import json
from pathlib import Path

from .ledger import append, by_speaker, check, read, retractions
from .suggest import suggest
from .timeline import render
from .views import GENERATED, render_views


def main(argv=None):
    parser = argparse.ArgumentParser(description="Record and review public predictions")
    parser.add_argument("--ledger", type=Path, default=Path("data/events.jsonl"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("verify", help="check hashes and references")
    commands.add_parser("speakers", help="print per-speaker records, excluding retractions")
    ingest = commands.add_parser("append", help="append manually reviewed JSONL drafts")
    ingest.add_argument("drafts", type=Path)
    html = commands.add_parser("render", help="build an offline HTML timeline")
    html.add_argument("output", type=Path)
    markdown = commands.add_parser("views", help="build GitHub-readable Markdown views")
    markdown.add_argument("output", type=Path, nargs="?", default=Path("views"))
    draft = commands.add_parser("suggest", help="suggest claims from a local public excerpt (no automatic appending)")
    draft.add_argument("excerpt", type=Path)
    draft.add_argument("--model", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "suggest":
            print(suggest(args.excerpt, args.model))
            return 0
        if args.command == "append":
            drafts = read(args.drafts)
            if any(set(row) != {"kind", "payload"} for row in drafts):
                raise ValueError("Drafts must have kind and payload, without hashes or timestamps")
            added = append(args.ledger, ((row["kind"], row["payload"]) for row in drafts))
            print(f"{len(added)} events appended")
            return 0
        events = read(args.ledger)
        if args.command == "verify":
            print(f"{len(events)} valid events; {len(check(events))} claim versions")
        elif args.command == "speakers":
            withdrawn = retractions(events)
            speakers = {}
            for speaker, claims in by_speaker(events).items():
                visible = [row for row in claims if row[0] not in withdrawn and not row[3]]
                if visible:
                    speakers[speaker] = visible
            print(json.dumps(speakers, ensure_ascii=False, indent=2))
        elif args.command == "views":
            pages = render_views(events)
            outputs = {args.output / name: body for name, body in pages.items()}
            if any(path.exists() and path.samefile(args.ledger) for path in outputs):
                raise ValueError("Views output must not overwrite the input ledger")
            for path in outputs:
                if path.is_symlink() or path.exists() and not path.is_file():
                    raise ValueError(f"Views output is not a regular file: {path}")
                if path.exists():
                    with path.open(encoding="utf-8") as current:
                        if current.readline().rstrip("\n") != GENERATED:
                            raise ValueError(f"Views output must not overwrite a non-generated file: {path}")
            args.output.mkdir(parents=True, exist_ok=True)
            for path, body in outputs.items():
                path.write_text(body, encoding="utf-8")
            print(f"{len(outputs)} Markdown views written to {args.output}")
        else:
            if args.output.exists() and args.output.samefile(args.ledger):
                raise ValueError("Render output must not overwrite the input ledger")
            args.output.write_text(render(events), encoding="utf-8")
            print(args.output)
        return 0
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
