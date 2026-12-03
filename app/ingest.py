"""Validated, staged staff imports. ERP transport is deliberately out of scope."""
import base64,csv,hashlib,io,json,re,zipfile
from datetime import date,datetime
from decimal import Decimal,InvalidOperation
from pathlib import PurePath
from fastapi import HTTPException,Request
from .db import db,DB_URL,refresh_profiles,rebuild_cohort
from .domain import uid,clock,CHANNELS
from .importer import phone_norm,taka_minor,write_customers,write_sales
from .staff import LEADS,audit

LIMIT=5000
CONTACT_FIELDS=['name','phone','address','location','dob','gender','permission','channels','evidence','source']
PURCHASE_FIELDS=['line_id','invoice','company','store','date','sku','category','model','quantity','paid_bdt','status']
REQUIRED={'contacts':['name','phone'],'purchases':['name','phone','line_id','invoice','company','store','date','sku','category','model','quantity']}
ALIASES={
 'name':['name','full name','customer name','customer'],
 'phone':['phone','mobile','mobile number','mobile no','phone number','contact number'],
 'address':['address','present address','customer address'],
 'location':['location','city','district'], 'dob':['dob','date of birth','birthday'],
 'gender':['gender','sex'],'permission':['permission','consent','contact permission'],
 'channels':['channels','permitted channels'],'evidence':['evidence','consent evidence','consent reference'],
 'source':['source','lead source'], 'line_id':['line_id','line id','sales line id','transaction line id'],
 'invoice':['invoice','invoice number','invoice no'], 'company':['company','business','sbu'],
 'store':['store','shop','shop id','outlet'],'date':['date','sale date','sales date','purchase date'],
 'sku':['sku','sku code','product code'],'category':['category','product category'],
 'model':['model','product model','product name','product'], 'quantity':['quantity','qty','units'],
 'paid_bdt':['paid_bdt','paid bdt','line amount','sales value','sales amount'],
 'status':['status','completed','checked'],
}
CATEGORIES={'SMARTPHONE','TABLET','ECOSYSTEM','TV','AC','HOME_APPLIANCE','EV','LAPTOP','SERVICE'}

def fail(message,status=400):raise HTTPException(status,message)
def encode(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'),sort_keys=True)
def clean(value,limit=1500):
    if value is None:return ''
    if isinstance(value,(datetime,date)):return value.date().isoformat() if isinstance(value,datetime) else value.isoformat()
    if isinstance(value,float) and value.is_integer():value=int(value)
    s=str(value).strip()
    if len(s)>limit:raise ValueError('A cell exceeds the allowed length.')
    return s
def key(s):return re.sub('[^a-z0-9]','',str(s).casefold())

def file_rows(b):
    kind=b.get('kind')
    if kind not in REQUIRED:fail('Choose Contacts or Purchases.')
    if 'manual' in b:
        if not isinstance(b['manual'],dict):fail('Enter a contact record.')
        headers=CONTACT_FIELDS
        return headers,[[b['manual'].get(f,'') for f in headers]],'Manual contact'
    filename=str(b.get('filename',''))[:180]
    if filename.lower().endswith('.xlsx'):ext='xlsx'
    elif filename.lower().endswith('.csv'):ext='csv'
    else:fail('Upload a CSV or XLSX file. Legacy XLS and macro-enabled files are not supported.')
    try:
        data=base64.b64decode(b.get('content',''),validate=True)
        if not 0<len(data)<=4*1024*1024:fail('The file must be no larger than 4 MB.')
        if ext=='csv':
            text=data.decode('utf-8-sig')
            delimiter='\t' if text.splitlines()[0].count('\t')>text.splitlines()[0].count(',') else ','
            values=[]
            for row in csv.reader(io.StringIO(text),delimiter=delimiter,strict=True):
                values.append(row)
                if len(values)>LIMIT+1:fail('Upload at most 5,000 rows at a time.')
        else:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                infos=z.infolist()
                if len(infos)>500 or sum(i.file_size for i in infos)>40*1024*1024:fail('The workbook is too large after expansion.')
                if any('vbaProject' in i.filename or 'externalLinks/' in i.filename for i in infos):fail('Remove macros and external links; upload values only.')
                for info in infos:
                    if info.filename.endswith(('.xml','.rels')):
                        raw=z.read(info).replace(b'\x00',b'').upper()
                        if b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:fail('XML entity declarations are not accepted in uploads.')
            import openpyxl
            book=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=False,keep_links=False)
            try:
                sheet=next((s for s in book if s.sheet_state=='visible'),None)
                if sheet is None:fail('The workbook has no visible sheet.')
                if sheet.max_column and sheet.max_column>80:fail('Upload at most 80 columns.')
                if sheet.max_row and sheet.max_row>LIMIT+1:fail('Upload at most 5,000 rows at a time.')
                values=[]
                for cells in sheet.iter_rows():
                    if any(c.data_type=='f' for c in cells):fail('The workbook contains formulas. Paste values and upload again.')
                    values.append([clean(c.value) for c in cells])
                    if len(values)>LIMIT+1:fail('Upload at most 5,000 rows at a time.')
            finally:book.close()
        if not values:fail('The file is empty.')
        headers=[clean(x,160) for x in values[0]]
        while headers and not headers[-1]:headers.pop()
        if not headers or len(headers)>80 or any(not x for x in headers):fail('Use one non-empty header for each column in the first row.')
        if len(set(headers))!=len(headers):fail('Column headers must be unique.')
        if any(len(row)>len(headers) and any(clean(c) for c in row[len(headers):]) for row in values[1:]):fail('Some rows have more values than column headers.')
        rows=[[clean(x) for x in row[:len(headers)]] for row in values[1:]]
        if not any(any(x for x in row) for row in rows):fail('The file contains no data rows.')
        return headers,rows,PurePath(filename.replace('\\','/')).name
    except HTTPException:raise
    except Exception as e:
        if isinstance(e,UnicodeDecodeError):fail('Save the CSV using UTF-8 encoding.')
        fail('The file could not be read. Use a valid UTF-8 CSV or a values-only XLSX workbook.')

