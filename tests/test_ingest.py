import base64,csv,io,unittest
import test_crm
from app.db import db

class Imports(unittest.TestCase):
    setUp=test_crm.CRM.setUp
    staff_session=test_crm.CRM.staff_session
    def upload(self,rows,kind='contacts',filename='contacts.csv'):
        text=io.StringIO();w=csv.DictWriter(text,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        return {'kind':kind,'filename':filename,'content':base64.b64encode(text.getvalue().encode()).decode()}
    def stage(self,b,c=None):
        r=(c or self.c).post('/api/ingest/preview',json=b)
        self.assertEqual(r.status_code,200,r.text);return r.json()
    def apply(self,bid,c=None):return (c or self.c).post('/api/ingest/'+bid+'/commit',json={'confirm':True})
    def contact(self,**extra):return {'name':'Synthetic Contact','phone':'01711111222',**extra}
    def purchase(self,**extra):return self.contact(line_id='UP-DXTEL-100:1',invoice='UP-100',company='DXTEL',store='Pilot',date='2022-04-15',sku='TEST-SKU',category='SMARTPHONE',model='Synthetic phone',quantity='1',paid_bdt='15000',status='N',**extra)
    def test_manual_contact_staged_then_saved_without_purchase_eligibility(self):
        b={'kind':'contacts','manual':self.contact(address='Synthetic street',location='Dhaka',dob='1990-05-20',permission='Confirmed',channels='SMS,WhatsApp',evidence='DX existing consent record TEST')}
        preview=self.stage(b);bid=preview['batch']['id']
        self.assertEqual(preview['counts'],{'Ready':1})
        with db() as d:self.assertEqual(d.scalar("SELECT COUNT(*) FROM customers WHERE phone='+8801711111222'"),0)
        r=self.apply(bid);self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()['new_contacts'],1)
        registry=self.c.get('/api/contacts',params={'q':'Synthetic Contact'}).json()['items']
        self.assertEqual(registry[0]['dob'],'1990-05-20')
        self.assertEqual(registry[0]['address'],'Synthetic street')
        self.assertEqual(registry[0]['audience'],'No qualifying purchase')
        self.assertEqual(self.c.get('/api/queue',params={'q':'Synthetic Contact'}).json()['total'],0)
        self.assertEqual(self.c.get('/api/customer/'+registry[0]['id']).status_code,404)
        self.assertEqual(self.apply(bid).json(),r.json())
    def test_valid_purchase_enters_cohort_but_today_purchase_waits(self):
        p=self.purchase();b=self.stage(self.upload([p],kind='purchases'));self.assertEqual(self.apply(b['batch']['id']).status_code,200)
        rows=self.c.get('/api/queue',params={'q':'Synthetic Contact'}).json()['items']
        self.assertEqual(len(rows),1);self.assertIn('R01',rows[0]['cohort_ids'])
        p.update(name='Recent Synthetic',phone='01711111333',line_id='UP-DXTEL-101:1',invoice='UP-101',date='2026-11-10')
        b=self.stage(self.upload([p],kind='purchases'));self.assertEqual(self.apply(b['batch']['id']).status_code,200)
        self.assertEqual(self.c.get('/api/queue',params={'q':'Recent Synthetic'}).json()['total'],0)
    def test_duplicate_file_and_line_cannot_double_import(self):
        payload=self.upload([self.purchase()],kind='purchases')
        b=self.stage(payload);self.assertEqual(self.apply(b['batch']['id']).json()['purchase_lines'],1)
        b2=self.stage({**payload,'filename':'renamed.csv'})
        self.assertEqual(b2['counts'],{'Duplicate':1})
        r=self.apply(b2['batch']['id']);self.assertTrue(r.json()['already_imported'])
        with db() as d:self.assertEqual(d.scalar("SELECT COUNT(*) FROM sales WHERE id='UP-DXTEL-100:1'"),1)
    def test_duplicate_review_preserves_optout_and_requires_manager(self):
        with db() as d:d.q("UPDATE customers SET permission='Opted out',channels='' WHERE id='older'")
        agent=self.staff_session('import.agent','operator')
        body=self.purchase();body.update(name='Different recorded name',phone='01700000002',permission='Confirmed',channels='SMS',evidence='Different source evidence')
        b=self.stage(self.upload([body],kind='purchases'),agent);bid=b['batch']['id']
        self.assertEqual(b['counts'],{'Review':1});self.assertEqual(self.apply(bid,agent).status_code,409)
        url='/api/ingest/'+bid+'/review';decision={'row_no':2,'decision':'link','reason':'Internal synthetic identity check'}
        self.assertEqual(agent.post(url,json=decision).status_code,403)
        self.assertEqual(self.c.post(url,json=decision).status_code,200)
        self.assertEqual(self.apply(bid).status_code,200)
        with db() as d:
            customer=d.one("SELECT * FROM customers WHERE id='older'")
            self.assertEqual(customer['name'],'older');self.assertEqual(customer['permission'],'Opted out');self.assertEqual(customer['channels'],'')
            self.assertEqual(d.scalar("SELECT customer_id FROM sales WHERE id='UP-DXTEL-100:1'"),'older')
    def test_invalid_rows_are_reported_and_not_imported(self):
        rows=[self.contact(),self.contact(name='Invalid phone',phone='123'),self.contact(name='Future birthday',phone='01711111444',dob='2099-01-01')]
        # Uniform CSV columns are intentional; failed rows remain inspectable in the batch.
        rows=[{**r,'dob':r.get('dob','')} for r in rows]
        b=self.stage(self.upload(rows));self.assertEqual(b['counts'],{'Invalid':2,'Ready':1})
        result=self.apply(b['batch']['id']);self.assertEqual(result.json()['invalid'],2);self.assertEqual(result.json()['new_contacts'],1)
    def test_inspect_excel_mapping_and_reject_formulas(self):
        import openpyxl
        book=openpyxl.Workbook();sheet=book.active;sheet.append(['Full Name','Mobile Number','Date of Birth']);sheet.append(['Excel Synthetic','01711111555','1992-01-20'])
        f=io.BytesIO();book.save(f)
        body={'kind':'contacts','filename':'contacts.xlsx','content':base64.b64encode(f.getvalue()).decode()}
        i=self.c.post('/api/ingest/inspect',json=body);self.assertEqual(i.status_code,200,i.text);self.assertEqual(i.json()['mapping']['phone'],'Mobile Number')
        b=self.stage({**body,'mapping':i.json()['mapping']});self.assertEqual(self.apply(b['batch']['id']).json()['new_contacts'],1)
        sheet.cell(2,1,'=1+1');f=io.BytesIO();book.save(f);body['content']=base64.b64encode(f.getvalue()).decode()
        self.assertEqual(self.c.post('/api/ingest/inspect',json=body).status_code,400)
    def test_agent_cannot_read_other_imports_or_full_contact_register(self):
        a=self.staff_session('import.one','operator');b=self.staff_session('import.two','operator')
        x=self.stage({'kind':'contacts','manual':self.contact()},a);bid=x['batch']['id']
        self.assertEqual(b.get('/api/ingest/'+bid).status_code,404)
        self.assertEqual(b.post('/api/ingest/'+bid+'/commit',json={'confirm':True}).status_code,404)
        self.assertEqual(a.get('/api/contacts').status_code,403)
        self.assertEqual(b.get('/api/ingest').json()['items'],[])
        self.assertEqual(a.post('/api/ingest/'+bid+'/cancel',json={}).status_code,200)
        self.assertEqual(self.apply(bid,a).status_code,409)
    def test_source_change_after_preview_rolls_back_entire_commit(self):
        p=self.purchase();x=self.stage(self.upload([p],kind='purchases'));bid=x['batch']['id']
        with db() as d:
            from app.importer import write_sales
            write_sales(d,[('UP-DXTEL-100:1','older','OTHER','DXTEL','Pilot','2022-01-01','OTHER','SMARTPHONE','Other synthetic',1,10000,'Y','SALE','')])
        self.assertEqual(self.apply(bid).status_code,409)
        with db() as d:
            self.assertEqual(d.scalar("SELECT COUNT(*) FROM customers WHERE phone='+8801711111222'"),0)
            self.assertEqual(d.scalar('SELECT COUNT(*) FROM ingest_receipts WHERE batch_id=?',(bid,)),0)
    def test_manager_can_fill_only_missing_details_without_overwriting_preferences(self):
        with db() as d:d.q("UPDATE customers SET location='Recorded city',permission='Opted out',channels='' WHERE id='older'")
        body=self.contact(name='older',phone='01700000002',address='New synthetic address',dob='1990-01-01',location='Incoming city',permission='Confirmed',channels='SMS',evidence='Source evidence')
        x=self.stage(self.upload([body]));bid=x['batch']['id']
        self.assertEqual(x['counts'],{'Duplicate':1})
        reviewed=self.c.post('/api/ingest/'+bid+'/review',json={'row_no':2,'decision':'fill_missing','reason':'Verified missing details only'})
        self.assertEqual(reviewed.status_code,200,reviewed.text)
        result=self.apply(bid);self.assertEqual(result.status_code,200,result.text);self.assertEqual(result.json()['updated_contacts'],1)
        with db() as d:
            c=d.one("SELECT * FROM customers WHERE id='older'");detail=d.one("SELECT * FROM contact_details WHERE customer_id='older'")
            self.assertEqual(c['location'],'Recorded city');self.assertEqual(c['permission'],'Opted out');self.assertEqual(c['channels'],'')
            self.assertEqual(detail['address'],'New synthetic address');self.assertEqual(detail['dob'],'1990-01-01')
    def test_validation_report_quotes_spreadsheet_formula_cells(self):
        x=self.stage(self.upload([self.contact(name='=1+1')]))
        r=self.c.get('/api/ingest/'+x['batch']['id']+'/report');self.assertEqual(r.status_code,200)
        rows=list(csv.reader(io.StringIO(r.json()['csv'])))
        self.assertEqual(rows[1][1],"'=1+1");self.assertTrue(rows[1][2].startswith("'+880"))
    def test_workbook_entity_declarations_are_rejected_before_parsing(self):
        import openpyxl,zipfile
        b=openpyxl.Workbook();b.active.append(['name','phone']);b.active.append(['Synthetic','01711111555']);buf=io.BytesIO();b.save(buf)
        out=io.BytesIO()
        with zipfile.ZipFile(buf) as src,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as dst:
            for info in src.infolist():
                data=src.read(info.filename)
                if info.filename=='xl/workbook.xml':data=b'<!DOCTYPE x [<!ENTITY q "text">]>'+data
                dst.writestr(info.filename,data)
        payload={'kind':'contacts','filename':'test.xlsx','content':base64.b64encode(out.getvalue()).decode()}
        response=self.c.post('/api/ingest/inspect',json=payload)
        self.assertEqual(response.status_code,400)
    def test_repeated_line_and_changed_existing_line_are_rejected(self):
        p=self.purchase();x=self.stage(self.upload([p,p],kind='purchases'))
        self.assertEqual(x['counts'],{'Ready':1,'Invalid':1});self.assertEqual(self.apply(x['batch']['id']).json()['purchase_lines'],1)
        p['paid_bdt']='19000';x=self.stage(self.upload([p],kind='purchases'))
        self.assertEqual(x['counts'],{'Invalid':1})

if __name__=='__main__':unittest.main()
