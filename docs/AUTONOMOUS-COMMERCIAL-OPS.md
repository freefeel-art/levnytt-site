# LevNytt.se — Permanent Autonomous Commercial Operating System

**Status:** ACTIVE — Independent from Profit & Privilege (Owner decision 2027-01-02)  
**North Star:** *Value Before Profit. Consult, Don't Sell.* / *Förstå först. Bestäm sedan.*  
**Canonical Rules:** `AGENTS.md` | **NeoLife Compliance & 282-Asset Library:** `docs/NEOLIFE-COMPLIANCE-AND-UTILIZATION-GUIDE.md`

---

## 1. Independent Architecture (No P&P Coupling)

| Component | Implementation | Isolation Boundary |
|---|---|---|
| **Scheduler** | `systemd --user` `levnytt-daily-ops.timer` (`08:00` & `16:00` `Europe/Stockholm`, `Linger=yes`) | Independent of `pp-ops-status.timer`, `pp-urgent-watch.timer`, and `cashbackkollen-daily-ops.timer`. |
| **Runner** | `scripts/levnytt-autonomous-ops.mjs` | Local flock `ops/.levnytt.operation-lock` (never acquires `business-operator.operation-lock`). |
| **Work Queue & Ledger** | `ops/work-queue.json`, `ops/decisions-ledger.json` (gitignored, never deployed to Cloudflare Pages) | Zero dependency on `/home/Yampales/pp-decisions-ledger.json` or `/home/Yampales/olsp-new/state/`. |
| **Release Gate** | `scripts/release-gate.mjs` via `.git/hooks/pre-push` | Uses `~/.config/levnytt/release-approvals/` (zero `olsp-new` dependency). |
| **Google Search Console** | `sc-domain:levnytt.se` via `scripts/levnytt-gsc-monitor.py` & `scripts/levnytt_gsc_baseline.py` | Dedicated `pengsamlare@gmail.com` OAuth (`levnytt-ops` GCP project, `webmasters.readonly`, `chmod 600` at `~/.config/levnytt/pengsamlare-google-ops.json`); independent DNS TXT ownership verified 2027-01-02 (100% history preserved; zero `mlmtraining-new/state/gsc_token.json` dependency). |
| **Gmail & `hej@levnytt.se`** | `scripts/levnytt-email-ops.mjs` (invoked by `levnytt-autonomous-ops.mjs`) | Dedicated `pengsamlare@gmail.com` OAuth (`levnytt-ops`, `gmail.modify`, `~/.config/levnytt/pengsamlare-google-ops.json`, client JSON at `~/.config/levnytt/oauth-client.json`). Cloudflare Email Routing rule `5646ee47d5474780a2894ef9c3644d18` forwards `hej@levnytt.se` (and catch-all) directly to `pengsamlare@gmail.com` (verified delivered 2027-01-02, SPF/DKIM/DMARC pass). Zero `CDP 9222` dependency; strictly excludes `-label:@refunder`, never deletes messages or touches `~/.config/cashbackkollen/`. |
| **Social Publishing Pipe** | Existing `scripts/levnytt_official_continuous.py` & `scripts/levnytt_neolife_events.mjs` | Uses CB Social Planner strictly as a technical publishing pipe for FB `LevNytt`, IG `levnytt.se`, Pinterest `LevNytt` (226+ scheduled posts preserved; zero P&P branding or CRM contact mixing). |
| **Hosting & Analytics** | Cloudflare Pages (`levnytt.se`) + `_worker.js` + D1 `levnytt-cta-events` | Already isolated by zone, Pages project, and D1 database. |

---

## 2. Single-Writer Cutover & Parallel Verification Protocol

To guarantee **zero double-scheduling, zero double-sending, and zero state corruption** during transition from P&P to independent LevNytt operations:

1. `ops/state/runtime-mode.json` explicitly declares `writeAuthority`:
   - `"shadow_readonly"` — LevNytt timer runs telemetry, GSC, Gmail read/classification, and readiness checks only; **0** Social Planner writes and **0** outbound emails while legacy P&P hooks still own writes.
   - `"levnytt_primary"` — LevNytt timer owns ALL LevNytt writes (Social Planner scheduling, NeoLife event scheduling, email actions/replies, state updates). On the exact minute `writeAuthority` switches to `"levnytt_primary"`, legacy P&P LevNytt write branches are disabled/removed so only ONE pipeline writes.
2. **Independence test requirement:** Verify that `levnytt-daily-ops.service` completes with exit code `0` even when `pp-ops-status.timer` / `pp-urgent-watch.timer` are stopped or P&P state is unavailable.

---

## 3. Daily Autonomous Cycle (`levnytt-daily-ops.timer`)

### Morning Full Cycle (`08:00 Europe/Stockholm`)
1. **Acquire local lock** (`ops/.levnytt.operation-lock`).
2. **GSC & Stabilization Check:** Fetch `sc-domain:levnytt.se` 7d/14d/28d/90d performance + 13 key-page URL inspections. Evaluate Option B checkpoints (`2027-01-09` interim, `2027-01-14` stall threshold, early B→C exit: 3d avg `>= 25` impr/day or `>= 15` active pages).
3. **Email & NeoLife Event Loop (End-to-End):**
   - Scan `pengsamlare@gmail.com` for NeoLife (`label:neolife-northern-europe`, `@neolife.com`, `se.neolifeshop.com`), `hej@levnytt.se` forwarded consumer inquiries, and `sc-noreply@google.com` (`levnytt.se` only).
   - Strictly ignore `label:@refunder` and all non-LevNytt threads; never delete messages or modify Cashbackkollen labels.
   - **Real actions + verified receipts:**
     - Public NeoLife Northern Europe events → schedule via `levnytt_neolife_events.mjs`, record verified receipt, mark thread handled in `ops/state/email-handled.json`.
     - Incoming consumer questions (`hej@levnytt.se`) → factual, hype-free Swedish reply via guarded sender (daily cap `10/day`, append-only `ops/logs/sent-emails.jsonl`, deduplication & opt-out guard), mark handled with sent message ID.
     - GSC / technical alerts → create or execute bounded queue item in `ops/work-queue.json`, mark handled with action receipt.
     - Order confirmations / distributor notices / billing → log non-PII summary in `ops/logs/commercial-events.jsonl`; escalate to Owner ONLY if personal action is required.
4. **Social Calendar & Measurement:** Run `levnytt_official_continuous.py` (measurement + rolling gap check respecting 08/12/18 CET January cadence, Del 1–10 preservation, and weekly NotebookLM reserved slots).
5. **Work Queue & Lightweight News/Consumer Radar:** Review `ops/work-queue.json` (LinkedIn `115999761`, Pinterest continuity, `$0` Swedish nutrition/consumer RSS radar, permitted bounded tasks). Never contact major media without Owner go-ahead.
6. **Daily Report:** Write concise verified status to `ops/reports/daily-YYYY-MM-DD.md` and `ops/state/latest-status.json`. Missing metrics are always `NOT_VERIFIED`, never `0`.

### Afternoon Light Check (`16:00 Europe/Stockholm`)
- Local lock → Gmail & `hej@levnytt.se` check → NeoLife Northern Europe public event check → critical alert check (`0 €`, seconds).

---

## 4. Continuity & Rollback

- **Pre-independence Git tag:** `snapshot/pre-independence-20270102` (`83caf5fb387cff59adc147ff71018ad4af123500`).
- **Rollback of web changes:** `git revert` or reset to tag (`< 2 min` on Cloudflare Pages).
- **Rollback of Google/Gmail cutover:** Legacy `gsc_token.json` (`hermes3-504003`) remains untouched for OLSP/P&P/Cashbackkollen; LevNytt switches only after verified parallel read parity.
- **Cashbackkollen safety check:** Verify `~/.config/cashbackkollen/email-sync-health.json` remains `healthy: true` after every Google/Gmail milestone.
