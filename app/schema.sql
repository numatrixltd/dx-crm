CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, role TEXT NOT NULL CONSTRAINT users_role_check CHECK(role IN ('admin','manager','operator','viewer')), enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)));
CREATE TABLE IF NOT EXISTS sessions (digest TEXT PRIMARY KEY, username TEXT NOT NULL REFERENCES users(username), expiry BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS staff_audit (id TEXT PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL, subject TEXT NOT NULL, at TEXT NOT NULL, date TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS staff_audit_date ON staff_audit(date,actor);
CREATE TABLE IF NOT EXISTS customers (
 id TEXT PRIMARY KEY, phone TEXT NOT NULL UNIQUE, name TEXT NOT NULL, location TEXT NOT NULL DEFAULT '', gender TEXT NOT NULL DEFAULT 'Unknown',
 first_date TEXT, last_date TEXT, latest_model TEXT NOT NULL DEFAULT '', latest_category TEXT NOT NULL DEFAULT '', latest_company TEXT NOT NULL DEFAULT '', latest_store TEXT NOT NULL DEFAULT '',
 spend BIGINT NOT NULL DEFAULT 0, purchases INTEGER NOT NULL DEFAULT 0, identity TEXT NOT NULL DEFAULT 'Clear', review_note TEXT NOT NULL DEFAULT '',
 permission TEXT NOT NULL DEFAULT 'Unknown', channels TEXT NOT NULL DEFAULT '', evidence TEXT NOT NULL DEFAULT '', owner TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS queue_dates ON customers(last_date,first_date,id);
CREATE TABLE IF NOT EXISTS sales (
 id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id), invoice TEXT NOT NULL, company TEXT NOT NULL, store TEXT NOT NULL, date TEXT NOT NULL,
 sku TEXT NOT NULL, category TEXT NOT NULL, model TEXT NOT NULL, quantity NUMERIC NOT NULL, amount BIGINT, status TEXT NOT NULL,
 kind TEXT NOT NULL CHECK(kind IN ('SALE','RETURN','VOID')), original_line TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS sales_customer ON sales(customer_id,date);
CREATE INDEX IF NOT EXISTS sales_cohort ON sales(category,date,customer_id);
CREATE INDEX IF NOT EXISTS sales_reference ON sales(original_line);
CREATE TABLE IF NOT EXISTS cohorts (id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, start_date TEXT NOT NULL, end_date TEXT NOT NULL, min_paid BIGINT, max_paid BIGINT, description TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS memberships (cohort_id TEXT NOT NULL REFERENCES cohorts(id) ON DELETE CASCADE, customer_id TEXT NOT NULL REFERENCES customers(id), sale_id TEXT NOT NULL REFERENCES sales(id), PRIMARY KEY(cohort_id,customer_id));
CREATE INDEX IF NOT EXISTS membership_customer ON memberships(customer_id);
CREATE TABLE IF NOT EXISTS offers (
 id TEXT PRIMARY KEY, cohort_id TEXT NOT NULL REFERENCES cohorts(id), name TEXT NOT NULL, terms TEXT NOT NULL DEFAULT '', catalogue TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'Draft', starts TEXT NOT NULL DEFAULT '', ends TEXT NOT NULL DEFAULT '', journey TEXT NOT NULL DEFAULT 'SMS → WhatsApp', priority INTEGER NOT NULL DEFAULT 100
);
CREATE TABLE IF NOT EXISTS activity (
 id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id), offer_id TEXT REFERENCES offers(id), action TEXT NOT NULL, channel TEXT NOT NULL,
 at TEXT NOT NULL, date TEXT NOT NULL, result TEXT NOT NULL, note TEXT NOT NULL, actor TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS activity_customer ON activity(customer_id,date);
CREATE INDEX IF NOT EXISTS activity_actor_date ON activity(actor,date);
CREATE TABLE IF NOT EXISTS tasks (
 id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id), offer_id TEXT NOT NULL REFERENCES offers(id), channel TEXT NOT NULL,
 due TEXT NOT NULL, owner TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'Planned', created_by TEXT NOT NULL DEFAULT '',
 completed_by TEXT NOT NULL DEFAULT '', completed_date TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS tasks_due ON tasks(state,due);
CREATE UNIQUE INDEX IF NOT EXISTS one_open_task_per_customer ON tasks(customer_id) WHERE state='Planned';
CREATE TABLE IF NOT EXISTS coupons (code TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id), offer_id TEXT NOT NULL REFERENCES offers(id), expires TEXT NOT NULL, state TEXT NOT NULL, store TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS conversions (
 id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id), offer_id TEXT NOT NULL REFERENCES offers(id), company TEXT NOT NULL, store TEXT NOT NULL,
 invoice TEXT NOT NULL, amount BIGINT NOT NULL, date TEXT NOT NULL, coupon TEXT, state TEXT NOT NULL, logged_by TEXT NOT NULL DEFAULT '', UNIQUE(company,invoice)
);
CREATE TABLE IF NOT EXISTS imports (id TEXT PRIMARY KEY, at TEXT NOT NULL, source TEXT NOT NULL, rows INTEGER NOT NULL, customers INTEGER NOT NULL, exceptions INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS offer_links (
 digest TEXT PRIMARY KEY, reference TEXT NOT NULL UNIQUE, customer_id TEXT NOT NULL REFERENCES customers(id), offer_id TEXT NOT NULL REFERENCES offers(id),
 expires TEXT NOT NULL, created TEXT NOT NULL, state TEXT NOT NULL, opens INTEGER NOT NULL DEFAULT 0, chat_clicks INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ingest_batches (id TEXT PRIMARY KEY,filename TEXT NOT NULL,kind TEXT NOT NULL,state TEXT NOT NULL,created_by TEXT NOT NULL,created_at TEXT NOT NULL,completed_at TEXT NOT NULL DEFAULT '',payload_hash TEXT NOT NULL,summary TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS ingest_rows (batch_id TEXT NOT NULL REFERENCES ingest_batches(id),row_no INTEGER NOT NULL,data TEXT NOT NULL,state TEXT NOT NULL,reason TEXT NOT NULL,resolution TEXT NOT NULL DEFAULT '',customer_id TEXT NOT NULL DEFAULT '',PRIMARY KEY(batch_id,row_no));
CREATE INDEX IF NOT EXISTS ingest_actor_date ON ingest_batches(created_by,created_at);
CREATE TABLE IF NOT EXISTS ingest_receipts (payload_hash TEXT PRIMARY KEY,batch_id TEXT NOT NULL REFERENCES ingest_batches(id));
CREATE TABLE IF NOT EXISTS contact_details (customer_id TEXT PRIMARY KEY REFERENCES customers(id),address TEXT NOT NULL DEFAULT '',dob TEXT NOT NULL DEFAULT '',source TEXT NOT NULL DEFAULT '',created_by TEXT NOT NULL,created_at TEXT NOT NULL,batch_id TEXT NOT NULL REFERENCES ingest_batches(id));
