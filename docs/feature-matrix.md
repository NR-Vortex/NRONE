# NRONEVPN — Feature Matrix

Release 0 audit based on the current repository. This document is intentionally conservative: `Partial` means the code exists but is not production-complete.

## Release 1 correction status

| Area | Status | Notes |
|---|---|---|
| Alembic baseline and startup safety | Implemented, unverified locally | Startup no longer runs `create_all`; existing DB stamp procedure documented |
| Telegram WebApp sessions | Implemented, unverified locally | HMAC, age/future checks, hashed short-lived sessions and revocation |
| Audit integrity | Implemented, unverified locally | Recursive redaction and append-only SQLite triggers |
| RBAC handler migration | In progress | Legacy Telegram handlers still contain scattered checks |
| Automated verification | Not run locally | Python executable unavailable in current environment |

| Domain | Current state | Target release | Main gap |
|---|---|---|---|
| Database | Partial | R1 | No versioned migration system; `create_all` is still used |
| Authentication | Partial | R1 | Telegram Mini App HMAC exists, RBAC does not |
| Admin roles | Missing | R1 | Only `ADMIN_IDS` exists |
| Audit log | Missing | R1 | Sensitive admin actions are not centrally recorded |
| VPN adapters | Partial | R2 | XUI login/inbounds exist; version and provisioning endpoints are incomplete |
| Multi-panel | Partial | R2 | VpnPanel model exists; adapter registry is missing |
| Inbound management | Partial | R2 | Listing exists; full CRUD and capacity policy are missing |
| Product catalog | Partial | R3 | Add/list/toggle exist; full edit, limits and recommendation rules are missing |
| Orders | Partial | R3 | Some in-memory shop flow remains |
| Subscriptions | Partial | R3 | Model exists; idempotent provisioning and lifecycle jobs are missing |
| Wallet ledger | Partial | R4 | Credit/debit helpers exist; immutable ledger and reconciliation are missing |
| Payments | Partial | R4 | Manual receipt flow exists; online adapters and idempotency are missing |
| Gift codes | Partial | R5 | Basic creation/list exists; product/user limits and redemption audit are missing |
| Referral | Partial | R5 | Models exist; full reward rules and reports are missing |
| Resellers | Missing | R5 | No roles, pricing or reseller wallet |
| Telegram bot | Partial | R6 | Many handlers exist; duplicated routes and placeholders remain |
| Text/button settings | Partial | R6 | BotSetting API exists; bot handlers do not consume settings centrally |
| Mini App | Partial | R7 | Secure summary/list APIs exist; CRUD pages and full auth UX are missing |
| Support/tickets | Partial | R8 | Basic ticket model/handlers exist; assignment, priority and attachments are missing |
| Reporting | Partial | R9 | Report group/topics exist; event coverage and exports are incomplete |
| Backup/Cron | Partial | R9 | Manual backup script exists; scheduled jobs and restore workflow are missing |
| Installer/update | Partial | R10 | Installer and update script exist; migrations, rollback and health checks need hardening |
| Tests | Missing | Every release | No unit/integration test suite is present |

## Release 0 findings

- The repository is a Python/aiogram/SQLAlchemy project with a FastAPI Mini App API.
- SQLite is the current database; there is no Alembic migration tree.
- `backend/services/xui_client.py` still contains an unverified version endpoint.
- Several Telegram handlers still intentionally return placeholder or “coming soon” messages.
- There is no automated test directory or CI test workflow.
- Secrets and database files are excluded from Git, but production secrets must still be rotated if exposed.

## Delivery rule

Each release must add migrations, tests, documentation and an explicit list of remaining gaps. No placeholder handler is considered complete.
