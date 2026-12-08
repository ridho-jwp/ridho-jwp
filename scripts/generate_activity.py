"""Generate the neon 'last 30 days' activity dashboard -> assets/activity.svg
Needs GH_TOKEN (provided by GitHub Actions). Use --demo for fake data."""
import json, os, sys, random
from datetime import date, datetime, timedelta, timezone
from urllib.request import Request, urlopen

USER = os.environ.get("GH_USER", "ridho-jwp")
OUT = os.environ.get("OUT", "assets/activity.svg")
DAYS, COLS, ROWS = 30, 10, 3
CELL, GAP = 24, 7
PITCH = CELL + GAP
W, H = 900, 190
LEVELS = ["#1c2433", "#155e75", "#0891b2", "#22d3ee", "#c084fc"]
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def fetch_days():
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=DAYS - 1)
    if "--demo" in sys.argv:
        random.seed(7)
        return [(start + timedelta(days=i), random.choice([0, 0, 0, 1, 2, 3, 5, 8])) for i in range(DAYS)]
    q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
      contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    body = json.dumps({"query": q, "variables": {"u": USER, "f": f"{start}T00:00:00Z", "t": f"{today}T23:59:59Z"}}).encode()
    req = Request("https://api.github.com/graphql", body, {
        "Authorization": f"bearer {os.environ['GH_TOKEN']}", "Content-Type": "application/json", "User-Agent": "activity-graph"})
    data = json.load(urlopen(req))
    counts = {}
    for wk in data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
        for d in wk["contributionDays"]:
            counts[date.fromisoformat(d["date"])] = d["contributionCount"]
    return [(start + timedelta(days=i), counts.get(start + timedelta(days=i), 0)) for i in range(DAYS)]


def level(c, mx):
    if c == 0: return 0
    r = c / mx
    return 1 if r <= .25 else 2 if r <= .5 else 3 if r <= .75 else 4


def main():
    days = fetch_days()
    counts = [c for _, c in days]
    total, active, best = sum(counts), sum(1 for c in counts if c), max(counts + [0])
    streak = run = 0
    for c in counts:
        run = run + 1 if c else 0
        streak = max(streak, run)
    mx = max(counts + [1])

    gx, gy = 40, 70
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Contributions in the last 30 days">']
    o.append(f'''<defs>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#22d3ee"/><stop offset="1" stop-color="#a78bfa"/></linearGradient>
<linearGradient id="gh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#22d3ee"/><stop offset="1" stop-color="#c084fc"/></linearGradient>
<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="2.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>''')
    o.append(f'<style>text{{font-family:{SANS}}}.m{{font-family:{MONO}}}'
             '.c{transform-box:fill-box;transform-origin:center;animation:pop .55s cubic-bezier(.2,.9,.3,1.3) both}'
             '@keyframes pop{from{opacity:0;transform:scale(.4)}to{opacity:1;transform:scale(1)}}'
             '@keyframes up{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}.n{animation:up .7s ease-out both}'
             '.p{animation:pulse 3.2s ease-in-out infinite}@keyframes pulse{0%,100%{opacity:1}50%{opacity:.7}}</style>')
    o.append(f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="#0d1117" stroke="url(#g)" stroke-opacity=".5" stroke-width="1.2"/>')
    o.append(f'<text class="m" x="40" y="38" font-size="12.5" fill="#22d3ee">last 30 days</text>')
    o.append(f'<text class="m" x="{W-40}" y="38" text-anchor="end" font-size="12" fill="#8b98a9">{days[0][0].strftime("%d %b")} – {days[-1][0].strftime("%d %b %Y")}</text>')

    for i, (d, c) in enumerate(days):
        x, y = gx + (i % COLS) * PITCH, gy + (i // COLS) * PITCH
        lv = level(c, mx)
        extra = ' filter="url(#glow)"' if lv >= 3 else ""
        cls = "c p" if lv >= 3 else "c"
        o.append(f'<rect class="{cls}" style="animation-delay:{i*.035:.2f}s" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="6" fill="{LEVELS[lv]}"{extra}><title>{c} contributions on {d.strftime("%d %b %Y")}</title></rect>')

    ly = gy + ROWS * PITCH + 4
    o.append(f'<text class="m" x="{gx}" y="{ly+9}" font-size="11" fill="#8b98a9">less</text>')
    for i, colr in enumerate(LEVELS):
        o.append(f'<rect x="{gx+34+i*17}" y="{ly}" width="12" height="12" rx="3" fill="{colr}"/>')
    o.append(f'<text class="m" x="{gx+34+5*17+4}" y="{ly+9}" font-size="11" fill="#8b98a9">more</text>')

    stats = [(str(total), "contributions"), (str(active), "active days"), (str(streak), "longest streak"), (str(best), "best day")]
    sx0 = 420
    for k, (num, lab) in enumerate(stats):
        x = sx0 + k * 118
        o.append(f'<g class="n" style="animation-delay:{.3+k*.12:.2f}s">'
                 f'<text x="{x}" y="{gy+36}" font-size="40" font-weight="800" fill="url(#gh)">{num}</text>'
                 f'<text class="m" x="{x}" y="{gy+60}" font-size="11.5" fill="#8b98a9">{lab}</text></g>')
    o.append(f'<rect x="{sx0}" y="{gy+84}" width="{4*118-24}" height="1" fill="#ffffff" opacity=".07"/>')
    o.append(f'<text class="m" x="{sx0}" y="{gy+104}" font-size="11.5" fill="#8b98a9">updated automatically via GitHub Actions</text>')
    o.append('</svg>')

    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    open(OUT, "w").write("\n".join(o))
    print("wrote", OUT, "total", total)


if __name__ == "__main__":
    main()
