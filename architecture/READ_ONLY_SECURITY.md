# SEYONEX AI — Strict Read-Only Security & Prompt-Injection Defense

## 1. Non-Negotiable Operational Boundary
SEYONEX AI is an **advisory intelligence system**, never an autonomous operating system:
- `SEYONEX_READ_ONLY_MODE = true` and `SEYONEX_ALLOW_REMEDIATION_EXECUTION = false` enforced in `backend/config.py`.
- Database schema enforces `CheckConstraint("is_read_only = 1")` on `data_sources` and `CheckConstraint("executed_remediation = 0")` on `approval_decisions`.
- FastAPI CORS allows only `GET`, `POST`, and `OPTIONS`; no operational mutation endpoint exists anywhere in `backend/api/routes.py`.

## 2. Layered Technical Controls (`backend/security/`)
1. **Tool Allowlisting (`guardrails.py`):** Only the 8 `*_readonly` tools in `ALLOWED_TOOL_NAMES` with `access_level == "READ_ONLY"` may execute. Any write verb (`restart`, `deploy`, `delete`, `drop`, `alter`, `exec`, `mutate`, etc.) raises `ReadOnlyPolicyError`.
2. **SELECT-Only SQL Enforcement (`validate_sql_select_only`):** Rejects stacked statements (`;`) and any non-`SELECT`/`WITH` keyword (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, `EXEC`, etc.).
3. **GET/HEAD-Only HTTP Connectors (`validate_http_method`):** Blocks `POST`, `PUT`, `DELETE`, `PATCH` on external observability queries.
4. **Secret & PII Masking (`mask_secrets_and_pii`):** Redacts Bearer tokens, API keys, GCP/AWS keys, private keys, emails, SSNs, and card numbers prior to storage or analysis.
5. **Prompt-Injection Quarantine (`sanitizer.py`):** Scans untrusted logs, telemetry, and configuration payloads for instruction-override, role-hijack, tool-escalation, and destructive shell patterns, neutralizing matches and wrapping observations in `<UNTRUSTED_OBSERVATION policy="DATA_ONLY_NEVER_INSTRUCTIONS">`.
6. **RBAC & Immutable Audit Trail (`rbac.py`, `audit.py`):** Authorizes every action against read-only roles (`SRE_APPROVER`, `INVESTIGATOR_VIEWER`, `SECURITY_AUDITOR`) and logs every tool execution and approval decision to `audit_logs`.
