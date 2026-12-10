from collections import Counter
from html import escape

from .ledger import by_speaker
from .topics import claim_topics


STATUSES = ("true", "partial", "false", "pending", "unresolvable")


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def select(name, caption, choices):
    options = "".join(f'<option value="{escape(value)}">{escape(value)}</option>' for value in choices)
    return f'<label>{caption}<select id="{name}"><option value="">All</option>{options}</select></label>'


def render(events):
    groups = by_speaker(events)
    cards, topics, years, sources = [], set(), set(), set()
    counts = Counter()
    for speaker, claims in groups.items():
        for code, claim, judgment, replacement in claims:
            record = judgment["payload"] if judgment else None
            status = record["verdict"] if record else "pending"
            tags = claim_topics(claim)
            year = claim["published_on"][:4]
            topics.update(tags)
            years.add(year)
            sources.add(claim["source_url"])
            counts[status] += 1
            details = (f'<p>{link(record["evidence_url"], "Evidence")} · {escape(record["reason"])} '
                       f'— {escape(record["judge"])}</p>' if record else "")
            if replacement:
                details += f'<p>{link("#" + replacement, "Revised claim")}; judgments do not carry over.</p>'
            confidence = (f'{claim["probability_pct"]:g}% stated probability'
                          if "probability_pct" in claim else "No explicit probability on record")
            cards.append(
                f'<article id="{code}" data-status="{status}" data-year="{year}" '
                f'data-speaker="{escape(speaker)}" data-topics="{escape("|".join(tags))}">'
                f'<header><span class="badge {status}">{status}</span> '
                f'<span>{escape(claim["kind"])} · due {escape(claim["target_on"])}</span></header>'
                f'<h2>{escape(claim["statement"])}</h2> '
                f'<p class="byline">{escape(speaker)} · {escape(claim["published_on"])}</p> '
                f'<p class="tags">{" · ".join(escape(tag) for tag in tags)}</p>'
                f'<blockquote>{escape(claim["quote"])}</blockquote>'
                f'<p class="links">{link(claim["source_url"], "Original source")} · {link("#" + code, "Permalink")}</p>'
                f'<details><summary>Resolution and evidence</summary>'
                f'<p>{confidence}</p><p>{escape(claim["resolution_rule"])}</p>{details}</details></article>'
            )
    chart = "".join(
        f'<span class="{status}" style="flex:{counts[status]}"></span>'
        for status in STATUSES if counts[status]
    )
    legend = "".join(
        f'<li><span class="dot {s}"></span>{s.title()} <strong>{counts[s]}</strong></li>' for s in STATUSES
    )
    stats = "".join(f'<div><strong>{value}</strong><span>{label}</span></div>' for value, label in [
        (len(cards), "Claim versions"), (len(groups), "Speaker labels"), (len(sources), "Original sources")
    ])
    controls = (
        '<label class="search">Search<input id="search" type="search" placeholder="Search the ledger…"></label>'
        + select("speaker", "Speaker", groups)
        + select("topic", "Topic", sorted(topics))
        + select("status", "Status", STATUSES)
        + select("year", "Publication year", sorted(years, reverse=True))
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ledger of Record — Public predictions</title>
<style>{STYLE}</style>
</head>
<body>
<main>
<section class="masthead">
<p class="eyebrow">A PUBLIC PREDICTION ARCHIVE</p>
<h1>Ledger of Record</h1>
<p class="intro">What did people predict, and what happened? Browse dated claims, exact quotes, and evidence-linked outcomes across frontier technology.</p>
<div class="stats">{stats}</div>
<div class="chart" aria-hidden="true">{chart}</div>
<ul class="legend" aria-label="Status breakdown">{legend}</ul>
<p class="note">Selected claim versions, not a ranking. Pending means no judgment has been recorded.</p>
</section>
<section id="explore" aria-labelledby="explore-title">
<div class="section-head"><h2 id="explore-title">Explore the ledger</h2>
<p id="result-count" aria-live="polite">{len(cards)} shown</p></div>
<form id="filter-form" hidden>{controls}<button type="reset">Clear</button></form>
<p id="empty" hidden>No matching claims. Try clearing the filters.</p>
<div class="cards">{"".join(cards)}</div>
</section>
</main>
<script>{SCRIPT}</script>
</body>
</html>
"""


STYLE = """
:root{color-scheme:light;--ink:#152438;--muted:#4c5d71;--line:#dbe3eb;--accent:#165d85;--paper:#f1f5f9;--surface:#fff}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:var(--paper);color:var(--ink);font:1rem/1.5 system-ui,sans-serif}
main{width:min(75rem,100% - 2.5rem);margin:2.5rem auto 4rem}
a{color:var(--accent);text-underline-offset:.19em}
.masthead{padding:clamp(1.25rem,4vw,3.5rem);border-radius:1.5rem;background:#10283e;color:#f6faff}
.eyebrow{letter-spacing:.14em;font-size:.75rem;font-weight:750;color:#91d6df;margin:0}
h1,h2,p{margin-top:0}
h1{font-size:clamp(2.35rem,7vw,5rem);line-height:1.02;letter-spacing:-.055em;margin:.45rem 0 .95rem}
.intro{max-width:62ch;color:#d1e1eb}
.stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.65rem;margin:1.6rem 0 1.35rem}
.stats div{display:grid;border:1px solid #456079;border-radius:.85rem;padding:.55rem .85rem}
.stats strong{font-size:clamp(1.35rem,4vw,2.3rem);line-height:1.2}
.stats span,.note{font-size:.86rem;color:#d1e1eb}
.chart{height:.7rem;display:flex;gap:2px;overflow:hidden;border-radius:1rem;background:#35506a}
.legend{display:flex;flex-wrap:wrap;gap:.35rem 1.25rem;list-style:none;padding:0;margin:.7rem 0 .8rem;font-size:.84rem}
.dot{display:inline-block;width:.62rem;height:.62rem;border-radius:50%;margin-right:.35rem}
.true{--swatch:#6ee7a8;--badge:#d5f6e2;--badge-text:#164e38}
.partial{--swatch:#f5cd65;--badge:#fff0c4;--badge-text:#674209}
.false{--swatch:#ff9696;--badge:#fee1e1;--badge-text:#7f2529}
.pending{--swatch:#8abcdc;--badge:#dceefa;--badge-text:#214e6b}
.unresolvable{--swatch:#c5b6ed;--badge:#ece5f8;--badge-text:#514475}
.chart span,.dot{background:var(--swatch)}
.note{margin-bottom:0}
.section-head{display:flex;align-items:baseline;justify-content:space-between;gap:.65rem;margin-top:2rem}
.section-head h2{font-size:1.55rem;letter-spacing:-.025em}
#result-count,.byline,.tags{color:var(--muted)}
form{display:grid;grid-template-columns:minmax(12rem,1.6fr) repeat(4,minmax(0,1fr)) auto;gap:.65rem;align-items:end;padding:1rem;background:var(--surface);border:1px solid var(--line);border-radius:1rem;margin-bottom:1rem}
label{display:grid;gap:.3rem;min-width:0;font-size:.82rem;font-weight:650}
input,select,button{width:100%;min-height:2.55rem;padding:.45rem .6rem;border:1px solid #879bb0;border-radius:.55rem;background:white;color:var(--ink);font:inherit}
button{cursor:pointer;color:var(--accent);font-size:.86rem;font-weight:700}
:focus-visible{outline:3px solid #167394;outline-offset:2px}
.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem;align-items:start}
article{background:var(--surface);border:1px solid var(--line);border-radius:1rem;padding:1.1rem 1.25rem;min-width:0;overflow-wrap:anywhere;scroll-margin-top:1rem}
article:target{outline:3px solid #167394}
article header{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.35rem;color:var(--muted);font-size:.78rem;margin-bottom:.7rem}
article h2{font-size:1.19rem;line-height:1.3;margin:0 0 .4rem}
.badge{background:var(--badge);color:var(--badge-text);border-radius:99px;padding:.2rem .62rem;text-transform:capitalize;font-weight:750}
.byline,.tags,.links,details{font-size:.86rem;margin-bottom:.6rem}
blockquote{margin:.75rem 0;padding:.45rem .75rem;border-left:3px solid #93bccc;background:#f5f8fb;white-space:pre-wrap}
summary{cursor:pointer;color:var(--accent);font-weight:650}
details p{margin:.5rem 0 0}
@media(max-width:60rem){form{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:40rem){main{width:calc(100% - 1.25rem);margin:1rem auto 2rem}.cards{grid-template-columns:1fr}form{grid-template-columns:repeat(2,minmax(0,1fr))}.search{grid-column:1/-1}.stats div{padding:.45rem}.stats span{font-size:.75rem}}
"""


SCRIPT = r"""
const form = document.querySelector('#filter-form');
const cards = [...document.querySelectorAll('article')];
const filters = ['speaker', 'topic', 'status', 'year'];
const search = document.querySelector('#search');
const entries = cards.map(card => [card, (card.textContent + ' ' + card.dataset.topics).toLowerCase()]);
function apply() {
    const criteria = filters.map(name => [name, document.getElementById(name).value]);
    const terms = search.value.trim().toLowerCase().split(/\\s+/).filter(Boolean);
    let shown = 0;
    for (const [card, content] of entries) {
        const matched = criteria.every(([name, value]) => !value ||
            (name === 'topic' ? card.dataset.topics.split('|').includes(value) : card.dataset[name] === value));
        card.hidden = !(matched && terms.every(term => content.includes(term)));
        if (!card.hidden) shown++;
    }
    document.querySelector('#result-count').textContent = shown + ' shown';
    document.querySelector('#empty').hidden = shown !== 0;
}
form.hidden = false;
form.addEventListener('submit', event => event.preventDefault());
form.addEventListener('input', apply);
form.addEventListener('reset', () => queueMicrotask(apply));
window.addEventListener('hashchange', () => {
    const card = document.getElementById(location.hash.slice(1));
    if (card?.matches('article[hidden]')) {
        form.reset();
        apply();
        card.scrollIntoView();
    }
});
"""
