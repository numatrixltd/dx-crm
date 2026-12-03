# DX Customer 360 CS workspace

This package is the DX-hosted test application. It includes a FastAPI server, a shared frontend, a PostgreSQL Docker configuration, a SQLite local test mode and role-based staff access. A separate private Sites preview uses fictional records; no historical customer data is in that preview or this source archive.

## Business rules

- Queue eligibility: at least one retained completed purchase from the same calendar date five years earlier through today, inclusive, and at least 15 calendar days since the **first recorded** completed purchase. Timezone: Asia/Dhaka. A first purchase on 1 Nov can first appear on 16 Nov. New sales do not reset the first-purchase wait for existing customers.
- Order: oldest last purchase first, then oldest first purchase, then stable customer ID. The age gate also applies to direct customer URLs and scheduled activities. Dates describe recorded history; gaps in ERP history cannot prove a customer's true first purchase.
- Gifts are excluded. Y and N are completed; N is still awaiting internal checking. A fully returned or voided line with a verified line reference cannot qualify a customer. Historical unlinked returns remain flagged for CS review. A partial return retains the remaining units.
- Cohort rules can overlap. They match an individual purchase by category, date and actual paid unit value. Original 2019–2025 offer definitions are retained; no supplied transactions from 2019–2020 are invented. A cohort's date definition does not override the rolling five-year audience gate.
- Planning and manual logging require a matching current approved offer, resolved identity and permission for the chosen channel. The 28 Oct 2026 owner attestation is stored as general consent evidence for the historical snapshot; channel permission must be confirmed. Suppression overrides it.
- Shared pause: 15 full days after the latest logged promotional contact; next promotion on day 16. A single next-day greeting call can be logged for an offer with the WhatsApp → Day 1 call journey, on the day after the logged WhatsApp contact, with call permission. It resets the pause. The SMS → WhatsApp journey does not require a call.
- A planned task is not a send. CS can prepare an SMS draft, create a scoped expiring link after setup, and manually log contacts. An official provider connection is needed for scheduled live sends and automatic inbound WhatsApp responses.
- A coupon is single-use, expiry checked and can be tied to a store. A manually entered sale is marked Awaiting reconciliation. No ERP writeback or payment collection is performed.

## DX test deployment

1. Use DX's separate Linux test instance. Install the approved Docker/Compose setup. Put a reverse proxy with a valid HTTPS certificate in front of the application; forward the exact Host and use the corresponding HTTPS origin below. The app binds on loopback and the database port is not published. Limit the test application to approved staff through DX's access controls. If offer links need customer access later, expose only the required public link routes through a deliberate routing change.
2. Extract this archive. Copy `.env.example` to `.env`, set `DX_DB_PASSWORD` to a long random **hexadecimal** value, set `DX_ORIGIN` to the exact HTTPS origin without a trailing slash, and keep `.env` readable only by the deployment owner. Set `DX_WHATSAPP_NUMBER` only after confirming the official destination. Do not use ERP credentials here.
3. Create an `imports` directory on the server. Transfer the historical seed separately from the approved DX location, initially only into the restricted test environment if authorized. Make it readable by the container user (UID 10001) and restrict host access. The web app does not serve these files.
4. Run `docker compose up -d --build`. Check `docker compose ps` and the proxy HTTPS `/healthz` response. Create staff accounts with `docker compose exec crm python -m app.cli user YOUR_USERNAME admin`. Use `agent` for CS staff, `manager` for team leads and `viewer` for read-only access. There are no default accounts or passwords.
5. Load the seed using `docker compose exec crm python -m app.cli load-seed /imports/DX_CRM_Historical_Seed.jsonl.gz`. Repeating the same seed upserts the same source rows and does not duplicate customer histories. Retain a separate encrypted source copy and remove any unneeded staging copies after validation.
6. Check the date gate, oldest-first sort, cohort counts, source date range, and an internal contact from start to coupon/invoice. Populate real offer terms and catalogue links before approval. Keep outbound providers disconnected in test. Verify PostgreSQL and Docker on the DX instance before rollout; automated checks here use the SQLite path.

For a local developer test with SQLite, from the extracted directory install the requirements and use `DX_ALLOW_HTTP=1 DX_ORIGIN=http://127.0.0.1:8765 uvicorn app.main:app --host 127.0.0.1 --port 8765`. Create the admin with `python -m app.cli user YOUR_USERNAME admin` and load the seed using the same CLI. Do not expose the local HTTP mode to a network.

## Staff accounts and performance

DX IT creates one account per person. Use unique lowercase usernames. In the examples, replace the sample usernames with DX staff names:

```sh
docker compose exec crm python -m app.cli user first.last agent
docker compose exec crm python -m app.cli user cs.lead manager
docker compose exec crm python -m app.cli users
docker compose exec crm python -m app.cli disable first.last
docker compose exec crm python -m app.cli enable first.last
```

| Role | Access |
| --- | --- |
| CS agent | Review eligible profiles, work assigned tasks, record contacts and outcomes, and see personal performance. |
| CS manager | Agent capabilities plus assign and reassign tasks, plan batches, and view and export team performance. |
| Administrator | Manager capabilities plus manage cohort and campaign settings. Account provisioning is restricted to DX IT through the CLI. |
| Viewer | Read-only workspace access without staff performance reporting. |

