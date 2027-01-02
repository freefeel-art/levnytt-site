#!/usr/bin/env python3
"""
LevNytt.se — Independent Google Search Console & Stabilization Monitor (Option B)

Zero dependency on Profit & Privilege / mlmtraining-new / olsp-new.
Authentication priority (all scoped to ~/.config/levnytt/, chmod 600):
  1. Service Account JSON:  ~/.config/levnytt/gsc-service-account.json
  2. Dedicated OAuth JSON:  ~/.config/levnytt/pengsamlare-gsc-oauth.json
  3. Unified OAuth JSON:    ~/.config/levnytt/pengsamlare-google-ops.json
  (Optional --legacy-token-file for one-time Phase 2 parity verification only.)

Outputs (inside gitignored ops/):
  - ops/state/gsc-monitor-latest.json
  - ops/logs/gsc-history/YYYY-MM-DD.json

Tracks Owner 2027-01-02 Controlled Stabilization Period (Option B) criteria:
  - Interim review: 2027-01-09
  - Stall threshold: 2027-01-14
  - Early B->C exit: rolling 3d avg >= 25 impr/day OR >= 15 active pages
  - Target review: 2027-01-27
  - 13 key pages URL Inspection (indexed/not-indexed + crawl timestamps)
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

STOCKHOLM_TZ = ZoneInfo("Europe/Stockholm")
REPO_ROOT = Path("/home/Yampales/levnytt-site")
CONFIG_DIR = Path("/home/Yampales/.config/levnytt")
DEFAULT_SA_FILE = CONFIG_DIR / "gsc-service-account.json"
DEFAULT_OAUTH_FILES = (
    CONFIG_DIR / "pengsamlare-gsc-oauth.json",
    CONFIG_DIR / "pengsamlare-google-ops.json",
)
STATE_FILE = REPO_ROOT / "ops" / "state" / "gsc-monitor-latest.json"
HISTORY_DIR = REPO_ROOT / "ops" / "logs" / "gsc-history"

SITE_PROPERTY = "sc-domain:levnytt.se"

OPTION_B_BENCHMARKS = {
    "mode": "OPTION_B_CONTROLLED",
    "approvedAt": "2027-01-02",
    "originalFreezeStart": "2026-12-30",
    "interimReviewDate": "2027-01-09",
    "stallThresholdDate": "2027-01-14",
    "targetEndDate": "2027-01-27",
    "earlyExit3dAvgImpr": 25.0,
    "earlyExitActivePages": 15,
    "preCrashDailyImprAvg": 121.6,
    "crashFloorDailyImprAvg": 4.0,
}

LEVNYTT_KEY_URLS = (
    ("https://levnytt.se/", "homepage"),
    ("https://levnytt.se/om-oss", "reindexed_entity_dec30"),
    ("https://levnytt.se/kreatin", "top_guide"),
    ("https://levnytt.se/c-vitamin", "top_guide"),
    ("https://levnytt.se/nattblindhet", "top_guide"),
    ("https://levnytt.se/antioxidanter-kosttillskott", "top_guide"),
    ("https://levnytt.se/fiberrika-livsmedel", "top_guide"),
    ("https://levnytt.se/direktforsaljning-fakta", "reindexed_mlm_dec30"),
    ("https://levnytt.se/nar-och-hur-ska-man-ta-omega-3", "reindexed_top_guide_dec30"),
    ("https://levnytt.se/neolife-omega-3-plus", "reindexed_product_dec30"),
    ("https://levnytt.se/neolife-pro-vitality", "product_page"),
    ("https://levnytt.se/magnesiumglycinat-och-somn", "reindexed_canary_dec30"),
    ("https://levnytt.se/kreatin-for-kvinnor", "canary_new_indexed_dec28"),
)


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _sign_rs256_openssl(signing_input: bytes, private_key_pem: str) -> bytes:
    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".pem") as kf:
        kf.write(private_key_pem)
        key_path = kf.name
    try:
        os.chmod(key_path, 0o600)
        proc = subprocess.run(
            ["openssl", "dgst", "-sha256", "-sign", key_path],
            input=signing_input,
            capture_output=True,
            check=True,
        )
        return proc.stdout
    finally:
        try:
            os.unlink(key_path)
        except OSError:
            pass


def get_service_account_token(sa_path: Path) -> tuple[str, dict[str, Any]]:
    sa = json.loads(sa_path.read_text(encoding="utf-8"))
    now = int(time.time())
    header = {"alg": "RS256", "typ": "JWT"}
    claim = {
        "iss": sa["client_email"],
        "scope": "https://www.googleapis.com/auth/webmasters.readonly",
        "aud": sa.get("token_uri", "https://oauth2.googleapis.com/token"),
        "iat": now,
        "exp": now + 3600,
    }
    signing_input = f"{_b64url(json.dumps(header).encode())}.{_b64url(json.dumps(claim).encode())}".encode("ascii")
    sig = _sign_rs256_openssl(signing_input, sa["private_key"])
    assertion = signing_input.decode("ascii") + "." + _b64url(sig)
    body = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": assertion,
    }).encode("utf-8")
    req = urllib.request.Request(
        claim["aud"],
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        tok = json.loads(resp.read().decode("utf-8"))
    return tok["access_token"], {
        "authMethod": "levnytt_service_account",
        "credentialFile": str(sa_path),
        "principal": sa.get("client_email"),
        "projectId": sa.get("project_id"),
    }


def get_oauth_token(oauth_path: Path) -> tuple[str, dict[str, Any]]:
    td = json.loads(oauth_path.read_text(encoding="utf-8"))
    body = urllib.parse.urlencode({
        "client_id": td["client_id"],
        "client_secret": td["client_secret"],
        "refresh_token": td["refresh_token"],
        "grant_type": "refresh_token",
    }).encode("utf-8")
    req = urllib.request.Request(
        td.get("token_uri", "https://oauth2.googleapis.com/token"),
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        tok = json.loads(resp.read().decode("utf-8"))
    return tok["access_token"], {
        "authMethod": "levnytt_oauth_pengsamlare",
        "credentialFile": str(oauth_path),
        "account": td.get("account", "pengsamlare@gmail.com"),
    }


def resolve_levnytt_gsc_token(
    sa_file: Path = DEFAULT_SA_FILE,
    oauth_files: tuple[Path, ...] = DEFAULT_OAUTH_FILES,
    legacy_token_file: Path | None = None,
) -> tuple[str, dict[str, Any]]:
    if legacy_token_file:
        return get_oauth_token(legacy_token_file)
    if sa_file.exists():
        return get_service_account_token(sa_file)
    for cand in oauth_files:
        if cand.exists():
            return get_oauth_token(cand)
    raise FileNotFoundError(
        f"No independent LevNytt GSC credentials found in {CONFIG_DIR}. "
        f"Expected {sa_file.name} or {oauth_files[0].name} / {oauth_files[1].name}."
    )


def gsc_request(url: str, access_token: str, payload: dict[str, Any] | None = None, timeout: int = 30) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "User-Agent": "LevNytt-GscMonitor/1.0",
    }
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    last_err: Exception | None = None
    for attempt in range(2):
        req = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code >= 500 and attempt == 0:
                time.sleep(2.0)
                continue
            raise
    assert last_err is not None
    raise last_err


def normalize_daily_series(rows: list[dict[str, Any]], start_date: dt.date, end_date: dt.date) -> list[dict[str, Any]]:
    by_date: dict[str, dict[str, Any]] = {}
    for row in rows or []:
        keys = row.get("keys") or []
        if not keys:
            continue
        d = str(keys[0])
        by_date[d] = {
            "date": d,
            "impressions": int(round(float(row.get("impressions", 0)))),
            "clicks": int(round(float(row.get("clicks", 0)))),
            "ctrPct": round(float(row.get("ctr", 0.0)) * 100.0, 2),
            "position": round(float(row.get("position", 0.0)), 1),
        }
    out: list[dict[str, Any]] = []
    cur = start_date
    while cur <= end_date:
        k = cur.isoformat()
        out.append(by_date.get(k, {"date": k, "impressions": 0, "clicks": 0, "ctrPct": 0.0, "position": 0.0}))
        cur += dt.timedelta(days=1)
    return out


def evaluate_option_b_recovery(
    daily_series: list[dict[str, Any]],
    recent_3d_pages_count: int,
    closed_cutoff: dt.date,
    today_se: dt.date,
) -> dict[str, Any]:
    closed = [r for r in daily_series if r["date"] <= closed_cutoff.isoformat()]
    last3 = closed[-3:] if len(closed) >= 3 else closed
    last2 = closed[-2:] if len(closed) >= 2 else closed
    avg_3d = round(sum(r["impressions"] for r in last3) / max(len(last3), 1), 1)
    avg_2d = round(sum(r["impressions"] for r in last2) / max(len(last2), 1), 1)
    pct_pre_crash = round((avg_2d / OPTION_B_BENCHMARKS["preCrashDailyImprAvg"]) * 100.0, 1)

    signals: list[str] = []
    if avg_3d >= OPTION_B_BENCHMARKS["earlyExit3dAvgImpr"]:
        signals.append(f"early_exit_impressions_met (3d avg {avg_3d}/d >= 25/d)")
    if recent_3d_pages_count >= OPTION_B_BENCHMARKS["earlyExitActivePages"]:
        signals.append(f"early_exit_pages_met ({recent_3d_pages_count} active pages >= 15)")

    early_exit_eligible = len(signals) > 0
    if early_exit_eligible:
        stage = "early_exit_eligible"
    elif avg_3d >= 10.0:
        stage = "early_recovery"
    else:
        stage = "depressed_floor"

    checkpoint_status = "pre_interim_review"
    if today_se >= dt.date.fromisoformat(OPTION_B_BENCHMARKS["targetEndDate"]):
        checkpoint_status = "target_window_reached"
    elif today_se >= dt.date.fromisoformat(OPTION_B_BENCHMARKS["stallThresholdDate"]):
        checkpoint_status = "stall_threshold_reached" if not early_exit_eligible else "recovering"
    elif today_se >= dt.date.fromisoformat(OPTION_B_BENCHMARKS["interimReviewDate"]):
        checkpoint_status = "interim_review_reached"

    return {
        "benchmarks": OPTION_B_BENCHMARKS,
        "closedCutoffDate": closed_cutoff.isoformat(),
        "recent2dAvgImpr": avg_2d,
        "recent3dAvgImpr": avg_3d,
        "recent3dActivePages": recent_3d_pages_count,
        "recoveryPctOfPreCrash": pct_pre_crash,
        "earlyExitEligible": early_exit_eligible,
        "recoveryStage": stage,
        "checkpointStatus": checkpoint_status,
        "recoverySignals": signals,
    }


def collect_snapshot(access_token: str, auth_meta: dict[str, Any], *, inspect_urls: bool = True) -> dict[str, Any]:
    now_se = dt.datetime.now(STOCKHOLM_TZ)
    today_se = now_se.date()
    closed_cutoff = today_se - dt.timedelta(days=2)
    start_90d = closed_cutoff - dt.timedelta(days=89)
    start_28d = closed_cutoff - dt.timedelta(days=27)
    start_3d = closed_cutoff - dt.timedelta(days=2)

    enc = urllib.parse.quote(SITE_PROPERTY, safe="")
    query_url = f"https://www.googleapis.com/webmasters/v3/sites/{enc}/searchAnalytics/query"

    daily_rows = gsc_request(query_url, access_token, {
        "startDate": start_90d.isoformat(),
        "endDate": today_se.isoformat(),
        "dimensions": ["date"],
        "rowLimit": 250,
    }).get("rows", [])
    daily_series = normalize_daily_series(daily_rows, start_90d, today_se)

    agg_28 = gsc_request(query_url, access_token, {
        "startDate": start_28d.isoformat(),
        "endDate": closed_cutoff.isoformat(),
    }).get("rows", [])
    agg_90 = gsc_request(query_url, access_token, {
        "startDate": start_90d.isoformat(),
        "endDate": closed_cutoff.isoformat(),
    }).get("rows", [])
    pages_3d = gsc_request(query_url, access_token, {
        "startDate": start_3d.isoformat(),
        "endDate": closed_cutoff.isoformat(),
        "dimensions": ["page"],
        "rowLimit": 250,
    }).get("rows", [])
    queries_3d = gsc_request(query_url, access_token, {
        "startDate": start_3d.isoformat(),
        "endDate": closed_cutoff.isoformat(),
        "dimensions": ["query"],
        "rowLimit": 100,
    }).get("rows", [])
    sitemaps = gsc_request(
        f"https://www.googleapis.com/webmasters/v3/sites/{enc}/sitemaps",
        access_token,
    ).get("sitemap", [])

    def _tot(rows: list[dict[str, Any]]) -> dict[str, Any]:
        r = rows[0] if rows else {}
        return {
            "clicks": int(round(float(r.get("clicks", 0)))),
            "impressions": int(round(float(r.get("impressions", 0)))),
            "ctrPct": round(float(r.get("ctr", 0.0)) * 100.0, 2),
            "position": round(float(r.get("position", 0.0)), 1),
        }

    key_page_indexing: dict[str, Any] = {"checkedCount": 0, "indexedCount": 0, "urls": []}
    if not inspect_urls and STATE_FILE.exists():
        try:
            prev = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if (prev.get("keyPageIndexing") or {}).get("checkedCount", 0) > 0:
                key_page_indexing = {**prev["keyPageIndexing"], "preservedFromPriorInspect": prev.get("fetchedAt")}
        except Exception:
            pass
    if inspect_urls:
        inspect_endpoint = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
        for url, role in LEVNYTT_KEY_URLS:
            try:
                res = gsc_request(inspect_endpoint, access_token, {
                    "inspectionUrl": url,
                    "siteUrl": SITE_PROPERTY,
                })
                idx = (res.get("inspectionResult") or {}).get("indexStatusResult") or {}
                verdict = idx.get("verdict")
                cov = idx.get("coverageState")
                indexed = verdict == "PASS"
                key_page_indexing["urls"].append({
                    "url": url,
                    "role": role,
                    "verdict": verdict,
                    "coverageState": cov,
                    "lastCrawlTime": idx.get("lastCrawlTime"),
                    "indexed": indexed,
                })
                key_page_indexing["checkedCount"] += 1
                if indexed:
                    key_page_indexing["indexedCount"] += 1
            except Exception as exc:
                key_page_indexing["urls"].append({
                    "url": url,
                    "role": role,
                    "error": str(exc),
                    "indexed": None,
                })

    recovery = evaluate_option_b_recovery(daily_series, len(pages_3d), closed_cutoff, today_se)
    return {
        "schemaVersion": 1,
        "fetchedAt": dt.datetime.now(dt.timezone.utc).isoformat(),
        "stockholmDate": today_se.isoformat(),
        "property": SITE_PROPERTY,
        "auth": auth_meta,
        "window28d": {"range": f"{start_28d.isoformat()}..{closed_cutoff.isoformat()}", **_tot(agg_28)},
        "window90d": {"range": f"{start_90d.isoformat()}..{closed_cutoff.isoformat()}", **_tot(agg_90)},
        "dailyLast14d": daily_series[-14:],
        "topQueries3d": [
            {
                "query": r["keys"][0],
                "impressions": int(round(float(r.get("impressions", 0)))),
                "clicks": int(round(float(r.get("clicks", 0)))),
                "position": round(float(r.get("position", 0.0)), 1),
            }
            for r in sorted(queries_3d, key=lambda x: x.get("impressions", 0), reverse=True)[:15]
        ],
        "sitemaps": [
            {
                "path": s.get("path"),
                "lastSubmitted": s.get("lastSubmitted"),
                "lastDownloaded": s.get("lastDownloaded"),
                "errors": s.get("errors"),
                "warnings": s.get("warnings"),
            }
            for s in sitemaps
        ],
        "keyPageIndexing": key_page_indexing,
        "optionBRecovery": recovery,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Independent LevNytt GSC & Option B stabilization monitor")
    ap.add_argument("--no-inspect", action="store_true", help="Skip 13-URL Inspection calls")
    ap.add_argument("--dry-run", action="store_true", help="Print JSON summary without writing state")
    ap.add_argument("--compare-legacy", type=Path, help="Compare independent credentials against legacy token file for Phase 2 parity verification")
    ap.add_argument("--legacy-token-file", type=Path, help="Read-only fallback token file (Phase 2 shadow comparison only)")
    args = ap.parse_args()

    try:
        token, meta = resolve_levnytt_gsc_token(legacy_token_file=args.legacy_token_file)
    except FileNotFoundError as exc:
        print(json.dumps({"status": "MISSING_CREDENTIALS", "error": str(exc)}, ensure_ascii=False))
        return 2

    snap = collect_snapshot(token, meta, inspect_urls=not args.no_inspect)

    if args.compare_legacy:
        leg_token, leg_meta = resolve_levnytt_gsc_token(legacy_token_file=args.compare_legacy)
        leg_snap = collect_snapshot(leg_token, leg_meta, inspect_urls=not args.no_inspect)
        parity = {
            "w28Match": snap["window28d"] == leg_snap["window28d"],
            "w90Match": snap["window90d"] == leg_snap["window90d"],
            "indexedCountMatch": snap["keyPageIndexing"]["indexedCount"] == leg_snap["keyPageIndexing"]["indexedCount"],
            "independent": {"auth": snap["auth"], "w28": snap["window28d"], "indexed": snap["keyPageIndexing"]["indexedCount"]},
            "legacy": {"auth": leg_snap["auth"], "w28": leg_snap["window28d"], "indexed": leg_snap["keyPageIndexing"]["indexedCount"]},
        }
        snap["parityCheck"] = parity

    if not args.dry_run:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        HISTORY_DIR.mkdir(parents=True, exist_ok=True)
        tmp = STATE_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, STATE_FILE)
        hist = HISTORY_DIR / f"{snap['stockholmDate']}.json"
        hist.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": "OK",
        "property": snap["property"],
        "authMethod": snap["auth"]["authMethod"],
        "window28d": snap["window28d"],
        "indexed": f"{snap['keyPageIndexing']['indexedCount']}/{snap['keyPageIndexing']['checkedCount']}",
        "recoveryStage": snap["optionBRecovery"]["recoveryStage"],
        "parityCheck": snap.get("parityCheck"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
