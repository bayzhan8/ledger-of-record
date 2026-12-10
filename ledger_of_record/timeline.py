from html import escape

from .ledger import by_speaker


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def render(events):
    sections = []
    groups = by_speaker(events)
    for index, (speaker, claims) in enumerate(groups.items(), 1):
        cards = []
        for code, claim, judgment, replacement in claims:
            record = judgment["payload"] if judgment else None
            status = record["verdict"] if record else "pending"
            details = (f'<p>{escape(record["reason"])} · {link(record["evidence_url"], "Evidence")} · '
                       f'{escape(record["judge"])}</p>' if record else "")
            if replacement:
                details += f'<p>{link("#" + replacement, "Revised claim")}; judgments do not carry over.</p>'
            confidence = (f'{claim["probability_pct"]:g}% stated probability'
                          if "probability_pct" in claim else "No explicit probability on record")
            cards.append(f'<article id="{code}"><h3>{escape(claim["statement"])}</h3>'
                         f'<p>{escape(claim["published_on"])} · target {escape(claim["target_on"])} · '
                         f'{escape(claim["kind"])} · <strong>{status}</strong></p>'
                         f'<blockquote>{escape(claim["quote"])}</blockquote>'
                         f'<p>{link(claim["source_url"], "Original source")} · {confidence}</p>'
                         f'<p>{escape(claim["resolution_rule"])}</p>{details}'
                         f'<p>{link("#" + code, "Permalink")}</p></article>')
        sections.append(f'<section id="speaker-{index}"><h2>{escape(speaker)}</h2>{"".join(cards)}</section>')
    index = " · ".join(link(f"#speaker-{i}", speaker) for i, speaker in enumerate(groups, 1))
    return ("""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Ledger of Record — Prediction timelines</title>
<style>body{max-width:70ch;margin:2rem auto;padding:0 1rem;background:#faf9f4;color:#252520;font:1rem/1.6 system-ui}a{color:#164978}section{margin-top:3rem}article{border-top:1px solid #999;padding:0 0 1rem}blockquote{margin-left:0;padding-left:1rem;border-left:3px solid #777}</style>
<main><h1>Ledger of Record</h1><p>Selected public predictions, not a ranking. Pending does not mean wrong.</p>
""" + f"<nav aria-label='Speakers'>{index}</nav>{''.join(sections)}</main></html>\n")