The CLI prompts privately for a temporary password of at least 15 characters. Share it through DX’s approved channel and have the person change it in the application. Reset a password by running the user command for the same person with the intended role. Never reuse one person's username for another. A password change, account reset or disable revokes sessions. The authenticated account is recorded for contacts, task completion and sale entry. Performance reports show logged activity by Dhaka business date, with customer interest counts unique per agent; a logged invoice still needs ERP reconciliation.

If upgrading the earlier test build, back up and test a restore first. Start the updated image in DX's test environment so it can apply its staff schema changes; verify staff sign-in and existing tasks. Reassign old planned tasks whose owners were entered as free text. Historic task completions and sale entries without an account are not credited to staff automatically.

The TCL AC Stock Clearance and Mobile Exchange Program are installed as drafts. Their operational audiences must be validated and their commercial terms, current dates and HTTPS catalogue supplied before launch. The clearance draft requires actual SKU, price and stock availability by outlet. The exchange draft does not guarantee a discount or trade-in value.

## Import and ERP integration

The initial snapshot covers supplied retail data through 26 Oct 2026 and DXNE through 24 Oct 2026. It is not a live ERP feed. Customer IDs are retained from the existing cohort analysis. Future import matching uses a normalized Bangladesh mobile; conflicting names and unlinked returns are flagged. Customer changes and opt-outs are kept on reimport. Empty or non-positive DXNE prices are not inferred. Known historical coverage gaps remain.

To import a mapped CSV, use `docker compose exec crm python -m app.cli import-csv /imports/mapped-sales.csv`. Required header:

```
line_id,invoice,company,store,date,sku,category,model,quantity,paid_bdt,status,kind,original_line,phone,name
```

`line_id` must be a stable ERP key including its confirmed namespace (for example company and invoice plus line ID); `original_line` references the exact sale key. Dates are business dates `YYYY-MM-DD`. `paid_bdt` is the actual **line** amount, blank if unknown. Valid kinds: SALE, RETURN, VOID. Completed statuses: Y, N, Completed. Canonical categories include SMARTPHONE, TABLET, ECOSYSTEM, TV, EV, LAPTOP and SERVICE. Return quantities are signed or positive; the quantity is matched by absolute value. An unlinked return must still have a known customer. Use stable names for company/store until codes are mapped. Incoming CSVs must be adapted from vendor payloads, not raw Excel workbooks.

Do not overlap the new feed with the historical seed until Techno Bangla provides the stable ERP line keys and DX reconciles them against the historical invoice lines. The legacy seed uses source-row keys; blindly using different API keys for the same old transaction would duplicate history. Require new/updated records, returns, voids, pagination/cursors and reconciliation totals from the vendor. Keep a daily 08:00 ERP export as a fallback when available; an automatic email reader is not configured in this release.

## Messaging and conversion handover

- `Create SMS offer link` works after setting a valid HTTPS CRM origin and the official WhatsApp number. The public landing page exposes no customer identity or purchase detail. The WhatsApp text includes an opaque offer reference only. Link previews and automated scanners may count as opens; they are not delivered messages or actual conversations.
- For the manual pilot, CS can look up the offer reference and verify the sender before discussing their history. Send approved terms and the catalogue through DX's authorized channels. Never put customer names, phones or purchase history in the URL.
- To automate: DX needs SMS gateway documentation/test credentials, the Meta business number and an official inbound webhook, approved templates, and the checkout or coupon process. Implement idempotent delivery receipts, verified callback signatures, sender-to-reference matching, opt-out handling and a global pause before enabling real customer sends. Test exclusively on approved internal numbers first.
- For online buying, use an approved existing checkout URL in the offer terms; the app does not process a payment. For stores, enter the coupon and actual invoice in Coupons & sales and reconcile with the next ERP batch. Coupons do not themselves authorize a trade-in or change ERP prices.

## Backup and operations

DX IT owns uptime and updates. Automate daily PostgreSQL `pg_dump -Fc` backups to the restricted encrypted AWS S3 destination; retain 15 daily restore points and test restoration to a separate database. Use DX's own AWS identity and lifecycle policy. This is backup retention, not a limit on historical data in CRM. Configure the proxy to rate-limit sign-in, avoid logging offer-link tokens, and keep customer data and secrets out of logs. Review role assignments and retention before opening the live environment.


## Audit update — 2 December 2026

The shared interface now uses readable labels and 44px primary controls, responsive account actions, independent sidebar scrolling, compact-screen campaign cards and action-specific forms. The selected campaign is retained when opening its audience and selecting an offer in the customer panel. The queue endpoint accepts an optional offer ID and uses that offer's readiness when describing the next action. Incomplete approved offers are no longer displayed as ready. The promotion pause queries contact history separately from the display limit; a long note history cannot conceal a recent contact. A scheduled batch excludes buyers who will fall outside the five-year window by its due date.

The CEO sample remains frozen to 11 November 2026; its source coverage is older and its activity is illustrative. Layout and source checks do not establish a functioning live ERP or messaging integration. Review DX_Customer_360_Audit_2026-12-02.html for the prioritized rollout gaps. Rebuild the test server package before deploying; a hosted preview update does not update DX's server.


## Manual and spreadsheet imports — 2 December 2026

Use Data import for individual contact entry and CSV/XLSX uploads, with column mapping, validation preview, manager duplicate review, confirmed commits and staff-attributed history. Contact-only records are held outside outreach. Read IMPORT_GUIDE.md for the operating procedure, field definitions, limits, templates, permissions and upgrade checklist. ERP/API and automatic mailbox ingestion remain disconnected. Automated coverage is now 26 SQLite workflow tests; DX PostgreSQL/Docker verification remains required.
#   d x - c r m  
 