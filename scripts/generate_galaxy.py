#!/usr/bin/env python3
import json, os, math, urllib.request
from datetime import date, timedelta
from pathlib import Path

username = os.environ.get("GH_USERNAME", "nevishko")
token = os.environ["GH_TOKEN"]
query = '''
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
'''
body = json.dumps({"query": query, "variables": {"login": username}}).encode()
req = urllib.request.Request(
    "https://api.github.com/graphql", data=body,
    headers={"Authorization": "Bearer " + token,
             "Content-Type": "application/json",
             "User-Agent": "nevishko-galaxy-profile"})
with urllib.request.urlopen(req) as r:
    result = json.load(r)
if result.get("errors") or not result.get("data", {}).get("user"):
    raise SystemExit("Could not retrieve contribution data: " + json.dumps(result.get("errors")))
cal = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
days = [d for w in cal["weeks"] for d in w["contributionDays"]]
total = cal["totalContributions"]
counts = {d["date"]: d["contributionCount"] for d in days}
today = date.today()
cursor = today if counts.get(today.isoformat(), 0) else today - timedelta(days=1)
streak = 0
while counts.get(cursor.isoformat(), 0):
    streak += 1
    cursor -= timedelta(days=1)

W, H = 1200, 620
svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
 <linearGradient id="bg" x2="0" y2="1"><stop stop-color="#071326"/><stop offset="1" stop-color="#10102b"/></linearGradient>
 <radialGradient id="nebula"><stop stop-color="#6d28d9" stop-opacity=".48"/><stop offset="1" stop-color="#11102b" stop-opacity="0"/></radialGradient>
 <filter id="glow"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<rect width="1200" height="620" rx="22" fill="url(#bg)"/>
<ellipse cx="600" cy="310" rx="520" ry="260" fill="url(#nebula)"/>''']
for i in range(150):
    x, y = (i * 197 + 31) % W, (i * 113 + 17) % H
    svg.append(f'<circle cx="{x}" cy="{y}" r="{0.8+(i%4)*0.45:.1f}" fill="#dbeafe" opacity="{0.25+(i%6)*0.1:.2f}"/>')
active = [d for d in days if d["contributionCount"] > 0]
n = max(1, len(active))
for i, d in enumerate(active):
    angle = i / n * 5.5 * math.pi
    radius = 28 + i / n * 270
    x, y = 600 + radius * math.cos(angle), 310 + radius * .48 * math.sin(angle)
    c = d["contributionCount"]
    color = "#67e8f9" if c < 3 else "#a5b4fc" if c < 8 else "#f0abfc"
    rr = min(5.2, 1.8 + c * .35)
    svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr:.1f}" fill="{color}" opacity=".92" filter="url(#glow)"/>')
svg.append(f'''
<g font-family="Inter,Segoe UI,Arial,sans-serif" fill="#f8fafc">
 <text x="64" y="82" font-size="24" letter-spacing="5" fill="#a5b4fc">GITHUB ACTIVITY • {username.upper()}</text>
 <text x="64" y="166" font-size="66" font-weight="700">A YEAR IN THE STARS</text>
 <text x="68" y="216" font-size="23" fill="#cbd5e1">Every point of light represents an active contribution day.</text>
 <text x="72" y="520" font-size="76" font-weight="700" fill="#67e8f9">{total:,}</text>
 <text x="76" y="558" font-size="21" fill="#cbd5e1">CONTRIBUTIONS IN THE LAST YEAR</text>
 <text x="850" y="520" font-size="76" font-weight="700" fill="#f0abfc">{streak}</text>
 <text x="854" y="558" font-size="21" fill="#cbd5e1">DAY CURRENT STREAK</text>
 <text x="64" y="594" font-size="14" fill="#64748b">Generated automatically from GitHub contribution data</text>
</g></svg>''')
Path("galaxy.svg").write_text("\\n".join(svg), encoding="utf-8")
