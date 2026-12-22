# SEYONEX AI — Live Demonstration Script

## Pre-Demo Verification
1. Start backend: `.\.venv\Scripts\python.exe -m uvicorn backend.main:app --port 8000`
2. Start frontend: `cd frontend && npm run dev`
3. Open `http://localhost:5173` (Executive Dashboard).

## Act 1 — Level 01: Detection & Unseen Failure Investigation (2 min)
1. Click **Investigate Signal** in the top navigation bar.
2. Select **`[UNSEEN] Internal Telemetry Relay mTLS Certificate Expiration (quantum-relay-hub)`** and **`LEVEL 01 ONLY`**.
3. Click **Launch Investigation** and observe WebSocket live completion.
4. Navigate to **Incident Detection Center**: highlight `Z-Score`, `IsolationForest` anomaly score, and `[SIMULATED]` origin badge.
5. Open **Evidence DNA Graph**: click an `EV-xxx` node in React Flow to verify exact `reference_id`, `timestamp`, and `integrity_status: verified`.
6. Open **Hypothesis Tournament** & **Incident Time Machine**: show competing hypotheses ranked purely on evidence without hardcoded service rules.

## Act 2 — Safety Gate: False Alarm & INCONCLUSIVE Handling (1 min)
1. Trigger **`[UNSEEN] Scheduled Weekly Snapshot Read Latency Micro-Burst`** → show ML detector filters it as `FALSE_ALARM`.
2. Trigger **`[UNSEEN] Unclassified Intermittent Latency Anomaly (Missing Downstream Telemetry)`** → show Agent 08 (`Evidence Validator`) refuses to guess and outputs **`INCONCLUSIVE`**.

## Act 3 — Level 02: Remediation Advisory & Human Approval (2 min)
1. Trigger **`[UNSEEN] GCP BigQuery Streaming Insert Slot Contention`** with **`LEVEL 01 + LEVEL 02`**.
2. Open **Remediation Advisory**: walk through risks, prerequisites, validation procedure, and rollback plan.
3. Open **Investigation Reports**: download `approval_package.json` and `approval_report.md`.
4. Open **Approval Management**: enter engineer ID `sre.lead`, rationale, and click **APPROVE (Record Only)**.
5. Point out `executed_remediation=false` banner and open **Security & Audit Center** to prove zero production mutations occurred.