def mappings(headers,kind):
    fields=CONTACT_FIELDS+(PURCHASE_FIELDS if kind=='purchases' else [])
    return {f:next((h for h in headers if key(h) in {key(a) for a in ALIASES[f]}),'') for f in fields}

def normalized(raw,kind,asof):
    c={f:clean(raw.get(f)) for f in CONTACT_FIELDS}
    c['phone']=phone_norm(c['phone'])
    if not c['name'] or len(c['name'])>180:raise ValueError('Enter a full name of up to 180 characters.')
    if not c['phone']:raise ValueError('Enter a valid Bangladesh mobile number.')
    c['gender']=c['gender'] or 'Unknown'
    if c['gender'] not in ('Unknown','Female','Male','Other'):raise ValueError('Gender must be Female, Male, Other or Unknown.')
    if c['dob']:
        try:d=date.fromisoformat(c['dob'])
        except ValueError:raise ValueError('DOB must be YYYY-MM-DD.')
        if not date(1900,1,1)<=d<=asof:raise ValueError('DOB is outside the accepted range.')
    permission=c['permission'] or 'Unknown'
    permission={'yes':'Confirmed','no':'Unknown','y':'Confirmed','n':'Unknown'}.get(permission.casefold(),permission)
    if permission not in ('Unknown','Confirmed','Opted out','Wrong number','Declined'):raise ValueError('Contact permission is not recognized.')
    channels=[x.strip() for x in re.split('[,;|]',c['channels']) if x.strip()]
    lookup={x.casefold():x for x in CHANNELS}
    if any(x.casefold() not in lookup for x in channels):raise ValueError('Channels must use SMS, WhatsApp, Call or Email.')
    c['channels']=','.join(sorted({lookup[x.casefold()] for x in channels})) if permission=='Confirmed' else ''
    c['permission']=permission
    if permission=='Confirmed' and not c['evidence']:raise ValueError('Reference the existing consent evidence when permission is Confirmed.')
    if kind=='purchases':
        p={f:clean(raw.get(f)) for f in PURCHASE_FIELDS}
        if any(not p[f] for f in REQUIRED[kind] if f not in ('name','phone')):raise ValueError('Complete the required purchase fields.')
        try:day=date.fromisoformat(p['date'])
        except ValueError:raise ValueError('Purchase date must be YYYY-MM-DD.')
        if not date(1900,1,1)<=day<=asof:raise ValueError('Purchase date is in the future or outside the accepted range.')
        if len(p['line_id'])>180 or len(p['invoice'])>180:raise ValueError('Line and invoice IDs must be no longer than 180 characters.')
        p['category']=p['category'].upper().replace(' ','_')
        if p['category'] not in CATEGORIES:raise ValueError('Use a supported product category. Gift rows are not imported.')
        try:q=Decimal(p['quantity'])
        except InvalidOperation:raise ValueError('Enter a positive quantity.')
        if not q.is_finite() or not 0<q<=1000000:raise ValueError('Enter a positive quantity no greater than 1,000,000.')
        p['quantity']=str(q)
        amount=taka_minor(p['paid_bdt']) if p['paid_bdt'] else None
        if p['paid_bdt'] and (amount is None or not 0<=amount<=10**14):raise ValueError('Line sales value must be a non-negative BDT amount.')
        p['amount']=amount;p['status']=p['status'] or 'Completed'
        if p['status'] not in ('Y','N','Completed'):raise ValueError('Import completed sales only: Y, N or Completed.')
        c.update(p)
    return c

