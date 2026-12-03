import csv,gzip,json,re
from pathlib import Path
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP
from .db import db,initialize,refresh_profiles,rebuild_cohort
from .domain import today,clock,uid,date_value

CUSTOMER_COLUMNS=('id','phone','name','location','gender','identity','review_note','permission','evidence')
SALES_COLUMNS=('id','customer_id','invoice','company','store','date','sku','category','model','quantity','amount','status','kind','original_line')

def phone_norm(s):
    n=re.sub(r'[^0-9]','',str(s or ''))
    if n.startswith('00880'):n=n[2:]
    if n.startswith('01') and len(n)==11:n='88'+n
    if n.startswith('1') and len(n)==10:n='880'+n
    return '+'+n if re.fullmatch('8801[3-9][0-9]{8}',n) else ''

def taka_minor(v):
    try:
        d=Decimal(str(v).replace(',',''))
        if d.is_finite():return int((d*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
    except (InvalidOperation,ValueError):pass
    return None

def write_customers(d,rows):
    d.many('INSERT INTO customers('+','.join(CUSTOMER_COLUMNS)+') VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING',rows)

def write_sales(d,rows):
    d.many('INSERT INTO sales('+','.join(SALES_COLUMNS)+') VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET '+','.join(f'{c}=excluded.{c}' for c in SALES_COLUMNS[1:]),rows)

def load_seed(path):
    initialize();n=c=0;chunk=[];mode=None
    with db() as d,gzip.open(path,'rt',encoding='utf-8') as f:
        meta=json.loads(next(f));assert meta['format']=='dx-crm-seed-v1'
        for line in f:
            t,*vals=json.loads(line)
            if mode is not None and (mode!=t or len(chunk)>=4000):
                (write_customers if mode=='C' else write_sales)(d,chunk);chunk=[]
            mode=t;chunk.append(vals)
            if t=='C':c+=1
            elif t=='S':n+=1
            else:raise ValueError('Unknown seed record')
        if chunk:(write_customers if mode=='C' else write_sales)(d,chunk)
        refresh_profiles(d,today().isoformat())
        for co in d.rows('SELECT * FROM cohorts'):rebuild_cohort(d,co,today().isoformat())
        d.q('INSERT INTO imports VALUES (?,?,?,?,?,?)',(uid(),clock().isoformat(),meta['source'],n,c,meta.get('exceptions',0)))
    return {'customer_rows':c,'purchase_lines':n}

def load_csv(path):
    """Mapped ERP batch. Stable namespaced IDs are supplied by the ERP adapter."""
    initialize();processed=errors=added=0;batch=[]
    required={'line_id','invoice','company','store','date','sku','category','model','quantity','paid_bdt','status','kind','original_line','phone','name'}
    with db() as d,open(path,encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f)
        if not required.issubset(r.fieldnames or []):raise ValueError('Missing normalized fields: '+', '.join(sorted(required-set(r.fieldnames or []))))
        for x in r:
            try:
                if not x['line_id'] or not x['invoice'] or not x['company'] or x['kind'] not in ('SALE','RETURN','VOID'):raise ValueError()
                day=date_value(x['date'])
                if day>today().isoformat():raise ValueError()
                qty=Decimal(x['quantity'])
                if not qty.is_finite() or qty==0 or (x['kind']=='SALE' and qty<0):raise ValueError()
                if x['category'].upper()=='GIFT':continue
                p=phone_norm(x['phone'])
                original=d.one('SELECT customer_id FROM sales WHERE id=?',(x['original_line'],)) if x['original_line'] else None
                if not p and not original:raise ValueError()
                existing=(d.one('SELECT * FROM customers WHERE id=?',(original['customer_id'],)) if original else d.one('SELECT * FROM customers WHERE phone=?',(p,)))
                if x['kind']!='SALE' and not existing:raise ValueError()
                paid=taka_minor(x['paid_bdt']) if x['paid_bdt'] else None
                if x['paid_bdt'] and paid is None:raise ValueError()
            except (ValueError,InvalidOperation,TypeError):errors+=1;continue
            if existing:
                cid=existing['id']
                if x['name'] and existing['name'] and x['name'].strip().casefold()!=existing['name'].strip().casefold():
                    d.q("UPDATE customers SET identity='Review',review_note=? WHERE id=?",('Name conflict on same phone; verify identity.',cid))
                if x['kind'] in ('RETURN','VOID') and not original:
                    d.q("UPDATE customers SET identity='Review',review_note=? WHERE id=?",('Return or cancellation has no matched line; verify retained purchases.',cid))
            else:
                cid='DXC-'+uid();write_customers(d,[(cid,p,x['name'],'','Unknown','Clear','','Unknown','')]);added+=1
            write_sales(d,[(x['line_id'],cid,x['invoice'],x['company'],x['store'],day,x['sku'],x['category'].upper(),x['model'],str(qty),paid,x['status'],x['kind'],x['original_line'])]);processed+=1
        refresh_profiles(d,today().isoformat())
        for co in d.rows('SELECT * FROM cohorts'):rebuild_cohort(d,co,today().isoformat())
        d.q('INSERT INTO imports VALUES (?,?,?,?,?,?)',(uid(),clock().isoformat(),Path(path).name,processed,added,errors))
    return {'lines':processed,'new_customers':added,'exceptions':errors}
