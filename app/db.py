import os,sqlite3
from pathlib import Path
from contextlib import contextmanager
from .domain import BASE_COHORTS, BASE_OFFERS, REVIEW_COHORTS, REVIEW_OFFERS, date_window
from datetime import date

DB_URL=os.getenv('DX_DATABASE_URL','')
SQLITE_PATH=os.getenv('DX_SQLITE_PATH','./dxcrm.sqlite')

class DB:
    def __init__(self):
        if DB_URL:
            import psycopg
            from psycopg.rows import dict_row
            self.c=psycopg.connect(DB_URL,row_factory=dict_row)
        else:
            self.c=sqlite3.connect(SQLITE_PATH,timeout=30)
            self.c.row_factory=sqlite3.Row
            self.c.execute('PRAGMA foreign_keys=ON')
            self.c.execute('PRAGMA journal_mode=WAL')
    def q(self,sql,values=()):
        return self.c.execute(sql.replace('?','%s') if DB_URL else sql,values)
    def many(self,sql,values):
        cur=self.c.cursor();cur.executemany(sql.replace('?','%s') if DB_URL else sql,values);return cur
    def rows(self,sql,values=()):return [dict(x) for x in self.q(sql,values).fetchall()]
    def one(self,sql,values=()):
        r=self.q(sql,values).fetchone();return dict(r) if r is not None else None
    def scalar(self,sql,values=()):
        r=self.one(sql,values);return next(iter(r.values())) if r else None

@contextmanager
def db():
    d=DB()
    try:
        yield d;d.c.commit()
    except BaseException:
        d.c.rollback();raise
    finally:d.c.close()

def migrate_staff(d):
    # v1 databases keep all existing users and session relationships.
    if DB_URL:
        d.q("SELECT pg_advisory_xact_lock(3650360)")
        r=d.one("SELECT pg_get_constraintdef(oid) AS definition FROM pg_constraint WHERE conrelid='users'::regclass AND conname='users_role_check'")
        if not r or 'manager' not in r['definition']:
            d.q('ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check')
            d.q("ALTER TABLE users ADD CONSTRAINT users_role_check CHECK(role IN ('admin','manager','operator','viewer'))")
    else:
        definition=d.scalar("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'")
        if "'manager'" not in definition:
            d.c.commit()
            d.q('PRAGMA foreign_keys=OFF')
            try:
                d.q('BEGIN IMMEDIATE')
                d.q("CREATE TABLE users_v2 (username TEXT PRIMARY KEY,password_hash TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('admin','manager','operator','viewer')),enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)))")
                enabled='enabled' if any(x['name']=='enabled' for x in d.rows('PRAGMA table_info(users)')) else '1'
                d.q('INSERT INTO users_v2 SELECT username,password_hash,role,'+enabled+' FROM users')
                d.q('DROP TABLE users')
                d.q('ALTER TABLE users_v2 RENAME TO users')
                if d.rows('PRAGMA foreign_key_check'):raise RuntimeError('Staff migration failed its reference check.')
                d.c.commit()
            except BaseException:
                d.c.rollback();raise
            finally:d.q('PRAGMA foreign_keys=ON')
    for table,columns in {'users':{'enabled':'INTEGER NOT NULL DEFAULT 1'},'tasks':{'created_by':"TEXT NOT NULL DEFAULT ''",'completed_by':"TEXT NOT NULL DEFAULT ''",'completed_date':"TEXT NOT NULL DEFAULT ''"},'conversions':{'logged_by':"TEXT NOT NULL DEFAULT ''"}}.items():
        existing=({r['column_name'] for r in d.rows("SELECT column_name FROM information_schema.columns WHERE table_schema=current_schema() AND table_name=?",(table,))}
                  if DB_URL else {r['name'] for r in d.rows('PRAGMA table_info('+table+')')})
        for col,kind in columns.items():
            if col not in existing:d.q('ALTER TABLE '+table+' ADD COLUMN '+col+' '+kind)
    d.q('CREATE INDEX IF NOT EXISTS task_completion_date ON tasks(completed_by,completed_date)')
    d.q('CREATE INDEX IF NOT EXISTS conversions_actor_date ON conversions(logged_by,date)')

