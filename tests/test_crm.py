import os,sqlite3,tempfile,unittest
from datetime import date,datetime
from pathlib import Path
from unittest.mock import patch

TMP=tempfile.TemporaryDirectory()
os.environ['DX_SQLITE_PATH']=str(Path(TMP.name)/'test.sqlite')
os.environ['DX_ALLOW_HTTP']='1'
os.environ['DX_ORIGIN']='https://crm.example.invalid'
os.environ['DX_WHATSAPP_NUMBER']='8801000000000'
os.environ.pop('DX_DATABASE_URL',None)
from fastapi.testclient import TestClient
from app import main
import app.db as db_module
from app.staff import set_enabled
from app.db import db,initialize,refresh_profiles,rebuild_cohort
from app.domain import ZONE,date_window
from app.importer import write_customers,write_sales,load_csv

ASOF=date(2026,11,10)
ORIGIN=os.environ['DX_ORIGIN']

class CRM(unittest.TestCase):
    def setUp(self):
        self.p1=patch.object(main,'today',return_value=ASOF);self.p1.start()
        self.p2=patch.object(main,'clock',return_value=datetime(2026,11,10,12,0,tzinfo=ZONE));self.p2.start()
        self.addCleanup(self.p1.stop);self.addCleanup(self.p2.stop)
        initialize()
        with db() as d:
            for tab in ['contact_details','ingest_rows','ingest_receipts','ingest_batches','offer_links','conversions','coupons','tasks','activity','memberships','sales','customers','sessions','staff_audit','users','imports']:
                d.q('DELETE FROM '+tab)
            d.q("UPDATE offers SET status='Draft',terms='',catalogue='',starts='',ends='',journey='SMS → WhatsApp'")
            rows=[('stale','2021-11-09'),('cutoff','2021-11-10'),('older','2023-03-18'),('edge','2026-10-26'),('young','2026-10-27'),('returned','2022-02-01')]
            write_customers(d,[(k,'+88017000000'+str(i).zfill(2),k,'','Unknown','Clear','','Confirmed','Synthetic') for i,(k,_) in enumerate(rows)])
            d.q("UPDATE customers SET channels='SMS,WhatsApp,Call'")
            write_sales(d,[(k,k,'INV-'+k,'DXTEL','Pilot',day,'SKU','SMARTPHONE','Synthetic phone',1,1500000,'Y','SALE','') for k,day in rows])
            write_sales(d,[('return1','returned','RET1','DXTEL','Pilot','2023-01-01','SKU','SMARTPHONE','Synthetic phone',-1,-1500000,'Y','RETURN','returned'),('repeat','older','INV-repeat','DXTEL','Pilot','2026-11-09','SKU','SMARTPHONE','Synthetic phone',1,1500000,'N','SALE','')])
            refresh_profiles(d,ASOF.isoformat())
            for co in d.rows('SELECT * FROM cohorts'):rebuild_cohort(d,co,ASOF.isoformat())
            d.q('INSERT INTO users(username,password_hash,role) VALUES (?,?,?)',('qa',main.phash('Synthetic-test-password'),'admin'))
            d.q('INSERT INTO users(username,password_hash,role) VALUES (?,?,?)',('viewer',main.phash('Synthetic-view-password'),'viewer'))
        self.c=TestClient(main.app,base_url=ORIGIN,headers={'Origin':ORIGIN});self.addCleanup(self.c.close)
        self.assertEqual(self.c.post('/api/login',json={'username':'qa','password':'Synthetic-test-password'}).status_code,200)
    def post(self,cid,action,**rest):return self.c.post('/api/customer/'+cid+'/action',json={'action':action,'offer_id':'O01',**rest})
    def approve(self,journey='SMS → WhatsApp',oid='O01'):
        with db() as d:d.q("UPDATE offers SET status='Approved',terms='Synthetic approved terms',catalogue='https://example.com/catalogue',starts='2026-01-01',ends='2026-12-31',journey=? WHERE id=?",(journey,oid))
    def test_audience_boundaries_sort_and_direct_access(self):
        q=self.c.get('/api/queue').json()
        self.assertEqual([x['id'] for x in q['items']],['cutoff','edge','older'])
        self.assertEqual(self.c.get('/api/queue',params={'q':'young'}).json()['total'],0)
        for k in ['young','stale','returned']:self.assertEqual(self.c.get('/api/customer/'+k).status_code,404)
        self.assertEqual(self.c.get('/api/overview').json()['metrics']['waiting'],1)
        self.assertEqual(date_window(date(2028,2,29))[0],'2023-02-28')
    def test_offer_and_permission_guards(self):
        self.assertEqual(self.post('older','record',channel='SMS',result='Sent').status_code,400)
        self.approve()
        self.assertEqual(self.post('older','record',channel='Email',result='Sent').status_code,400)
        self.assertEqual(self.post('older','record',channel='SMS',result='Sent').status_code,200)
        self.assertIn('Contact pause',self.post('older','record',channel='WhatsApp',result='Sent').json()['detail'])
        self.assertEqual(self.post('older','schedule',channel='SMS',due='2026-11-26').status_code,200)
    def test_one_day1_call_and_pause(self):
        self.approve('WhatsApp → Day 1 call')
        with db() as d:d.q('INSERT INTO activity VALUES (?,?,?,?,?,?,?,?,?,?)',('prior','older','O01','Promotion','WhatsApp','2026-11-09T12:00:00+06:00','2026-11-09','Sent','','qa'))
        self.assertEqual(self.post('older','day1',channel='Call',result='No answer').status_code,200)
        self.assertEqual(self.post('older','day1',channel='Call',result='Seen').status_code,400)
        self.assertEqual(self.c.get('/api/customer/older').json()['customer']['next_allowed'],'2026-11-26')
    def test_batch_oldest_first_and_prevents_duplicate_tasks(self):
        self.approve();body={'offer_id':'O01','channel':'SMS','due':'2026-11-10','limit':1}
        self.assertEqual(self.c.post('/api/plan-batch',json=body).json()['planned'],1)
        self.assertEqual(self.c.get('/api/activity').json()['tasks'][0]['customer_id'],'cutoff')
        self.assertEqual(self.c.post('/api/plan-batch',json=body).json()['planned'],1)
        self.assertEqual(self.c.post('/api/plan-batch',json=body).json()['planned'],0)
    def test_coupon_single_use_and_invoice_dedupe(self):
        self.approve();x=self.post('older','coupon',expires='2026-11-13',store='Pilot').json()
        base=dict(company='DXTEL',store='Pilot',invoice='CONV-1',amount='19999',code=x['code'])
        self.assertEqual(self.post('older','conversion',**{**base,'store':'Other'}).status_code,400)
        self.assertEqual(self.post('older','conversion',**base).status_code,200)
        self.assertEqual(self.post('older','conversion',**{**base,'invoice':'CONV-2'}).status_code,400)
        self.assertEqual(self.post('older','conversion',**{**base,'code':''}).status_code,400)
    def test_public_offer_link_never_exposes_identity_and_optout_revokes(self):
        self.approve();r=self.post('older','offerlink',channel='SMS');self.assertEqual(r.status_code,200)
        link=r.json()['link'];page=self.c.get(link);self.assertEqual(page.status_code,200)
        self.assertNotIn('older',page.text);self.assertNotIn('INV-',page.text)
        redir=self.c.get(link+'/chat',follow_redirects=False)
        self.assertEqual(redir.status_code,303);self.assertNotIn('older',redir.headers['location'])
        self.assertEqual(self.post('older','preferences',permission='Opted out',identity='Clear',channels=[],note='Test opt-out').status_code,200)
        self.assertEqual(self.c.get(link).status_code,404)
    def test_auth_and_role_boundaries(self):
        anon=TestClient(main.app,base_url=ORIGIN,headers={'Origin':ORIGIN})
        self.assertEqual(anon.get('/api/queue').status_code,401)
        self.assertEqual(anon.post('/api/login',json={'username':'viewer','password':'Synthetic-view-password'}).status_code,200)
        self.assertEqual(anon.post('/api/customer/older/action',json={'action':'note','note':'No'}).status_code,403)
        self.assertEqual(self.c.post('/api/customer/older/action',json={'action':'note','note':'No'},headers={'Origin':'https://wrong.example'}).status_code,403)
        anon.close()
    def staff_session(self,username,role):
        password='Synthetic-agent-password'
        with db() as d:d.q('INSERT INTO users(username,password_hash,role) VALUES (?,?,?)',(username,main.phash(password),role))
        c=TestClient(main.app,base_url=ORIGIN,headers={'Origin':ORIGIN});self.addCleanup(c.close)
        self.assertEqual(c.post('/api/login',json={'username':username,'password':password}).status_code,200)
        return c
    def test_manager_assigns_and_performance_uses_session_actor(self):
        self.approve()
        manager=self.staff_session('manager','manager')
        a=self.staff_session('agent.one','operator')
        b=self.staff_session('agent.two','operator')
        self.assertEqual(manager.post('/api/plan-batch',json={'offer_id':'O01','channel':'SMS','due':'2026-11-10','limit':1,'owner':'agent.one'}).json()['planned'],1)
        t=manager.get('/api/activity').json()['tasks'][0]
        self.assertEqual(t['created_by'],'manager')
        self.assertEqual(len(a.get('/api/activity').json()['tasks']),1)
        self.assertEqual(b.get('/api/activity').json()['tasks'],[])
        url='/api/task/'+t['id']+'/assign'
        self.assertEqual(b.post(url,json={'owner':'agent.two'}).status_code,403)
        record={'action':'record','offer_id':'O01','channel':'SMS','result':'Interested','actor':'agent.one'}
        action='/api/customer/cutoff/action'
        self.assertEqual(b.post(action,json=record).status_code,403)
        self.assertEqual(manager.post(url,json={'owner':'agent.two'}).status_code,200)
        self.assertEqual(b.post(action,json=record).status_code,200)
        self.assertEqual(b.post(action,json={'action':'conversion','offer_id':'O01','invoice':'QA-1','company':'DXTEL','store':'Pilot','amount':'9999','logged_by':'agent.one'}).status_code,200)
        rep=manager.get('/api/performance').json()
        by={r['username']:r for r in rep['rows']}
        self.assertEqual([by['agent.two'][k] for k in ('contacts','interested','tasks_completed','conversions','value')],[1,1,1,1,999900])
        self.assertEqual(by['agent.one']['contacts'],0)
        self.assertEqual([r['username'] for r in a.get('/api/performance').json()['rows']],['agent.one'])
        self.assertTrue(all(r['actor']=='agent.one' for r in a.get('/api/performance').json()['work']))
        self.assertEqual(rep['totals']['contacts'],1)
    def test_disabled_account_and_password_change_revoke_sessions(self):
        a=self.staff_session('agent.one','operator')
        pw='Synthetic-updated-password'
        self.assertEqual(a.post('/api/password',json={'current':'incorrect','new':pw}).status_code,403)
        self.assertEqual(a.post('/api/password',json={'current':'Synthetic-agent-password','new':pw}).status_code,200)
        self.assertEqual(a.get('/api/performance').status_code,401)
        self.assertEqual(a.post('/api/login',json={'username':'agent.one','password':'Synthetic-agent-password'}).status_code,401)
        self.assertEqual(a.post('/api/login',json={'username':'agent.one','password':pw}).status_code,200)
        with db() as d:self.assertTrue(set_enabled(d,'agent.one',False))
        self.assertEqual(a.get('/api/queue').status_code,401)
        self.assertEqual(a.post('/api/login',json={'username':'agent.one','password':pw}).status_code,401)
    def test_v1_staff_migration_preserves_accounts_and_sessions(self):
        with tempfile.TemporaryDirectory() as folder:
            target=str(Path(folder)/'v1.sqlite')
            with sqlite3.connect(target) as sql:
                sql.executescript("""
                    CREATE TABLE users (username TEXT PRIMARY KEY,password_hash TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('admin','operator','viewer')));
                    CREATE TABLE sessions (digest TEXT PRIMARY KEY,username TEXT NOT NULL REFERENCES users(username),expiry BIGINT NOT NULL);
                    INSERT INTO users VALUES ('legacy','example','operator');
                    INSERT INTO sessions VALUES ('token','legacy',123);
                """)
            with patch.object(db_module,'SQLITE_PATH',target):
                initialize();initialize()
                with db() as d:
                    self.assertEqual(d.one("SELECT * FROM users WHERE username='legacy'")['enabled'],1)
                    self.assertEqual(d.scalar("SELECT username FROM sessions WHERE digest='token'"),'legacy')
                    self.assertEqual(d.rows('PRAGMA foreign_key_check'),[])
                    d.q("INSERT INTO users(username,password_hash,role) VALUES ('newmgr','example','manager')")
    def test_campaign_focus_keeps_selected_offer_and_respects_readiness(self):
        self.approve()
        with db() as d:
            d.q("INSERT INTO offers(id,cohort_id,name,status) VALUES ('QA-ALT','R01','Alternate campaign','Draft')")
            d.q("INSERT INTO offers(id,cohort_id,name,status,starts,ends) VALUES ('QA-MISSING','R01','Missing catalogue','Approved','2026-01-01','2026-12-31')")
        focused=self.c.get('/api/queue',params={'offer':'QA-ALT'}).json()
        self.assertEqual(focused['total'],2)
        self.assertTrue(all(x['recommendation']=='Alternate campaign' and x['stage']=='Offer pending' for x in focused['items']))
        self.assertEqual(self.c.get('/api/queue',params={'offer':'not-a-campaign'}).json()['total'],0)
        with db() as d:d.q("UPDATE offers SET status='Draft' WHERE id='O01'")
        r=self.c.get('/api/queue',params={'offer':'QA-MISSING'}).json()
        self.assertTrue(all(x['stage']=='Offer pending' for x in r['items']))
    def test_pause_survives_more_than_display_limit_of_notes(self):
        self.approve()
        self.assertEqual(self.post('older','record',channel='SMS',result='Sent').status_code,200)
        with db() as d:
            for i in range(305):
                d.q('INSERT INTO activity VALUES (?,?,?,?,?,?,?,?,?,?)',('note'+str(i),'older',None,'Note','','2026-11-10T13:00:00+06:00','2026-11-10','Saved','Synthetic note','qa'))
        self.assertEqual(self.post('older','record',channel='SMS',result='Sent').status_code,400)
    def test_future_batch_excludes_customer_outside_window_on_due_date(self):
        self.approve()
        r=self.c.post('/api/plan-batch',json={'offer_id':'O01','channel':'SMS','due':'2026-11-11','limit':20})
        self.assertEqual(r.status_code,200)
        ids=[x['customer_id'] for x in self.c.get('/api/activity').json()['tasks']]
        self.assertNotIn('cutoff',ids)
        self.assertEqual(set(ids),{'older'})
    def test_reimport_and_linked_void_remove_candidate(self):
        f=Path(TMP.name)/'mapped.csv'
        f.write_text('line_id,invoice,company,store,date,sku,category,model,quantity,paid_bdt,status,kind,original_line,phone,name\nVOID-OLD,VOID-1,DXTEL,Pilot,2026-11-01,SKU,SMARTPHONE,Synthetic phone,-1,15000,Y,VOID,cutoff,,\n',encoding='utf-8')
        self.assertEqual(load_csv(f)['lines'],1)
        self.assertEqual(load_csv(f)['lines'],1)
        self.assertEqual(self.c.get('/api/customer/cutoff').status_code,404)
        with db() as d:self.assertEqual(d.scalar("SELECT COUNT(*) FROM sales WHERE id='VOID-OLD'"),1)

if __name__=='__main__':unittest.main()
