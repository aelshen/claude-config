#!/usr/bin/env python3
"""Estimate GitHub Actions billed minutes per repo and workflow over the last N days.

Usage: scripts/ci-minutes.py [days=30] [org=Side-Quest-Nexus] [repo ...]
Reads run history with `gh api` (REST quota; one call per 100 runs, plus 3 job samples per
workflow). Billed = each job's minutes rounded UP to a whole minute, x10 on macOS, x2 on Windows,
as GitHub bills it. Runs are capped at 1,000 per repo by the API: a capped repo is marked '+'.
The org billing API needs admin:org; this needs only repo read.
"""
import datetime, json, math, subprocess, sys, collections

days = int(sys.argv[1]) if len(sys.argv) > 1 else 30
org = sys.argv[2] if len(sys.argv) > 2 else 'Side-Quest-Nexus'
repos = sys.argv[3:] or [r['name'] for r in json.loads(subprocess.run(
    ['gh', 'repo', 'list', org, '-L', '100', '--json', 'name'], capture_output=True, text=True, check=True).stdout)]
since = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
P = lambda s: datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))

def api(path):
    p = subprocess.run(['gh', 'api', path], capture_output=True, text=True)
    return json.loads(p.stdout) if p.returncode == 0 else None

rows, capped = [], set()
for repo in repos:
    runs = []
    for page in range(1, 11):
        d = api(f'repos/{org}/{repo}/actions/runs?per_page=100&page={page}&created=>={since}')
        rs = (d or {}).get('workflow_runs', [])
        runs += rs
        if len(rs) < 100:
            break
    if len(runs) >= 1000:
        capped.add(repo)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['path']].append(r)
    for wf, rs in by.items():
        sample, billed = [r for r in rs if r['conclusion'] in ('success', 'failure')][:3], []
        for r in sample:
            jobs = (api(f"repos/{org}/{repo}/actions/runs/{r['id']}/jobs?per_page=50") or {}).get('jobs', [])
            b = 0
            for j in jobs:
                if not j.get('started_at') or not j.get('completed_at') or j['conclusion'] == 'skipped':
                    continue
                m = max((P(j['completed_at']) - P(j['started_at'])).total_seconds() / 60, 0.01)
                mult = 10 if any('macos' in l for l in j['labels']) else 2 if any('windows' in l for l in j['labels']) else 1
                b += math.ceil(m) * mult
            billed.append(b)
        per = sum(billed) / len(billed) if billed else 0
        events = collections.Counter(r['event'] for r in rs)
        rows.append((len(rs) * per, repo, wf.split('/')[-1], len(rs), per, dict(events)))

rows.sort(reverse=True)
print(f'Estimated billed Actions minutes, last {days} days (since {since}): {sum(r[0] for r in rows):,.0f}')
for total, repo, wf, n, per, ev in rows:
    print(f'{total:8,.0f}  {repo + ("+" if repo in capped else ""):24} {wf:26} runs={n:4} min/run={per:5.1f} {ev}')
if capped:
    print('+ = the API returns at most 1,000 runs: the real figure is higher.')
