#!/usr/bin/env python3
"""Generate a public, rolling-year GitHub contributions card."""
import datetime
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

now = datetime.datetime.now(datetime.timezone.utc)
start = now - datetime.timedelta(days=365)
query = '''query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { totalContributions }
      totalCommitContributions
      totalPullRequestContributions
    }
  }
}'''
payload = json.dumps({'query': query, 'variables': {
    'login': os.environ['GITHUB_REPOSITORY_OWNER'],
    'from': start.isoformat(), 'to': now.isoformat(),
}}).encode()
request = Request('https://api.github.com/graphql', data=payload, headers={
    'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'],
    'Content-Type': 'application/json',
    'User-Agent': 'galaxy-profile-stats',
})
with urlopen(request, timeout=30) as response:
    result = json.load(response)
if result.get('errors') or not result.get('data', {}).get('user'):
    raise RuntimeError('GitHub contribution query failed: ' + json.dumps(result.get('errors', [])))
data = result['data']['user']['contributionsCollection']
values = [data['contributionCalendar']['totalContributions'], data['totalCommitContributions'], data['totalPullRequestContributions']]
assert all(isinstance(v, int) and v >= 0 for v in values)
svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="240" viewBox="0 0 900 240" role="img" aria-label="Public GitHub activity over the last 365 days: {0} contributions, {1} commits, {2} pull requests">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#100a25"/><stop offset=".5" stop-color="#23103c"/><stop offset="1" stop-color="#100b25"/></linearGradient>
  <radialGradient id="glow"><stop stop-color="#a855f7" stop-opacity=".24"/><stop offset="1" stop-color="#a855f7" stop-opacity="0"/></radialGradient>
</defs>
<rect x="1" y="1" width="898" height="238" rx="24" fill="url(#bg)" stroke="#9f69e7" stroke-opacity=".6"/>
<ellipse cx="450" cy="115" rx="390" ry="150" fill="url(#glow)"/>
<g fill="#e5c7ff" opacity=".7"><circle cx="50" cy="39" r="2"/><circle cx="141" cy="194" r="1.5"/><circle cx="823" cy="55" r="2"/><circle cx="755" cy="192" r="1.5"/><circle cx="680" cy="33" r="1"/><circle cx="217" cy="28" r="1"/></g>
<g fill="#e9d5ff" font-family="Verdana,Arial,sans-serif" text-anchor="middle">
<text x="450" y="47" font-size="15" letter-spacing="3" fill="#cda6f8">✦  MY GITHUB GALAXY  ✦</text>
<g font-size="40" font-weight="bold" fill="#f2d6ff"><text x="160" y="118">{0}</text><text x="450" y="118">{1}</text><text x="740" y="118">{2}</text></g>
<g font-size="15" fill="#c9a7eb"><text x="160" y="150">CONTRIBUTIONS</text><text x="450" y="150">COMMITS</text><text x="740" y="150">PULL REQUESTS</text></g>
<text x="450" y="201" font-size="12" fill="#ad94cb">PUBLIC ACTIVITY · LAST 365 DAYS</text>
</g><path d="M305 78v77M595 78v77" stroke="#a56be1" stroke-opacity=".35"/>
</svg>'''.format(*(f'{value:,}' for value in values))
Path('dist').mkdir(exist_ok=True)
Path('dist/galaxy-stats.svg').write_text(svg, encoding='utf-8')