def initialize():
    with db() as d:
        for s in Path(__file__).with_name('schema.sql').read_text().split(';'):
            if s.strip():d.q(s)
        migrate_staff(d)
        d.many('INSERT INTO cohorts VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING',BASE_COHORTS+REVIEW_COHORTS)
        d.many('INSERT INTO offers(id,cohort_id,name) VALUES (?,?,?) ON CONFLICT(id) DO NOTHING',BASE_OFFERS)
        d.many("INSERT INTO offers(id,cohort_id,name,terms,status) VALUES (?,?,?,?,'Draft') ON CONFLICT(id) DO NOTHING",REVIEW_OFFERS)

# Completed, retained lines. Linked returns use positive or negative quantities safely.
RETAINED="""p.kind='SALE' AND p.status IN ('Y','N','Completed') AND p.quantity>0
AND p.quantity>COALESCE((SELECT SUM(ABS(r.quantity)) FROM sales r WHERE r.original_line=p.id AND r.kind IN ('RETURN','VOID') AND r.status IN ('Y','N','Completed')),0)"""

def refresh_profiles(d, asof):
    d.q('DROP TABLE IF EXISTS tmp_dx_profiles')
    d.q(f'''CREATE TEMP TABLE tmp_dx_profiles AS
      SELECT p.customer_id, MIN(p.date) AS first_date, MAX(p.date) AS last_date,
       COUNT(DISTINCT (p.company || ':' || p.invoice)) AS purchases, COALESCE(SUM(p.amount),0) AS spend
      FROM sales p WHERE {RETAINED} AND p.date<=? GROUP BY p.customer_id''',(asof,))
    d.q('CREATE UNIQUE INDEX tmp_dx_profile_key ON tmp_dx_profiles(customer_id)')
    # Age starts at the first recorded completed purchase, even if it was later returned.
    d.q("""UPDATE customers SET first_date=(SELECT MIN(p.date) FROM sales p WHERE p.customer_id=customers.id AND p.kind='SALE' AND p.quantity>0 AND p.status IN ('Y','N','Completed') AND p.date<=?),
      last_date=(SELECT a.last_date FROM tmp_dx_profiles a WHERE a.customer_id=customers.id),
      purchases=COALESCE((SELECT a.purchases FROM tmp_dx_profiles a WHERE a.customer_id=customers.id),0),
      spend=COALESCE((SELECT a.spend FROM tmp_dx_profiles a WHERE a.customer_id=customers.id),0)""",(asof,))
    d.q('DROP TABLE tmp_dx_profiles')
    d.q('DROP TABLE IF EXISTS tmp_dx_latest')
    d.q(f'''CREATE TEMP TABLE tmp_dx_latest AS SELECT customer_id,model,category,company,store FROM
        (SELECT p.*,ROW_NUMBER() OVER(PARTITION BY customer_id ORDER BY date DESC,id DESC) AS rn FROM sales p WHERE {RETAINED} AND date<=?) q WHERE rn=1''',(asof,))
    d.q('CREATE UNIQUE INDEX tmp_dx_latest_key ON tmp_dx_latest(customer_id)')
    for field in ('model','category','company','store'):
        d.q(f"UPDATE customers SET latest_{field}=COALESCE((SELECT a.{field} FROM tmp_dx_latest a WHERE a.customer_id=customers.id),'')")
    d.q('DROP TABLE tmp_dx_latest')

def rebuild_cohort(d,co,asof):
    d.q('DELETE FROM memberships WHERE cohort_id=?',(co['id'],))
    cond=[RETAINED,'p.date>=?','p.date<=?','p.date<=?']
    vals=[co['start_date'],co['end_date'],asof]
    if co['id'] in ('R09','R10'):
        vals[0]=max(vals[0],date_window(date.fromisoformat(asof))[0])
    if co['category']!='ANY':cond.append('p.category=?');vals.append(co['category'])
    for field,operator in (('min_paid','>='),('max_paid','<=')):
        if co[field] is not None:
            cond.append(f'p.amount {operator} p.quantity * ?');vals.append(co[field])
    d.q('''INSERT INTO memberships(cohort_id,customer_id,sale_id)
      SELECT ?,customer_id,id FROM (SELECT p.customer_id,p.id,ROW_NUMBER() OVER(PARTITION BY p.customer_id ORDER BY p.date DESC,p.id DESC) rn
      FROM sales p WHERE '''+' AND '.join(cond)+') q WHERE rn=1',[co['id']]+vals)
