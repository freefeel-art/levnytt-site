#!/usr/bin/env python3
"""Fetch fresh 28d and 90d Google Search Console baseline for levnytt.se using independent LevNytt credentials."""
import datetime
import importlib.util
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

_mon_spec = importlib.util.spec_from_file_location(
    'levnytt_gsc_monitor',
    '/home/Yampales/levnytt-site/scripts/levnytt-gsc-monitor.py',
)
_mon = importlib.util.module_from_spec(_mon_spec)
_mon_spec.loader.exec_module(_mon)
get_access_token_with_meta = _mon.resolve_levnytt_gsc_token

OUT_FILE = Path('/home/Yampales/levnytt-site/research/gsc/gsc-baseline-2026-12-24.json')


def gsc_request(url: str, access_token: str, payload=None):
    headers = {'Authorization': f'Bearer {access_token}', 'Content-Type': 'application/json'}
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode('utf-8'))


def fetch_window(api_url: str, token: str, days: int):
    end_date = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()
    start_date = (datetime.date.today() - datetime.timedelta(days=days + 2)).isoformat()
    agg_rows = gsc_request(api_url, token, {'startDate': start_date, 'endDate': end_date}).get('rows', [])
    agg = agg_rows[0] if agg_rows else {'clicks': 0, 'impressions': 0, 'ctr': 0.0, 'position': 0.0}
    pages = gsc_request(api_url, token, {
        'startDate': start_date, 'endDate': end_date,
        'dimensions': ['page'], 'rowLimit': 250,
    }).get('rows', [])
    queries = gsc_request(api_url, token, {
        'startDate': start_date, 'endDate': end_date,
        'dimensions': ['query'], 'rowLimit': 250,
    }).get('rows', [])
    return {
        'dateRange': f'{start_date}..{end_date}',
        'totals': {
            'clicks': int(agg.get('clicks', 0)),
            'impressions': int(agg.get('impressions', 0)),
            'ctrPct': round(float(agg.get('ctr', 0.0)) * 100, 2),
            'position': round(float(agg.get('position', 0.0)), 1),
        },
        'pagesCount': len(pages),
        'queriesCount': len(queries),
        'topPages': sorted(pages, key=lambda r: (r['impressions'], r['clicks']), reverse=True)[:30],
        'topQueries': sorted(queries, key=lambda r: (r['impressions'], r['clicks']), reverse=True)[:40],
    }


def main():
    token, meta = get_access_token_with_meta()
    sites = gsc_request('https://www.googleapis.com/webmasters/v3/sites', token).get('siteEntry', [])
    site_urls = [s['siteUrl'] for s in sites]
    target = next((u for u in site_urls if u == 'sc-domain:levnytt.se'), None)
    if not target:
        target = next((u for u in site_urls if 'levnytt.se' in u), None)
    if not target:
        print('GSC_ERR: levnytt.se property not found. Available:', site_urls, file=sys.stderr)
        sys.exit(1)

    enc = urllib.parse.quote(target, safe='')
    api_url = f'https://www.googleapis.com/webmasters/v3/sites/{enc}/searchAnalytics/query'
    report = {
        'fetchedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'authMethod': meta.get('authMethod'),
        'property': target,
        'window28d': fetch_window(api_url, token, 28),
        'window90d': fetch_window(api_url, token, 90),
    }
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({
        'property': target,
        'authMethod': meta.get('authMethod'),
        'w28': report['window28d']['totals'],
        'w90': report['window90d']['totals'],
        'top5_28d': [
            {'url': r['keys'][0], 'impr': int(r['impressions']), 'clicks': int(r['clicks']), 'pos': round(r['position'], 1)}
            for r in report['window28d']['topPages'][:10]
        ],
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
