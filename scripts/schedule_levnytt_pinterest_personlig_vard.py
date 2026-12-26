#!/usr/bin/env python3
"""
Idempotent uploader + scheduler for the 6-pin Swedish LevNytt Personlig vard
Pinterest campaign (1000x1500 vertical PNGs -> verified public boards)
via Community Builder Social Planner API v2 (0 EUR extra cost).

Guarantees:
- Reads live scheduled Pinterest posts first to avoid any slot collision or duplicate link.
- Never prints CB_API_TOKEN.
- Verifies all scheduled posts via live readback before reporting success.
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
ACCOUNT_ID = '6b2ca9829037044e96a43003_GSInZxexJyODz5tKWVuH_1151232860905492964_profile'
API_BASE = f'https://services.leadconnectorhq.com/social-media-posting/{LOCATION_ID}'
ENV_FILE = Path('/home/Yampales/olsp-new/.env.cb')
PACK_DIR = Path('/home/Yampales/profitandprivilege-media/levnytt-social-personlig-vard-2026-12')
QUEUE_FILE = PACK_DIR / 'pinterest-queue-personlig-vard.json'
RECEIPT_FILE = PACK_DIR / 'cb-pinterest-schedule-receipt.json'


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
        'accountId': ACCOUNT_ID,
        'platform': 'pinterest',
        'username': 'Levnytt',
        'campaign': 'levnytt-personlig-vard-2026q4',
        'mediaUploads': {},
        'scheduledPosts': {},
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
    ], capture_output=True, text=True, timeout=45)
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


def pick_open_slots(existing_live: list[dict], count: int) -> list[tuple[str, str]]:
    """
    Pick `count` distinct future slots with zero collision against existing Pinterest posts.
    Prefers 14:00 CET (13:00 UTC) on dates with no scheduled pin yet, then 18:00 CET (17:00 UTC)
    spaced every 2 days starting 2026-12-27 so pins stay well separated from the 14:00 CET queue.
    """
    now_utc = dt.datetime.now(dt.timezone.utc)
    min_utc = now_utc + dt.timedelta(minutes=45)

    occupied_exact = set()
    occupied_dates = set()
    for p in existing_live:
        sd = (p.get('scheduleDate') or '')
        if len(sd) >= 16:
            occupied_exact.add(sd[:16])
            occupied_dates.add(sd[:10])

    slots: list[tuple[str, str]] = []
    used_dates: set[str] = set()

    # Pass 1: Look for completely empty dates in the next 14 days at 14:00 CET (13:00 UTC)
    start_day = dt.date(2026, 12, 27)
    for offset in range(0, 14):
        d = start_day + dt.timedelta(days=offset)
        ds = d.isoformat()
        cand_dt = dt.datetime(d.year, d.month, d.day, 13, 0, tzinfo=dt.timezone.utc)
        utc_str = f'{ds}T13:00:00.000Z'
        cet_str = f'{ds}T14:00:00+01:00'
        if cand_dt >= min_utc and ds not in occupied_dates and utc_str[:16] not in occupied_exact:
            slots.append((utc_str, cet_str))
            used_dates.add(ds)
            occupied_exact.add(utc_str[:16])
            if len(slots) == count:
                return slots

    # Pass 2: Fill remaining pins at 18:00 CET (17:00 UTC) on distinct days (every 2 days from Dec 27)
    for offset in range(0, 30):
        d = start_day + dt.timedelta(days=offset)
        ds = d.isoformat()
        if ds in used_dates:
            continue
        # Avoid back-to-back 18:00 CET if possible by preferring even offsets first
        cand_dt = dt.datetime(d.year, d.month, d.day, 17, 0, tzinfo=dt.timezone.utc)
        utc_str = f'{ds}T17:00:00.000Z'
        cet_str = f'{ds}T18:00:00+01:00'
        if cand_dt >= min_utc and utc_str[:16] not in occupied_exact:
            slots.append((utc_str, cet_str))
            used_dates.add(ds)
            occupied_exact.add(utc_str[:16])
            if len(slots) == count:
                break

    if len(slots) < count:
        raise RuntimeError(f'Could only find {len(slots)} open slots for {count} pins')
    # Sort chronologically so pin 1..6 publish in order
    slots.sort(key=lambda x: x[0])
    return slots


def main():
    token = load_token()
    queue = json.loads(QUEUE_FILE.read_text(encoding='utf-8'))['pins']
    receipt = load_receipt()
    save_receipt(receipt)

    existing_live = list_all_scheduled_for_pinterest(token)
    existing_by_link = {}
    for p in existing_live:
        link = ((p.get('pinterestPostDetails') or {}).get('link') or '').strip()
        if link:
            existing_by_link[link] = p

    # Count how many still need scheduling
    need_schedule = [
        item for item in queue
        if item['idempotencyKey'] not in receipt['scheduledPosts']
        and item['link'] not in existing_by_link
    ]
    open_slots = pick_open_slots(existing_live, len(need_schedule)) if need_schedule else []
    slot_iter = iter(open_slots)

    uploaded_now = 0
    scheduled_now = 0
    skipped_existing = 0
    failed = 0

    for item in queue:
        key = item['idempotencyKey']
        remote_name = item['remoteName']
        local_png = PACK_DIR / item['imageFile']

        if remote_name not in receipt['mediaUploads']:
            info = upload_png(token, local_png, remote_name)
            receipt['mediaUploads'][remote_name] = info
            save_receipt(receipt)
            uploaded_now += 1
            time.sleep(0.25)
        media_url = receipt['mediaUploads'][remote_name]['url']

        if key in receipt['scheduledPosts']:
            skipped_existing += 1
            continue

        if item['link'] in existing_by_link:
            ep = existing_by_link[item['link']]
            receipt['scheduledPosts'][key] = {
                'num': item['num'],
                'slug': item['slug'],
                'kind': item['kind'],
                'postId': ep.get('_id') or ep.get('id'),
                'boardId': item['boardId'],
                'boardName': item['boardName'],
                'scheduleDateUtc': ep.get('scheduleDate'),
                'link': item['link'],
                'mediaUrl': media_url,
                'status': 'scheduled_existing_reconciled',
            }
            save_receipt(receipt)
            skipped_existing += 1
            continue

        sched_utc, sched_cet = next(slot_iter)
        payload = {
            'accountIds': [ACCOUNT_ID],
            'summary': item['description'][:500],
            'media': [{'url': media_url, 'type': 'image/png'}],
            'status': 'scheduled',
            'scheduleDate': sched_utc,
            'type': 'post',
            'userId': USER_ID,
            'pinterestPostDetails': {
                'title': item['title'][:100],
                'link': item['link'],
                'pinterestBoards': [
                    {'accountId': ACCOUNT_ID, 'boards': [item['boardId']]}
                ],
            },
        }
        code, resp = api_post(token, '/posts', payload)
        if code in (200, 201):
            post_obj = resp.get('results', {}).get('post') or resp.get('post') or resp
            post_id = post_obj.get('_id') or post_obj.get('id') or 'scheduled'
            receipt['scheduledPosts'][key] = {
                'num': item['num'],
                'slug': item['slug'],
                'kind': item['kind'],
                'postId': post_id,
                'boardId': item['boardId'],
                'boardName': item['boardName'],
                'scheduleDateUtc': sched_utc,
                'scheduleDateCet': sched_cet,
                'title': item['title'],
                'link': item['link'],
                'mediaUrl': media_url,
                'status': 'scheduled',
                'createdAt': dt.datetime.now(dt.timezone.utc).isoformat(),
            }
            save_receipt(receipt)
            scheduled_now += 1
            time.sleep(0.3)
        else:
            failed += 1
            receipt['errors'].append({
                'key': key,
                'code': code,
                'resp': resp,
                'at': dt.datetime.now(dt.timezone.utc).isoformat(),
            })
            save_receipt(receipt)

    # Live readback verification
    live_after = list_all_scheduled_for_pinterest(token)
    live_by_id = {(p.get('_id') or p.get('id')): p for p in live_after}

    verified = []
    missing = []
    for item in queue:
        key = item['idempotencyKey']
        rec = receipt['scheduledPosts'].get(key)
        if not rec:
            missing.append(key)
            continue
        lp = live_by_id.get(rec['postId'])
        if not lp:
            missing.append(key)
            continue
        pdet = lp.get('pinterestPostDetails') or {}
        verified.append({
            'num': item['num'],
            'postId': rec['postId'],
            'status': lp.get('status'),
            'scheduleDateUtc': lp.get('scheduleDate'),
            'scheduleDateCet': rec.get('scheduleDateCet'),
            'boardName': rec['boardName'],
            'boardId': rec['boardId'],
            'mediaCount': len(lp.get('media') or []),
            'title': pdet.get('title'),
            'link': pdet.get('link'),
        })

    receipt['liveVerification'] = {
        'verifiedAt': dt.datetime.now(dt.timezone.utc).isoformat(),
        'totalLivePinterestScheduled': len(live_after),
        'campaignVerifiedCount': len(verified),
        'missingKeys': missing,
        'verifiedPins': verified,
    }
    save_receipt(receipt)

    print(json.dumps({
        'uploadedNow': uploaded_now,
        'scheduledNow': scheduled_now,
        'skippedExisting': skipped_existing,
        'failed': failed,
        'totalLivePinterestScheduled': len(live_after),
        'campaignVerifiedCount': len(verified),
        'missingKeys': missing,
        'receiptFile': str(RECEIPT_FILE),
        'verifiedPins': verified,
    }, indent=2, ensure_ascii=False))

    if failed > 0 or missing:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
