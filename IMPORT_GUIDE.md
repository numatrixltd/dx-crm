# DX Customer 360 — Data Import Guide

Release: 2 December 2026. ERP integration remains deferred.

## What is ready

The operational server build supports manual contact entry, CSV and Excel uploads, column mapping, row validation, manager duplicate review, explicit import confirmation and staff-attributed import history. Contact records and completed purchase lines can be loaded separately. Imported purchases recalculate customer profiles and cohorts.

The hosted CS preview is a browser-only demonstration. Use synthetic records there. It does not save contacts in DX’s shared database. The CEO review is read-only and retains its de-identified sample. The shared database workflow requires DX IT to install this updated package in the restricted DX test environment first. This release does not load the entire historical customer base and sends no messages.

## Add one contact

1. Sign in to the DX-hosted application with your individual staff account. Choose **Data import → Add contact**.
2. Enter the customer’s full name and Bangladesh mobile number. Add address, city/district, DOB and source when known. Do not guess gender or DOB.
3. Preserve documented permissions. If choosing Confirmed, record the actual consent reference and permitted channels; use the existing DX consent evidence where applicable. Unknown permission does not authorize contact. Existing opt-outs always remain in force.
4. Choose **Validate contact**. Inspect the preview and resolve any duplicate requiring manager review.
5. Tick the confirmation and choose **Import ready rows**. The import result and history show the staff account and counts.

A contact without a qualifying purchase is documented in the manager’s Contact register and stays outside the CS outreach queue.

## Upload a customer or purchase file

1. Download the contact or purchase template from Data import. Blank copies are also in this package’s templates folder.
2. Use **Contacts** for contact information or **Completed purchases** to link actual sales. Keep headers in the first row. Save as UTF-8 CSV or a values-only .xlsx workbook, with the intended worksheet as the first visible sheet. Each upload may contain up to 5,000 data rows, 80 columns and 4 MB of file bytes. Split larger extracts into separate files.
3. Choose **Upload CSV / Excel**, select the type and file, then read its columns. Check every mapping before validating. Different headers can be mapped manually.
4. Review Ready, Review, Invalid, Duplicate and Skipped rows. Download the validation report to correct excluded rows at source. No customer or sale is saved during preview.
5. A manager must resolve name conflicts sharing an existing phone. Link only after checking identity, or skip. For an exact-name duplicate, **Fill missing details only** can add blank address, DOB, city or gender; recorded values, name, consent and opt-out settings stay unchanged. If the phone is shared by different people, skip and escalate rather than merging them.
6. Confirm and import ready rows. Invalid and skipped rows are excluded. Open the batch in Import history for its receipt and row outcomes. Re-uploading the same mapped file or a previously imported sale-line ID will not add the sale twice. A changed line sharing an existing ID is rejected for controlled correction.

## Purchase fields

| Field | Requirement |
| --- | --- |
| name, phone | Required; mobile normalizes to +880 format. Keep phone cells as text. |
| line_id | Required, globally stable across businesses; use an original line ID or an agreed company + invoice + line sequence key. Never generate a new key when re-uploading. |
| invoice | Required original invoice number. One invoice can contain several lines. |
| company, store | Required business/SBU and shop/outlet identifiers. |
| date | Required actual purchase date, YYYY-MM-DD, on or before today in Dhaka. |
| sku, model, category | Required original SKU, model and mapped category. |
| quantity | Required positive quantity. |
| paid_bdt | Actual total paid for this line in BDT, not unit price. Leave unknown values blank; do not invent a price. |
| status | Y, N or Completed. N is a completed sale awaiting internal checking. Blank defaults to Completed. |

Categories: SMARTPHONE, TABLET, ECOSYSTEM, TV, AC, HOME_APPLIANCE, EV, LAPTOP, SERVICE. Dates such as DOB must be real dates in YYYY-MM-DD format; gender stays Unknown unless supplied. Permission values are Unknown, Confirmed or Opted out; channel values are SMS, WhatsApp, Call and Email, comma separated.

This web upload accepts completed sales only. Returns, cancellations and corrected sales require the existing controlled CLI/import procedure and reconciliation; do not enter them as a new completed sale or silently edit an existing line.

## Where the customer appears

The manager Contact register includes documented contacts regardless of purchase eligibility. The CS queue requires a retained purchase in the rolling five-year window and a first recorded purchase at least 15 days ago. Cohorts use actual retained purchases and prices; multiple cohorts may match one customer. The queue sorts by oldest most-recent purchase first. Permissions, identity review, active approved offers and the shared contact pause still control any subsequent outreach.

The 15-day age rule uses the first purchase recorded in CRM. Include historical purchases to establish the correct first-purchase date. Importing a new customer does not send SMS, WhatsApp or calls.

## DX IT installation and handover

1. Back up the existing database and test restoration to a separate test database before upgrading. Keep production credentials and source customer files outside the source archive.
2. Rebuild/install this package on DX’s separate restricted Linux test instance using the existing README and Docker configuration. The startup schema adds ingest_batches, ingest_rows, ingest_receipts and contact_details without replacing existing customer tables. The Python dependency openpyxl is included for XLSX uploads.
3. Set the reverse proxy’s JSON request-body limit to at least 6 MiB to accommodate a base64-encoded 4 MB upload. Keep HTTPS and staff access controls enabled. Do not log request bodies or customer data.
4. Verify PostgreSQL, existing staff sign-in, manager/agent separation, import staging, duplicate review, confirmation, cohort refresh and history on synthetic records before a controlled real-data pilot. Automated checks in this delivery use SQLite; DX server/PostgreSQL verification remains with IT.
5. Test one approved historical file, reconcile accepted/excluded rows and invoice totals against the source, then import the remaining approved files in batches. The daily owner can upload a file while ERP work remains deferred. No automatic mailbox or ERP ingestion is connected by this release.
6. Include staged files, import rows, contact details and receipts in the daily encrypted database backup to DX’s AWS S3 destination. Retain 15 daily restore points and assign a restoration owner. Set a documented retention policy for staged customer information; cancelled previews remain in import history and are not a data-erasure operation.

Agents may create imports and view their own histories. Managers/admins can review duplicates, view team history and access the full contact register. Viewers have no import permission. CEO review access is separate from operational staff accounts.

## Validation performed

26 automated workflow tests cover staff permissions, manual entry, CSV/XLSX mapping, invalid files, duplicate/name review, opt-out preservation, safe missing-detail updates, repeat-import prevention, changed-source checks, spreadsheet formula rejection and cohort/date gates. Browser checks exercised manual entry, actual CSV and XLSX file selection, preview, confirmation, history and manager missing-detail review using synthetic records. Live ERP, messaging delivery and DX server deployment remain outside this release.
