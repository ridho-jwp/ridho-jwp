"""Generate a neon 'last 30 days' contribution graph (assets/activity.svg).

Reads real data from the GitHub GraphQL API (needs GH_TOKEN).
Run with --demo to preview with fake data.
"""
import json, os, sys, random
from datetime import date, datetime, timedelta, timezone
from urllib.request import Request, urlopen

USER = os.environ.get("GH_USER", "ridho-jwp")
OUT = os.environ.get("OUT", "assets/activity.svg")
DAYS = 30
COLS, ROWS = 10, 3
CELL, GAP = 20, 6
PITCH = CELL + GAP
PAD = 22
BG = "#0d1117"
# neon scale: empty -> cyan -> violet
LEVELS = ["#1c2433", "#155e75", "#0891b2", "#22d3ee", "#c084fc"]


def fetch_days():
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=DAYS - 1)
    if "--demo" in sys.argv:
        random.seed(7)
        return [(start + timedelta(days=i), random.choice([0, 0, 0, 1, 2, 3, 5, 8]))
                for i in range(DAYS)]
    q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
      contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    body = json.dumps({"query": q, "variables": {
        "u": USER, "f": f"{start}T00:00:00Z", "t": f"{today}T23:59:59Z"}}).encode()
    req = Request("https://api.github.com/graphql", body, {
        "Authorization": f"bearer {os.environ['GH_TOKEN']}",
        "Content-Type": "application/json", "User-Agent": "activity-graph"})
    data = json.load(urlopen(req))
    counts = {}
    for w in data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
        for d in w["contributionDays"]:
            counts[date.fromisoformat(d["date"])] = d["contributionCount"]
    return [(start + timedelta(days=i), counts.get(start + timedelta(days=i), 0)) for i in range(DAYS)]


def level(c, mx):
    if c == 0: return 0
    r = c / mx
    return 1 if r <= .25 else 2 if r <= .5 else 3 if r <= .75 else 4


def main():
    days = fetch_days()
    total = sum(c for _, c in days)
    active = sum(1 for _, c in days if c > 0)
    mx = max([c for _, c in days] + [1])

    grid_w = COLS * PITCH - GAP
    grid_h = ROWS * PITCH - GAP
    W = PAD * 2 + grid_w
    top = 62
    H = top + grid_h + 46

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Contributions in the last 30 days">']
    o.append('''<defs>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#22d3ee"/><stop offset="1" stop-color="#a78bfa"/></linearGradient>
<linearGradient id="ttl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#22d3ee"/><stop offset="1" stop-color="#c084fc"/></linearGradient>
<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="2.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>''')
    o.append('<style>text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}'
             '.t{font-size:14px;font-weight:700;fill:url(#ttl)}.s{font-size:10.5px;fill:#8b98a9}'
             '.c{transform-box:fill-box;transform-origin:center;animation:pop .55s cubic-bezier(.2,.9,.3,1.3) both}'
             '@keyframes pop{from{opacity:0;transform:scale(.4)}to{opacity:1;transform:scale(1)}}'
             '.p{animation:pulse 3.2s ease-in-out infinite}@keyframes pulse{0%,100%{opacity:1}50%{opacity:.72}}</style>')
    o.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="14" fill="{BG}" stroke="url(#edge)" stroke-opacity=".55" stroke-width="1.2"/>')
    o.append(f'<text class="t" x="{PAD}" y="28">Contributions · last 30 days</text>')
    o.append(f'<text class="s" x="{PAD}" y="45">{total} contributions · {active} active days</text>')

    for i, (d, c) in enumerate(days):
        col, row = i % COLS, i // COLS
        x, y = PAD + col * PITCH, top + row * PITCH
        lv = level(c, mx)
        extra = ' filter="url(#glow)"' if lv >= 3 else ""
        pulse = " p" if lv >= 3 else ""
        style = f"animation-delay:{i*0.035:.2f}s"
        o.append(f'<rect class="c{pulse}" style="{style}" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="5" fill="{LEVELS[lv]}"{extra}><title>{c} contributions on {d.strftime("%d %b %Y")}</title></rect>')

    ly = top + grid_h + 18
    lx = W - PAD - 5 * 16 - 62
    o.append(f'<text class="s" x="{lx}" y="{ly+9}">Less</text>')
    for i, colr in enumerate(LEVELS):
        o.append(f'<rect x="{lx+30+i*16}" y="{ly}" width="11" height="11" rx="3" fill="{colr}"/>')
    o.append(f'<text class="s" x="{lx+30+5*16+3}" y="{ly+9}">More</text>')
    o.append('</svg>')

    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    open(OUT, "w").write("\n".join(o))
    print("wrote", OUT, "total", total)


if __name__ == "__main__":
    main()
