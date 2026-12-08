"""Generate an animated 'last 30 days' contribution graph with a snake.

Reads real data from the GitHub GraphQL API (needs GH_TOKEN) and writes
assets/activity.svg. Run with --demo to use fake data for a local preview.
"""
import json, os, sys, random
from datetime import date, datetime, timedelta, timezone
from urllib.request import Request, urlopen

USER = os.environ.get("GH_USER", "ridho-jwp")
OUT = os.environ.get("OUT", "assets/activity.svg")
DAYS = 30

LEVELS = ["#8b949e", "#3f5f7d", "#4f7aa1", "#5f95c4", "#79b2e6"]  # accent scale
EMPTY_OPACITY = 0.22
CELL, GAP = 34, 8
PITCH = CELL + GAP
PAD_X, PAD_TOP = 32, 78
COLS, ROWS = 10, 3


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
    mx = max([c for _, c in days] + [1])
    cells = []  # (col,row,date,count)
    for i, (d, c) in enumerate(days):
        cells.append((i % COLS, i // COLS, d, c))
    cols = COLS

    grid_w = cols * PITCH - GAP
    grid_h = ROWS * PITCH - GAP
    W = PAD_X * 2 + grid_w
    H = PAD_TOP + grid_h + 62
    ox = PAD_X

    def pos(col, row):
        return ox + col * PITCH, PAD_TOP + row * PITCH

    order = []
    for r in range(ROWS):
        row_cells = sorted([c for c in cells if c[1] == r], key=lambda x: x[0], reverse=(r % 2 == 1))
        order += row_cells
    N = len(order)
    DUR = max(14, N * 0.42)

    path_pts = [(pos(c[0], c[1])[0] + CELL / 2, pos(c[0], c[1])[1] + CELL / 2) for c in order]
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in path_pts)

    eaten_at = {(c[0], c[1]): (i + 0.5) / N for i, c in enumerate(order)}

    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Contributions in the last 30 days">')
    o.append('<style>text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:#8b949e}'
             '.t{font-size:15px;font-weight:600;fill:#5b7c99}.s{font-size:12px}'
             '.cell{animation:in .6s ease-out both}@keyframes in{from{opacity:0;transform:scale(.6)}to{opacity:1;transform:scale(1)}}'
             '.cell{transform-box:fill-box;transform-origin:center}'
             '.l0{fill:#8b949e}.l1{fill:#3f5f7d}.l2{fill:#4f7aa1}.l3{fill:#5f95c4}.l4{fill:#79b2e6}'
             '@media (prefers-color-scheme:light){.l1{fill:#b6d0ea}.l2{fill:#86b2dc}.l3{fill:#4f89c4}.l4{fill:#2a5f9e}}'
             '</style>')
    o.append(f'<text class="t" x="{PAD_X}" y="32">Contributions · last 30 days</text>')
    o.append(f'<text class="s" x="{PAD_X}" y="52">{total} contributions · {days[0][0].strftime("%d %b")} – {days[-1][0].strftime("%d %b %Y")}</text>')

    for i, (col, row, d, c) in enumerate(order):
        x, y = pos(col, row)
        lv = level(c, mx)
        fill = LEVELS[lv]
        op = EMPTY_OPACITY if lv == 0 else 1
        delay = f"{i * 0.03:.2f}s"
        if lv > 0:
            t = eaten_at[(col, row)]
            o.append(f'<rect class="cell l{lv}" style="animation-delay:{delay}" x="{x:.1f}" y="{y:.1f}" width="{CELL}" height="{CELL}" rx="7"><title>{c} on {d}</title>'
                     f'<animate attributeName="opacity" dur="{DUR:.1f}s" repeatCount="indefinite" keyTimes="0;{t:.3f};{min(t+.001,.97):.3f};0.97;1" values="1;1;0.18;0.18;1"/></rect>')
        else:
            o.append(f'<rect class="cell l0" style="animation-delay:{delay}" x="{x:.1f}" y="{y:.1f}" width="{CELL}" height="{CELL}" rx="7" opacity="{op}"><title>0 on {d}</title></rect>')

    # snake: head + trailing body segments
    segs = 7
    for k in range(segs - 1, -1, -1):
        size = CELL - 4 - k * 1.2
        fill = "#dbe9f6" if k == 0 else "#b7d0e8"
        opac = 1 if k == 0 else max(.35, 1 - k * .11)
        off = k * (DUR / N) * 1.1
        o.append(f'<rect width="{size:.1f}" height="{size:.1f}" x="{-size/2:.1f}" y="{-size/2:.1f}" rx="{size/2.6:.1f}" fill="{fill}" stroke="#3d5f80" stroke-width="1.5" opacity="{opac:.2f}">'
                 f'<animateMotion dur="{DUR:.1f}s" repeatCount="indefinite" begin="{off:.2f}s" path="{path}" calcMode="linear"/></rect>')

    # legend
    ly = PAD_TOP + grid_h + 28
    lx = W - PAD_X - 5 * 20 - 66
    o.append(f'<text class="s" x="{lx}" y="{ly+10}">Less</text>')
    for i, colr in enumerate(LEVELS):
        o.append(f'<rect class="l{i}" x="{lx+34+i*20}" y="{ly}" width="14" height="14" rx="4" opacity="{EMPTY_OPACITY if i==0 else 1}"/>')
    o.append(f'<text class="s" x="{lx+34+5*20+4}" y="{ly+10}">More</text>')
    o.append('</svg>')

    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    open(OUT, "w").write("\n".join(o))
    print("wrote", OUT, "total", total)


if __name__ == "__main__":
    main()