def sale_same(existing,c):
    return all(str(existing[k])==str(c[k]) for k in ('invoice','company','store','date','sku','category','model','status')) and Decimal(str(existing['quantity']))==Decimal(c['quantity']) and existing['amount']==c['amount']

def classify(d,c,kind,seen_phones,seen_lines):
    existing=d.one('SELECT id,name,phone FROM customers WHERE phone=?',(c['phone'],))
    original=d.one('SELECT * FROM sales WHERE id=?',(c['line_id'],)) if kind=='purchases' else None
    if original:
        if existing and original['customer_id']==existing['id'] and sale_same(original,c):return 'Duplicate','Purchase line already exists; skipped.',existing['id']
        return 'Invalid','Line ID conflicts with a recorded sale. Use the controlled correction process.',''
    if kind=='purchases' and c['line_id'] in seen_lines:
        return 'Invalid','Line ID repeats within this upload; give each invoice line its own stable ID.',''
    if kind=='purchases':seen_lines.add(c['line_id'])
    prior=seen_phones.get(c['phone'])
    if existing and existing['name'].strip().casefold()!=c['name'].casefold():
        return 'Review','This phone belongs to a different recorded name; a manager must review.',existing['id']
    if prior and prior.casefold()!=c['name'].casefold():
        return 'Invalid','This file assigns different names to the same phone. Correct the source before import.',''
    seen_phones[c['phone']]=c['name']
    if kind=='contacts' and (existing or prior):return 'Duplicate','Contact already exists; existing details and permissions will be preserved.',existing['id'] if existing else ''
    return 'Ready','Link to existing customer; preserve contact details.' if existing else 'Create new contact'+(' and record purchase.' if kind=='purchases' else '; no purchase history is assumed.'),existing['id'] if existing else ''

def access(d,bid,u,lock=False):
    b=d.one('SELECT * FROM ingest_batches WHERE id=?'+(' FOR UPDATE' if DB_URL and lock else ''),(bid,))
    if not b or u['role'] not in LEADS and b['created_by']!=u['username']:fail('Import not found.',404)
    return b

def details(d,bid,u,page=1):
    b=access(d,bid,u)
    counts={x['state']:x['n'] for x in d.rows('SELECT state,COUNT(*) n FROM ingest_rows WHERE batch_id=? GROUP BY state',(bid,))}
    page=max(1,page);total=d.scalar('SELECT COUNT(*) FROM ingest_rows WHERE batch_id=?',(bid,))
    rows=d.rows('SELECT * FROM ingest_rows WHERE batch_id=? ORDER BY row_no LIMIT 50 OFFSET ?',(bid,(page-1)*50))
    for row in rows:
        row['data']=json.loads(row['data'])
        if u['role'] in LEADS and row['customer_id']:
            row['existing_customer']=d.one('SELECT id,name,phone,permission FROM customers WHERE id=?',(row['customer_id'],))
    b.pop('payload_hash',None);b['summary']=json.loads(b['summary']) if b['summary'] else None
    return {'batch':b,'counts':counts,'items':rows,'page':page,'size':50,'total':total,'can_review':u['role'] in LEADS}

