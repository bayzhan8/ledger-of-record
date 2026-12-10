from collections import Counter
from html import escape

from .ledger import by_speaker, retractions
from .topics import claim_topics


STATUSES = ("true", "partial", "false", "pending", "unresolvable")


def link(url, label):
    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'


def select(name, caption, choices):
    options = "".join(f'<option value="{escape(value)}">{escape(value)}</option>' for value in choices)
    return f'<label>{caption}<select id="{name}"><option value="">All</option>{options}</select></label>'


def render(events):
    groups = by_speaker(events)
    withdrawn = retractions(events)
    superseded = {row[0] for rows in groups.values() for row in rows if row[3] and row[0] not in withdrawn}
    archived_count = len(withdrawn) + len(superseded)
    cards, index, topics, years, sources = [], [], set(), set(), set()
    counts = Counter()
    for speaker, claims in groups.items():
        active = [row for row in claims if row[0] not in withdrawn and row[0] not in superseded]
        outcomes = Counter(row[2]["payload"]["verdict"] if row[2] else "pending" for row in active)
        summary = " · ".join(f"{outcomes[s]} {s}" for s in STATUSES if outcomes[s])
        if active:
            index.append(f'<li>{link("#" + active[0][0], speaker)}<span>{summary}</span></li>')
        for code, claim, judgment, replacement in claims:
            record = judgment["payload"] if judgment else None
            status = record["verdict"] if record else "pending"
            tags = claim_topics(claim)
            year = claim["published_on"][:4]
            topics.update(tags)
            years.add(year)
            if code not in withdrawn and code not in superseded:
                sources.add(claim["source_url"])
                counts[status] += 1
            details = (f'<p>{link(record["evidence_url"], "Evidence")} · {escape(record["reason"])} '
                       f'— {escape(record["judge"])}</p>' if record else "")
            if replacement:
                details += f'<p>{link("#" + replacement, "Revised claim")}; judgments do not carry over.</p>'
            archived = ' data-retracted hidden' if code in withdrawn else ''
            reason = (f'<p><strong>Retraction reason:</strong> {escape(withdrawn[code])}</p>'
                      if archived else '')
            if code in superseded:
                archived = ' data-superseded hidden'
            label = (f"retracted · previously {status}" if code in withdrawn
                     else f"superseded · previously {status}" if code in superseded else status)
            confidence = (f'{claim["probability_pct"]:g}% stated probability'
                          if "probability_pct" in claim else "No explicit probability on record")
            cards.append((claim["published_on"],
                f'<article id="{code}" data-status="{status}" data-year="{year}" '
                f'data-speaker="{escape(speaker)}" data-topics="{escape("|".join(tags))}"{archived}>'
                f'<header><span>{escape(claim["kind"])}</span><span class="verdict {status}">{label}</span></header>'
                f'<blockquote>{escape(claim["quote"])}</blockquote>'
                f'<p class="byline"><strong>{escape(speaker)}</strong> · {escape(claim["speaker_type"])}</p>'
                f'<p class="dates">Said {claim["published_on"]} <span>Due {claim["target_on"]}</span></p>'
                f'<h3>{escape(claim["statement"])}</h3>'
                f'{reason}'
                f'<p class="tags">{" · ".join(escape(tag) for tag in tags)}</p>'
                f'<p class="links">{link(claim["source_url"], "Original source")} · {link("#" + code, "Permalink")}</p>'
                f'<details><summary>Resolution and evidence</summary>'
                f'<p>{confidence}</p><p>{escape(claim["resolution_rule"])}</p>{details}</details></article>'
            ))
    chart = "".join(
        f'<span class="{status}" style="flex:{counts[status]}"></span>'
        for status in STATUSES if counts[status]
    )
    legend = "".join(
        f'<li><span class="dot {s}"></span>{s.title()} <strong>{counts[s]}</strong></li>' for s in STATUSES
    )
    stats = "".join(f'<div><strong>{value}</strong><span>{label}</span></div>' for value, label in [
        (len(cards) - archived_count, "Claim versions"), (len(index), "Speaker labels"), (len(sources), "Original sources")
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
<nav class="top" aria-label="Sections"><span>THE PUBLIC RECORD</span><div><a href="#speakers">Speakers</a><a href="#explore">Claims</a></div></nav>
<section class="masthead">
<div>
<p class="eyebrow">A public archive of technology predictions</p>
<h1>Ledger of Record</h1>
<p class="intro">What did people say would happen, and what actually did? Read the original words, see when the claim was due, and follow the evidence behind each judgment.</p>
</div>
<aside class="snapshot" aria-label="Archive snapshot">
<p class="eyebrow">Archive snapshot</p>
<div class="stats">{stats}</div>
<div class="chart" aria-hidden="true">{chart}</div>
<ul class="legend" aria-label="Status breakdown">{legend}</ul>
<p class="note">A selected record, not a ranking. Pending means no judgment yet.</p>
</aside>
</section>
<details class="speaker-index" id="speakers">
<summary>Speaker index <span>{len(index)} people and institutions</span></summary>
<p class="note">Counts are for selected claim versions, not measures of forecasting skill.</p>
<ul>{"".join(index)}</ul>
</details>
<section id="explore" aria-labelledby="explore-title">
<div class="section-head"><h2 id="explore-title">Explore the ledger</h2>
<p id="result-count" aria-live="polite">{len(cards) - archived_count} shown</p></div>
<form id="filter-form" hidden>{controls}<button type="reset">Clear</button>
<label class="archive-toggle"><input id="include-retracted" type="checkbox"> Show retracted ({len(withdrawn)})</label>
<label class="archive-toggle"><input id="include-superseded" type="checkbox"> Show superseded ({len(superseded)})</label></form>
<p id="empty" hidden>No matching claims. Try clearing the filters.</p>
<div class="cards">{"".join(card for _, card in sorted(cards, key=lambda entry: entry[0], reverse=True))}</div>
</section>
</main>
<script>{SCRIPT}</script>
</body>
</html>
"""


STYLE = """
:root{color-scheme:light;--ink:#141414;--muted:#515151;--line:#c0bdad;--accent:#141414;--paper:#fffff8;--surface:#fff;--hover:#eeede4;--serif:Georgia,"Times New Roman",serif;--mono:ui-monospace,"Courier New",monospace;--true:#54785e;--partial:#8c6f36;--false:#9b554d;--pending:#777b72;--unresolvable:#726682}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--ink:#e8e6e0;--muted:#b8b4a8;--line:#615a54;--accent:#e8e6e0;--paper:#1a1816;--surface:#221f1d;--hover:#35302b;--true:#9bb69a;--partial:#cfb275;--false:#db9e94;--pending:#a7aea2;--unresolvable:#b9a7c5}}
*{box-sizing:border-box}
[hidden]{display:none!important}
body{margin:0;background:var(--paper);color:var(--ink);font:1rem/1.55 system-ui,sans-serif}
main{width:min(74rem,100% - 4rem);margin:0 auto 5rem}
a{color:var(--accent);text-underline-offset:.19em}
a:hover,summary:hover,button:hover{background:var(--hover)}
.top{display:flex;justify-content:space-between;align-items:center;gap:1rem;border-bottom:1px solid var(--accent);padding:1rem 0;font:.8rem var(--mono)}
.top span,.eyebrow{font:700 .73rem var(--mono);letter-spacing:.11em;color:var(--accent);text-transform:uppercase}
.top div{display:flex;gap:1.35rem}
.masthead{display:grid;grid-template-columns:1.55fr 1fr;align-items:center;gap:clamp(2rem,6vw,6rem);padding:clamp(2rem,5vw,5rem) 0;border-bottom:1px solid var(--line)}
h1,h2,h3,p{margin-top:0}
h1,h2,h3,.speaker-index summary{font-family:var(--mono)}
h1,h2,blockquote,.speaker-index summary{font-weight:400}
h1{font-size:clamp(3rem,6.8vw,6.4rem);line-height:.98;letter-spacing:-.063em;margin:.85rem 0 1.15rem}
.intro{max-width:47ch;font-size:1.08rem;color:var(--muted);margin:0}
.snapshot{border-top:2px solid var(--accent);padding-top:.85rem}
.stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.65rem;margin:1rem 0}
.stats div{display:grid;align-content:start}
.stats strong{font:2.3rem/1.15 var(--serif)}
.stats span,.note,.dates{font-size:.8rem;color:var(--muted)}
.chart{height:.35rem;display:flex;gap:2px;overflow:hidden}
.legend{display:flex;flex-wrap:wrap;gap:.25rem .8rem;list-style:none;padding:0;margin:.7rem 0;font-size:.75rem}
.dot{display:inline-block;width:.45rem;height:.45rem;border-radius:50%;margin-right:.32rem}
.true{--swatch:var(--true)}
.partial{--swatch:var(--partial)}
.false{--swatch:var(--false)}
.pending{--swatch:var(--pending)}
.unresolvable{--swatch:var(--unresolvable)}
.chart span,.dot{background:var(--swatch)}
.note{margin-bottom:0}
.speaker-index{padding:1rem 0;border-bottom:1px solid var(--line)}
.speaker-index summary{font-size:1.3rem}
.speaker-index summary span{font:normal .8rem system-ui,sans-serif;color:var(--muted);margin-left:.7rem}
.speaker-index ul{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));gap:.6rem 1.5rem;padding:0;list-style:none}
.speaker-index li{display:grid;border-top:1px solid var(--line);padding:.4rem 0}
.speaker-index li span{font-size:.75rem;color:var(--muted)}
.section-head{display:flex;align-items:baseline;justify-content:space-between;gap:.65rem;margin-top:2rem}
.section-head h2{font-size:2.1rem;margin-bottom:.55rem;letter-spacing:-.035em}
#result-count,.byline,.tags{color:var(--muted)}
form{display:grid;grid-template-columns:minmax(12rem,1.6fr) repeat(4,minmax(0,1fr)) auto;gap:.6rem;align-items:end;padding:.35rem 0 1rem;margin-bottom:.8rem}
label{display:grid;gap:.25rem;min-width:0;font-size:.76rem;font-weight:650}
.archive-toggle{grid-column:1/-1;display:flex;align-items:center;gap:.5rem}
.archive-toggle input{width:auto;min-height:0}
input,select,button{width:100%;min-height:2.55rem;padding:.4rem .55rem;border:1px solid var(--line);border-radius:0;background:var(--surface);color:var(--ink);font:inherit}
button{cursor:pointer;color:var(--accent);font-size:.8rem}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.15rem;align-items:start}
article{background:var(--surface);border:1px solid var(--line);border-top:2px solid var(--accent);padding:clamp(1rem,2.5vw,2rem);min-width:0;overflow-wrap:anywhere;scroll-margin-top:1rem}
article:target{outline:2px solid var(--accent);outline-offset:3px}
article header{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.4rem;color:var(--muted);font:.72rem var(--mono);letter-spacing:.08em;text-transform:uppercase}
.verdict::before{content:"";display:inline-block;width:.48rem;height:.48rem;background:var(--swatch);border-radius:50%;margin-right:.4rem}
article h3{font-size:1rem;line-height:1.4;margin:.85rem 0 .4rem}
.byline,.tags,.links,article details{font-size:.81rem;margin-bottom:.55rem}
.dates span{margin-left:.65rem}
blockquote{font-family:var(--serif);font-size:clamp(1.25rem,2vw,1.7rem);line-height:1.32;margin:1rem 0 .85rem;padding-left:.85rem;border-left:1px solid var(--line);white-space:pre-wrap}
summary{cursor:pointer;color:var(--accent)}
details p{margin:.5rem 0 0}
@media(max-width:60rem){form{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:43rem){main{width:calc(100% - 2rem)}.masthead,.cards{grid-template-columns:1fr}.masthead{gap:1.5rem}.top div{gap:.85rem}form{grid-template-columns:repeat(3,minmax(0,1fr))}.search{grid-column:span 2}}
@media(max-width:26rem){form{grid-template-columns:repeat(2,minmax(0,1fr))}.search{grid-column:1/-1}}
"""


SCRIPT = r"""
const form = document.querySelector('#filter-form');
const cards = [...document.querySelectorAll('article')];
const filters = ['speaker', 'topic', 'status', 'year'];
const search = document.querySelector('#search');
const archive = document.querySelector('#include-retracted');
const history = document.querySelector('#include-superseded');
const entries = cards.map(card => [card, [
    card.dataset.speaker, card.dataset.topics, ...[...card.children].map(child => child.textContent),
].join(' ').toLowerCase()]);
function apply() {
    const criteria = filters.map(name => [name, document.getElementById(name).value]);
    const terms = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const [card, content] of entries) {
        const matched = criteria.every(([name, value]) => !value ||
            (name === 'topic' ? card.dataset.topics.split('|').includes(value) : card.dataset[name] === value));
        card.hidden = !(matched && (archive.checked || !card.hasAttribute('data-retracted')) &&
                        (history.checked || !card.hasAttribute('data-superseded')) &&
                        terms.every(term => content.includes(term)));
        if (!card.hidden) shown++;
    }
    document.querySelector('#result-count').textContent = shown + ' shown';
    document.querySelector('#empty').hidden = shown !== 0;
}
form.hidden = false;
form.addEventListener('submit', event => event.preventDefault());
form.addEventListener('input', apply);
form.addEventListener('reset', () => queueMicrotask(apply));
function revealAnchor() {
    const card = document.getElementById(location.hash.slice(1));
    if (card?.matches('.speaker-index')) card.open = true;
    if (card?.matches('article[hidden]')) {
        form.reset();
        archive.checked = card.hasAttribute('data-retracted');
        history.checked = card.hasAttribute('data-superseded');
        apply();
        card.scrollIntoView();
    }
}
window.addEventListener('hashchange', revealAnchor);
revealAnchor();
"""
