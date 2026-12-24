#!/usr/bin/env python3
"""
Idempotent uploader + scheduler for the 6-post Swedish LevNytt Boost pack
(6 Facebook posts at 17:30 CET + 6 Pinterest pins at 19:00 CET, 2026-12-27..2027-01-06)
via Community Builder Social Planner API v2 (0 EUR extra cost).

Does NOT touch or duplicate the existing 30-day morning/afternoon queues (09:00 / 14:00 CET).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

LOCATION_ID = 'GSInZxexJyODz5tKWVuH'
USER_ID = 'Nb2SYg5e1r826zp85AU0'
FB_ACCOUNT_ID = '6595a74f6d5792b1a8c99b3c_GSInZxexJyODz5tKWVuH_1300898706431018_page'
PIN_ACCOUNT_ID = '6b2ca9829037044e96a43003_GSInZxexJyODz5tKWVuH_1151232860905492964_profile'
API_BASE = f'https://services.leadconnectorhq.com/social-media-posting/{LOCATION_ID}'
ENV_FILE = Path('/home/Yampales/olsp-new/.env.cb')
PACK_DIR = Path('/home/Yampales/profitandprivilege-media/levnytt-social-boost-2026-12')
QUEUE_FILE = PACK_DIR / 'social-queue-boost-6.json'
RECEIPT_FILE = PACK_DIR / 'cb-boost-schedule-receipt.json'


def load_token() -> str:
    for line in ENV_FILE.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^\s*CB_API_TOKEN\s*=\s*(.+?)\s*$', line)
        if m:
            return m.group(1).strip().strip('"').strip("'")
    raise RuntimeError('CB_API_TOKEN missing in .env.cb')


def load_receipt() -> dict:
    if RECEIPT_FILE.is_file():
        return json.loads(RECEIPT_FILE.read_text(encoding='utf-8'))
    return {
        'campaign': 'levnytt-boost-2026q4',
        'facebookAccountId': FB_ACCOUNT_ID,
        'pinterestAccountId': PIN_ACCOUNT_ID,
        'mediaUploads': {},
        'facebookScheduled': {},
        'pinterestScheduled': {},
        'errors': [],
    }


def save_receipt(data: dict) -> None:
    data['updatedAt'] = dt.datetime.now(dt.timezone.utc).isoformat()
    tmp = RECEIPT_FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(RECEIPT_FILE)


def upload_png(token: str, local_path: Path, remote_name: str) -> dict:
    proc = subprocess.run([
        'curl', '-sS', '-w', '\nHTTP_CODE:%{http_code}',
        '-X', 'POST', 'https://services.leadconnectorhq.com/medias/upload-file',
        '-H', f'Authorization: Bearer {token}',
        '-H', 'Version: 2021-07-28',
        '-F', f'file=@{local_path};type=image/png;filename={remote_name}',
        '-F', f'name={remote_name}',
    ], capture_output=True, text=True, timeout=40)
    out = proc.stdout.strip()
    m = re.search(r'\nHTTP_CODE:(\d+)$', out)
    code = int(m.group(1)) if m else 0
    body = out[:m.start()] if m else out
    if code not in (200, 201):
        raise RuntimeError(f'Upload failed ({code}) for {remote_name}: {body[:240]}')
    j = json.loads(body)
    if not j.get('url'):
        raise RuntimeError(f'Upload missing url for {remote_name}: {body[:240]}')
    return {'fileId': j.get('fileId'), 'url': j['url']}


def api_post(token: str, path: str, payload: dict) -> tuple[int, dict]:
    req = urllib.request.Request(
        f'{API_BASE}{path}',
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Authorization': f'Bearer {token}',
            'Version': '2021-07-28',
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        txt = e.read().decode('utf-8', 'replace')
        try:
            return e.code, json.loads(txt)
        except Exception:
            return e.code, {'raw': txt[:300]}


def list_scheduled(token: str, account_id: str) -> list[dict]:
    found = []
    skip = 0
    limit = 50
    while skip < 500:
        code, j = api_post(token, '/posts/list', {
            'type': 'scheduled',
            'skip': str(skip),
            'limit': str(limit),
            'includeUsers': 'true',
        })
        if code not in (200, 201):
            raise RuntimeError(f'posts/list failed ({code}): {j}')
        batch = j.get('results', {}).get('posts') or j.get('posts') or []
        for p in batch:
            if account_id in (p.get('accountIds') or []):
                found.append(p)
        if len(batch) < limit:
            break
        skip += limit
        time.sleep(0.2)
    return found


def main() -> None:
    token = load_token()
    queue = json.loads(QUEUE_FILE.read_text(encoding='utf-8'))['posts']
    receipt = load_receipt()
    save_receipt(receipt)

    fb_live_before = list_scheduled(token, FB_ACCOUNT_ID)
    pin_live_before = list_scheduled(token, PIN_ACCOUNT_ID)
    fb_existing = {(p.get('scheduleDate') or '')[:16]: (p.get('_id') or p.get('id')) for p in fb_live_before}
    pin_existing = {(p.get('scheduleDate') or '')[:16]: (p.get('_id') or p.get('id')) for p in pin_live_before}

    stats = {
        'fbUploaded': 0, 'fbScheduled': 0, 'fbSkipped': 0,
        'pinUploaded': 0, 'pinScheduled': 0, 'pinSkipped': 0,
        'failed': 0,
    }

    for item in queue:
        key = item['idempotencyKey']

        # --- Facebook (17:30 CET) ---
        fb = item['facebook']
        fb_name = fb['remoteName']
        if fb_name not in receipt['mediaUploads']:
            receipt['mediaUploads'][fb_name] = upload_png(token, PACK_DIR / fb['imageFile'], fb_name)
            save_receipt(receipt)
            stats['fbUploaded'] += 1
            time.sleep(0.2)
        fb_media_url = receipt['mediaUploads'][fb_name]['url']

        if key in receipt['facebookScheduled']:
            stats['fbSkipped'] += 1
        elif fb['scheduleDateUtc'][:16] in fb_existing:
            receipt['facebookScheduled'][key] = {
                'slot': item['slot'], 'slug': item['slug'],
                'postId': fb_existing[fb['scheduleDateUtc'][:16]],
                'scheduleDateUtc': fb['scheduleDateUtc'], 'scheduleDateCet': fb['scheduleDateCet'],
                'mediaUrl': fb_media_url, 'status': 'scheduled_existing_reconciled',
            }
            save_receipt(receipt)
            stats['fbSkipped'] += 1
        else:
            code, resp = api_post(token, '/posts', {
                'accountIds': [FB_ACCOUNT_ID],
                'summary': fb['caption'],
                'media': [{'url': fb_media_url, 'type': 'image/png'}],
                'status': 'scheduled',
                'scheduleDate': fb['scheduleDateUtc'],
                'type': 'post',
                'userId': USER_ID,
            })
            if code in (200, 201):
                post_obj = resp.get('results', {}).get('post') or resp.get('post') or resp
                receipt['facebookScheduled'][key] = {
                    'slot': item['slot'], 'slug': item['slug'],
                    'postId': post_obj.get('_id') or post_obj.get('id') or 'scheduled',
                    'scheduleDateUtc': fb['scheduleDateUtc'], 'scheduleDateCet': fb['scheduleDateCet'],
                    'mediaUrl': fb_media_url, 'status': 'scheduled',
                    'createdAt': dt.datetime.now(dt.timezone.utc).isoformat(),
                }
                save_receipt(receipt)
                stats['fbScheduled'] += 1
            else:
                stats['failed'] += 1
                receipt['errors'].append({'channel': 'facebook', 'key': key, 'code': code, 'resp': resp})
                save_receipt(receipt)
            time.sleep(0.3)

        # --- Pinterest (19:00 CET) ---
        pin = item['pinterest']
        pin_name = pin['remoteName']
        if pin_name not in receipt['mediaUploads']:
            receipt['mediaUploads'][pin_name] = upload_png(token, PACK_DIR / pin['imageFile'], pin_name)
            save_receipt(receipt)
            stats['pinUploaded'] += 1
            time.sleep(0.2)
        pin_media_url = receipt['mediaUploads'][pin_name]['url']

        if key in receipt['pinterestScheduled']:
            stats['pinSkipped'] += 1
        elif pin['scheduleDateUtc'][:16] in pin_existing:
            receipt['pinterestScheduled'][key] = {
                'slot': item['slot'], 'slug': item['slug'],
                'postId': pin_existing[pin['scheduleDateUtc'][:16]],
                'boardId': pin['boardId'], 'boardName': pin['boardName'],
                'scheduleDateUtc': pin['scheduleDateUtc'], 'scheduleDateCet': pin['scheduleDateCet'],
                'mediaUrl': pin_media_url, 'status': 'scheduled_existing_reconciled',
            }
            save_receipt(receipt)
            stats['pinSkipped'] += 1
        else:
            code, resp = api_post(token, '/posts', {
                'accountIds': [PIN_ACCOUNT_ID],
                'summary': pin['description'][:500],
                'media': [{'url': pin_media_url, 'type': 'image/png'}],
                'status': 'scheduled',
                'scheduleDate': pin['scheduleDateUtc'],
                'type': 'post',
                'userId': USER_ID,
                'pinterestPostDetails': {
                    'title': pin['title'][:100],
                    'link': pin['link'],
                    'pinterestBoards': [
                        {'accountId': PIN_ACCOUNT_ID, 'boards': [pin['boardId']]}
                    ],
                },
            })
            if code in (200, 201):
                post_obj = resp.get('results', {}).get('post') or resp.get('post') or resp
                receipt['pinterestScheduled'][key] = {
                    'slot': item['slot'], 'slug': item['slug'],
                    'postId': post_obj.get('_id') or post_obj.get('id') or 'scheduled',
                    'boardId': pin['boardId'], 'boardName': pin['boardName'],
                    'scheduleDateUtc': pin['scheduleDateUtc'], 'scheduleDateCet': pin['scheduleDateCet'],
                    'mediaUrl': pin_media_url, 'status': 'scheduled',
                    'createdAt': dt.datetime.now(dt.timezone.utc).isoformat(),
                }
                save_receipt(receipt)
                stats['pinScheduled'] += 1
            else:
                stats['failed'] += 1
                receipt['errors'].append({'channel': 'pinterest', 'key': key, 'code': code, 'resp': resp})
                save_receipt(receipt)
            time.sleep(0.3)

    # Independent live readback verification
    fb_live_after = list_scheduled(token, FB_ACCOUNT_ID)
    pin_live_after = list_scheduled(token, PIN_ACCOUNT_ID)
    receipt['verification'] = {
        'verifiedAt': dt.datetime.now(dt.timezone.utc).isoformat(),
        'facebookLiveTotalScheduled': len(fb_live_after),
        'pinterestLiveTotalScheduled': len(pin_live_after),
        'boostFacebookCount': len(receipt['facebookScheduled']),
        'boostPinterestCount': len(receipt['pinterestScheduled']),
    }
    save_receipt(receipt)
    print(json.dumps({**stats, **receipt['verification']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