def stage(d,b,u,asof):
    headers,values,filename=file_rows(b);kind=b['kind']
    mapping=b.get('mapping') or mappings(headers,kind)
    if not isinstance(mapping,dict) or any(v and v not in headers for v in mapping.values()):fail('Choose source columns from this file.')
    if any(not mapping.get(f) for f in REQUIRED[kind]):fail('Map all required fields before validating.')
    indices={f:headers.index(h) for f,h in mapping.items() if h and f in ALIASES}
    raw=[{f:row[i] if i<len(row) else '' for f,i in indices.items()} for row in values if any(str(x).strip() for x in row)]
    if not 1<=len(raw)<=LIMIT:fail('Use between 1 and 5,000 data rows.')
    digest=hashlib.sha256(encode({'kind':kind,'rows':raw}).encode()).hexdigest()
    bid=uid()
    d.q("INSERT INTO ingest_batches(id,filename,kind,state,created_by,created_at,payload_hash) VALUES (?,?,?,'Staged',?,?,?)",(bid,filename,kind,u['username'],clock().isoformat(),digest))
    phones={};lines=set()
    for num,r in enumerate(raw,2):
        try:
            c=normalized(r,kind,asof);state,reason,cid=classify(d,c,kind,phones,lines)
        except (ValueError,TypeError) as e:c={k:clean(v) for k,v in r.items()};state,reason,cid='Invalid',str(e),''
        d.q('INSERT INTO ingest_rows(batch_id,row_no,data,state,reason,customer_id) VALUES (?,?,?,?,?,?)',(bid,num,encode(c),state,reason,cid))
    audit(d,u['username'],'Import staged',bid+' · '+kind+' · '+str(len(raw))+' rows')
    return details(d,bid,u)

def commit(d,bid,u,asof):
    batch=access(d,bid,u,True)
    if batch['state']=='Committed':return json.loads(batch['summary'])
    if batch['state']!='Staged':fail('This import is no longer staged.',409)
    if d.scalar("SELECT COUNT(*) FROM ingest_rows WHERE batch_id=? AND state='Review'",(bid,)):fail('Resolve all duplicate-name reviews before importing.',409)
    # One committed receipt per normalized file, even across concurrent previews.
    existing=d.one('SELECT batch_id FROM ingest_receipts WHERE payload_hash=?',(batch['payload_hash'],))
    if existing:
        prior=d.one('SELECT summary FROM ingest_batches WHERE id=?',(existing['batch_id'],))
        result={**json.loads(prior['summary']),'already_imported':True,'original_batch':existing['batch_id']}
        d.q("UPDATE ingest_batches SET state='Committed',completed_at=?,summary=? WHERE id=?",(clock().isoformat(),encode(result),bid));return result
    if not d.q('INSERT INTO ingest_receipts(payload_hash,batch_id) VALUES (?,?) ON CONFLICT DO NOTHING',(batch['payload_hash'],bid)).rowcount:fail('This file is being imported in another session; retry shortly.',409)
    rows=d.rows('SELECT * FROM ingest_rows WHERE batch_id=? ORDER BY row_no',(bid,))
    added=updated=linked=purchases=skipped=invalid=0
    for row in rows:
        if row['state']!='Ready':
            invalid+=int(row['state']=='Invalid');skipped+=int(row['state']!='Invalid');continue
        c=normalized(json.loads(row['data']),batch['kind'],asof)
        customer=d.one('SELECT * FROM customers WHERE phone=?'+(' FOR UPDATE' if DB_URL else ''),(c['phone'],))
        if row['resolution'] in ('link','fill_missing'):
            if not customer or customer['id']!=row['customer_id']:fail('The reviewed customer changed. Revalidate this upload.',409)
        elif customer and customer['name'].strip().casefold()!=c['name'].casefold():fail('A customer changed after preview. Revalidate this upload.',409)
        if batch['kind']=='purchases':
            previous=d.one('SELECT * FROM sales WHERE id=?',(c['line_id'],))
            if previous:
                if customer and previous['customer_id']==customer['id'] and sale_same(previous,c):skipped+=1;continue
                fail('A purchase line changed after preview. Revalidate this upload.',409)
        if customer:
            cid=customer['id'];linked+=1
            # Linking never overwrites a name, address, permission, opt-out or channel preference.
            if batch['kind']=='contacts' and row['resolution']=='fill_missing':
                if customer['name'].strip().casefold()!=c['name'].casefold():fail('The recorded name changed. Revalidate before updating details.',409)
                d.q("UPDATE customers SET location=CASE WHEN location='' THEN ? ELSE location END,gender=CASE WHEN gender='Unknown' THEN ? ELSE gender END WHERE id=?",(c['location'],c['gender'],cid))
                detail=d.one('SELECT * FROM contact_details WHERE customer_id=?',(cid,))
                if not detail:d.q('INSERT INTO contact_details VALUES (?,?,?,?,?,?,?)',(cid,c['address'],c['dob'],c['source'] or batch['filename'],u['username'],clock().isoformat(),bid))
                else:d.q("UPDATE contact_details SET address=CASE WHEN address='' THEN ? ELSE address END,dob=CASE WHEN dob='' THEN ? ELSE dob END,source=CASE WHEN source='' THEN ? ELSE source END WHERE customer_id=?",(c['address'],c['dob'],c['source'],cid))
                updated+=1;d.q("UPDATE ingest_rows SET state='Updated',customer_id=? WHERE batch_id=? AND row_no=?",(cid,bid,row['row_no']));continue
            if batch['kind']=='contacts':
                skipped+=1;d.q("UPDATE ingest_rows SET state='Duplicate',reason='Existing contact preserved.' WHERE batch_id=? AND row_no=?",(bid,row['row_no']));continue
        else:
            cid='DXC-'+uid()
            write_customers(d,[(cid,c['phone'],c['name'],c['location'],c['gender'],'Clear','',c['permission'],c['evidence'])])
            d.q('UPDATE customers SET channels=? WHERE id=?',(c['channels'],cid))
            d.q('INSERT INTO contact_details VALUES (?,?,?,?,?,?,?)',(cid,c['address'],c['dob'],c['source'] or batch['filename'],u['username'],clock().isoformat(),bid));added+=1
        if batch['kind']=='purchases':
            write_sales(d,[(c['line_id'],cid,c['invoice'],c['company'],c['store'],c['date'],c['sku'],c['category'],c['model'],c['quantity'],c['amount'],c['status'],'SALE','')]);purchases+=1
        d.q("UPDATE ingest_rows SET state='Imported',customer_id=? WHERE batch_id=? AND row_no=?",(cid,bid,row['row_no']))
    if purchases:
        refresh_profiles(d,asof.isoformat())
        for co in d.rows('SELECT * FROM cohorts'):rebuild_cohort(d,co,asof.isoformat())
    result={'new_contacts':added,'updated_contacts':updated,'linked_rows':linked,'purchase_lines':purchases,'skipped':skipped,'invalid':invalid,'already_imported':False}
    d.q("UPDATE ingest_batches SET state='Committed',completed_at=?,summary=? WHERE id=?",(clock().isoformat(),encode(result),bid))
    d.q('INSERT INTO imports VALUES (?,?,?,?,?,?)',(bid,clock().isoformat(),batch['filename'],purchases,added,invalid))
    audit(d,u['username'],'Import committed',bid+' · '+encode(result));return result

