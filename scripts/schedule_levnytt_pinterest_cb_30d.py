#!/usr/bin/env python3
"""
Idempotent uploader + scheduler for the 30-day Swedish LevNytt Pinterest queue
(1000x1500 vertical PNGs -> 6 verified public boards, 14:00 CET daily)
via Community Builder Social Planner API v2 (0 EUR extra cost).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

LOCATION_ID = 'GSInZxexJyODz5tKWVuH'
USER_ID = 'Nb2SYg5e1r826zp85AU0'
ACCOUNT_ID = '6b2ca9829037044e96a43003_GSInZxexJyODz5tKWVuH_1151232860905492964_profile'
API_BASE = f'https://services.leadconnectorhq.com/social-media-posting/{LOCATION_ID}'
ENV_FILE = Path('/home/Yampales/olsp-new/.env.cb')
PACK_DIR = Path('/home/Yampales/profitandprivilege-media/levnytt-social-30d-2026-12')
QUEUE_FILE = PACK_DIR / 'social-queue-30d.json'
RECEIPT_FILE = PACK_DIR / 'cb-pinterest-schedule-receipt.json'

# Pre-seed Day 1 already uploaded and live-verified during schema test
PREUPLOADED = {
    'levnytt-30d-pin-day-01.png': {
        'fileId': '6b2caa8f64d9377c052dc72d',
        'url': 'https://files.leadconnectorhq.com/file/6b2caa8f64d9377c052dc72d/levnytt-30d-pin-day-01.png',
    }
}
PRESCHEDULED = {
    'levnytt-30d-2026q1-day-01-d-vitamin-och-solen': {
        'day': 1,
        'slug': 'd-vitamin-och-solen',
        'kind': 'infographic',
        'postId': '6b2caaa7c3e8a5ab916cc167',
        'boardId': '1151232792187766808',
        'boardName': 'Vetenskap & Näring',
        'scheduleDateUtc': '2026-12-26T13:00:00.000Z',
        'scheduleDateCet': '2026-12-26T14:00:00+01:00',
        'mediaUrl': 'https://files.leadconnectorhq.com/file/6b2caa8f64d9377c052dc72d/levnytt-30d-pin-day-01.png',
        'status': 'scheduled',
    }
}


def load_token() -> str:
    for line in ENV_FILE.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^\s*CB_API_TOKEN\s*=\s*(.+?)\s*$', line)
        if m:
            return m.group(1).strip().strip('"').strip("'")
    raise RuntimeError('CB_API_TOKEN missing in .env.cb')


def load_receipt() -> dict:
    if RECEIPT_FILE.is_file():
        data = json.loads(RECEIPT_FILE.read_text(encoding='utf-8'))
    else:
        data = {
            'accountId': ACCOUNT_ID,
            'platform': 'pinterest',
            'username': 'Levnytt',
            'originId': '1151232860905492964',
            'mediaUploads': {},
            'scheduledPosts': {},
            'errors': [],
        }
    for fname, info in PREUPLOADED.items():
        data['mediaUploads'].setdefault(fname, info)
    for k, info in PRESCHEDULED.items():
        data['scheduledPosts'].setdefault(k, info)
    return data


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


def list_all_scheduled_for_pinterest(token: str) -> list[dict]:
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
            if ACCOUNT_ID in (p.get('accountIds') or []):
                found.append(p)
        if len(batch) < limit:
            break
        skip += limit
        time.sleep(0.2)
    return found


def main():
    token = load_token()
    queue = json.loads(QUEUE_FILE.read_text(encoding='utf-8'))['posts']
    receipt = load_receipt()
    save_receipt(receipt)

    # Check live existing Pinterest scheduled dates to guarantee zero duplicates
    existing_live = list_all_scheduled_for_pinterest(token)
    existing_dates = {
        (p.get('scheduleDate') or '')[:16]: (p.get('_id') or p.get('id'))
        for p in existing_live
    }

    uploaded_now = 0
    scheduled_now = 0
    skipped_existing = 0
    failed = 0

    for item in queue:
        day = item['day']
        key = item['idempotencyKey']
        pin = item['pinterest']
        remote_name = f'levnytt-30d-pin-day-{day:02d}.png'
        local_png = PACK_DIR / pin['imageFile']

        # Compute 14:00 CET = 13:00 UTC on the same date as queue entry
        date_part = item['scheduleDateUtc'][:10]
        sched_utc = f'{date_part}T13:00:00.000Z'
        sched_cet = f'{date_part}T14:00:00+01:00'

        # Upload vertical 1000x1500 PNG if not yet uploaded
        if remote_name not in receipt['mediaUploads']:
            info = upload_png(token, local_png, remote_name)
            receipt['mediaUploads'][remote_name] = info
            save_receipt(receipt)
            uploaded_now += 1
            time.sleep(0.2)
        media_url = receipt['mediaUploads'][remote_name]['url']

        # Skip if already scheduled
        if key in receipt['scheduledPosts']:
            skipped_existing += 1
            continue
        if sched_utc[:16] in existing_dates:
            receipt['scheduledPosts'][key] = {
                'day': day,
                'slug': item['slug'],
                'kind': item['kind'],
                'postId': existing_dates[sched_utc[:16]],
                'boardId': pin['boardId'],
                'boardName': pin['boardName'],
                'scheduleDateUtc': sched_utc,
                'scheduleDateCet': sched_cet,
                'mediaUrl': media_url,
                'status': 'scheduled_existing_reconciled',
            }
            save_receipt(receipt)
            skipped_existing += 1
            continue

        payload = {
            'accountIds': [ACCOUNT_ID],
            'summary': pin['description'][:500],
            'media': [{'url': media_url, 'type': 'image/png'}],
            'status': 'scheduled',
            'scheduleDate': sched_utc,
            'type': 'post',
            'userId': USER_ID,
            'pinterestPostDetails': {
                'title': pin['title'][:100],
                'link': pin['link'],
                'pinterestBoards': [
                    {'accountId': ACCOUNT_ID, 'boards': [pin['boardId']]}
                ],
            },
        }
        code, resp = api_post(token, '/posts', payload)
        if code in (200, 201):
            post_obj = resp.get('results', {}).get('post') or resp.get('post') or resp
            post_id = post_obj.get('_id') or post_obj.get('id') or 'scheduled'
            receipt['scheduledPosts'][key] = {
                'day': day,
                'slug': item['slug'],
                'kind': item['kind'],
                'postId': post_id,
                'boardId': pin['boardId'],
                'boardName': pin['boardName'],
                'scheduleDateUtc': sched_utc,
                'scheduleDateCet': sched_cet,
                'mediaUrl': media_url,
                'status': 'scheduled',
                'createdAt': dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            save_receipt(receipt)
            scheduled_now += 1
        else:
            failed += 1
            receipt['errors'].append({
                'day': day, 'key': key, 'code': code, 'response': resp,
                'at': dt.datetime.now(dt.timezone.utc).isoformat(),
            })
            save_receipt(receipt)
        time.sleep(0.35)

    # Independent live verification readback
    live_after = list_all_scheduled_for_pinterest(token)
    live_after_sorted = sorted(live_after, key=lambda p: p.get('scheduleDate') or '')
    with_media = sum(1 for p in live_after_sorted if p.get('media'))
    with_board = sum(
        1 for p in live_after_sorted
        if (p.get('pinterestPostDetails') or {}).get('pinterestBoards')
    )
    board_counts = Counter()
    for p in live_after_sorted:
        pbs = (p.get('pinterestPostDetails') or {}).get('pinterestBoards') or []
        for pb in pbs:
            for bid in (pb.get('boards') or []):
                board_counts[bid] += 1

    receipt['verification'] = {
        'verifiedAt': dt.datetime.now(dt.timezone.utc).isoformat(),
        'liveScheduledCount': len(live_after_sorted),
        'liveWithMediaCount': with_media,
        'liveWithBoardCount': with_board,
        'boardCounts': dict(board_counts),
        'first5': [
            {
                'id': p.get('_id') or p.get('id'),
                'scheduleDate': p.get('scheduleDate'),
                'status': p.get('status'),
                'mediaCount': len(p.get('media') or []),
                'title': (p.get('pinterestPostDetails') or {}).get('title'),
                'boards': ((p.get('pinterestPostDetails') or {}).get('pinterestBoards') or [{}])[0].get('boards'),
                'link': (p.get('pinterestPostDetails') or {}).get('link'),
            }
            for p in live_after_sorted[:5]
        ],
        'last2': [
            {
                'id': p.get('_id') or p.get('id'),
                'scheduleDate': p.get('scheduleDate'),
                'status': p.get('status'),
                'mediaCount': len(p.get('media') or []),
                'title': (p.get('pinterestPostDetails') or {}).get('title'),
                'boards': ((p.get('pinterestPostDetails') or {}).get('pinterestBoards') or [{}])[0].get('boards'),
            }
            for p in live_after_sorted[-2:]
        ],
    }
    save_receipt(receipt)

    print(json.dumps({
        'uploadedNow': uploaded_now,
        'totalMediaUploaded': len(receipt['mediaUploads']),
        'scheduledNow': scheduled_now,
        'skippedExisting': skipped_existing,
        'failed': failed,
        'liveScheduledVerified': len(live_after_sorted),
        'liveWithMediaVerified': with_media,
        'liveWithBoardVerified': with_board,
        'boardCounts': dict(board_counts),
        'first5': receipt['verification']['first5'],
        'last2': receipt['verification']['last2'],
        'receiptFile': str(RECEIPT_FILE),
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
