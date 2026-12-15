# Siona Trace — 5-Minute Demo Script (INC-001: Stores Tailgating)

## 1. Setup (30s)
- Backend running with `SIONA_DEMO_SEED=1` (`SIMULATED DATA` banner visible at top).
- Open `http://localhost:5173/login`.

## 2. Operator Flow (2 min)
1. Sign in as `operator` / `demo-password-123`.
2. Open **Alerts** (`/alerts`): show unidentified (`UNKNOWN`) and restricted-zone candidate alerts (`"Needs review."` — never states identity as fact).
3. Open **Floor Plan** (`/layout`): show factory zones, camera placement, and the excluded restroom zone (`Recognition Disabled at Ingestion`).
4. Open **Review** (`/review`):
   - Point out **blurred-by-default faces** and amber **Unverified** badges.
   - Click **Reveal Faces (Audited)** (logged in audit trail).
   - Use keyboard shortcut `C` (Confirm) or `R` (Reject) on a candidate.

## 3. Investigator & Audit Flow (2 min)
1. Sign in as `investigator` / `demo-password-123`.
2. Open **Cases** (`/cases`): create a case for the Stores tailgating incident (`INC-001`) with a written reason and time window.
3. Explain separation of duties: Investigator cannot approve their own case; Approver must sign off before movement search is unlocked.
4. Open **Audit** (`/audit`): click **Verify Chain** to prove the hash-chained log is intact.