def register(app,who,asof_fn):
    def staff(d,r):
        u=who(d,r,write=True)
        if u['role'] not in ('operator','manager','admin'):fail('Staff access is required.',403)
        return u

    @app.post('/api/ingest/inspect')
    def inspect(b:dict,r:Request):
        with db() as d:staff(d,r)
        headers,rows,filename=file_rows(b)
        return {'headers':headers,'sample':rows[:5],'rows':len([x for x in rows if any(x)]),'mapping':mappings(headers,b['kind']),'fields':CONTACT_FIELDS+(PURCHASE_FIELDS if b['kind']=='purchases' else []),'required':REQUIRED[b['kind']],'filename':filename}

    @app.post('/api/ingest/preview')
    def preview(b:dict,r:Request):
        with db() as d:return stage(d,b,staff(d,r),asof_fn())

    @app.get('/api/ingest')
    def history(r:Request):
        with db() as d:
            u=staff(d,r);own=u['role'] not in LEADS
            return {'items':d.rows('SELECT id,filename,kind,state,created_by,created_at,completed_at,summary FROM ingest_batches'+(' WHERE created_by=?' if own else '')+' ORDER BY created_at DESC LIMIT 100',(u['username'],) if own else ())}

    @app.get('/api/ingest/{bid}')
    def batch(bid:str,r:Request,page:int=1):
        with db() as d:return details(d,bid,staff(d,r),page)

    @app.get('/api/ingest/{bid}/report')
    def report(bid:str,r:Request):
        with db() as d:
            u=staff(d,r);batch=access(d,bid,u)
            rows=d.rows('SELECT row_no,data,state,reason FROM ingest_rows WHERE batch_id=? ORDER BY row_no',(bid,))
            buf=io.StringIO();w=csv.writer(buf);w.writerow(['row','name','phone','state','detail'])
            def safe(value):
                s=str(value or '')
                return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
            for row in rows:
                c=json.loads(row['data']);w.writerow([row['row_no'],safe(c.get('name')),safe(c.get('phone')),row['state'],safe(row['reason'])])
            audit(d,u['username'],'Import report exported',bid)
            return {'filename':'DX_import_'+bid+'.csv','csv':buf.getvalue()}

    @app.post('/api/ingest/{bid}/review')
    def review(bid:str,b:dict,r:Request):
        with db() as d:
            if not DB_URL:d.q('BEGIN IMMEDIATE')
            u=staff(d,r);current=access(d,bid,u,True)
            if u['role'] not in LEADS:fail('A manager must resolve conflicting names.',403)
            if current['state']!='Staged':fail('This import is no longer staged.',409)
            row=d.one('SELECT * FROM ingest_rows WHERE batch_id=? AND row_no=?',(bid,b.get('row_no')))
            if not row or row['state'] not in ('Review','Duplicate') or b.get('decision') not in ('link','skip','fill_missing'):fail('Choose a review row and Link existing or Skip.')
            if not str(b.get('reason','')).strip():fail('Record the reason for the review decision.')
            decision=b['decision'];state='Ready' if decision in ('link','fill_missing') else 'Skipped'
            if decision=='fill_missing':
                c=json.loads(row['data']);person=d.one('SELECT name FROM customers WHERE id=?',(row['customer_id'],))
                if current['kind']!='contacts' or not person or person['name'].strip().casefold()!=c['name'].casefold():fail('Fill missing details is available only for the same named recorded contact.')
            if decision in ('link','fill_missing') and not row['customer_id']:fail('No recorded customer is available to link.')
            d.q('UPDATE ingest_rows SET state=?,resolution=?,reason=? WHERE batch_id=? AND row_no=?',(state,decision,'Manager decision: '+str(b['reason']).strip()[:500],bid,row['row_no']))
            audit(d,u['username'],'Import duplicate reviewed',bid+' · row '+str(row['row_no'])+' · '+decision)
            return details(d,bid,u)

    @app.post('/api/ingest/{bid}/commit')
    def apply(bid:str,b:dict,r:Request):
        if b.get('confirm') is not True:fail('Confirm that only ready rows should be imported.')
        with db() as d:
            if not DB_URL:d.q('BEGIN IMMEDIATE')
            return commit(d,bid,staff(d,r),asof_fn())

    @app.post('/api/ingest/{bid}/cancel')
    def cancel(bid:str,b:dict,r:Request):
        with db() as d:
            u=staff(d,r);current=access(d,bid,u,True)
            if current['state']!='Staged':fail('Only a staged import can be cancelled.',409)
            d.q("UPDATE ingest_batches SET state='Cancelled',completed_at=? WHERE id=?",(clock().isoformat(),bid));audit(d,u['username'],'Import cancelled',bid)
            return {'message':'Import cancelled. No records were imported.'}

    @app.get('/api/contacts')
    def contacts(r:Request,q:str='',page:int=1):
        with db() as d:
            u=staff(d,r)
            if u['role'] not in LEADS:fail('The complete contact register is available to managers.',403)
            params=[];where='1=1'
            if q.strip():where='(LOWER(c.name) LIKE ? OR c.phone LIKE ? OR LOWER(c.id) LIKE ?)';params=['%'+q.strip().lower()[:100]+'%']*3
            total=d.scalar('SELECT COUNT(*) FROM customers c WHERE '+where,params)
            items=d.rows('SELECT c.*,x.address,x.dob,x.source,x.created_by,x.created_at FROM customers c LEFT JOIN contact_details x ON x.customer_id=c.id WHERE '+where+' ORDER BY c.name,c.id LIMIT 25 OFFSET ?',params+[(max(1,page)-1)*25])
            from .domain import in_audience
            for c in items:c['audience']='Eligible' if in_audience(c,asof_fn()) else 'No qualifying purchase' if not c['last_date'] else 'Waiting / outside window'
            return {'items':items,'total':total,'page':max(1,page),'size':25}
