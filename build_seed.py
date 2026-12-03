import csv, gzip, hashlib, json, re, sqlite3, sys
from pathlib import Path
from datetime import date
from app.importer import phone_norm,taka_minor

base=Path(sys.argv[1]); out=Path(sys.argv[2]);out.parent.mkdir(parents=True,exist_ok=True)
src=base/'customer-cohorts';ev=base/'dxne-cohorts'
customers={}; n=0;skipped=0
for r in csv.DictReader(open(src/'customer_cohorts.csv',encoding='utf-8-sig')):
 p=phone_norm(r['normalized_mobile'])
 if not p:continue
 customers[p]=(r['customer_id'],p,r['latest_customer_name'],r['address_location_candidate'],'Unknown',
  'Review' if int(r['name_variants'] or 0)>1 or 'Recorded returns' in r['review_note'] else 'Clear',r['review_note'],'Confirmed','DX owner confirmation on 28 Oct 2026; confirm each contact channel before use.')
for r in csv.DictReader(open(ev/'DXNE_customer_cohorts.csv',encoding='utf-8-sig')):
 p=phone_norm(r['normalized_mobile'])
 if not p:continue
 if p in customers:
  old=customers[p];customers[p]=(*old[:5],'Review','Cross-source EV and retail phone match; confirm identity.',*old[7:]);continue
 review='Yes' in r['serial_review_required']
 customers[p]=(r['customer_id'],p,r['latest_name'],'','Unknown','Review' if review else 'Clear','DXNE serial review required.' if review else '','Confirmed','DX owner confirmation on 28 Oct 2026; confirm each contact channel before use.')

def cat(raw,model):
 return 'TABLET' if raw=='PAD' or (raw=='MOBILE' and re.search('PAD',model,re.I)) else {'MOBILE':'SMARTPHONE','ECO':'ECOSYSTEM','ECO-DDL':'ECOSYSTEM'}.get(raw,raw)

with gzip.open(out,'wt',encoding='utf-8',compresslevel=5) as f:
 def emit(x):f.write(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
 emit({'format':'dx-crm-seed-v1','source':'DX historical retail through 26 Oct 2026 and DXNE through 24 Oct 2026; snapshot','exceptions':3786,'known_limitations':['Gift rows excluded; unlinked returns flagged for review; no 2019–2020 supplied history; historical gaps; source consent is owner attestation, not channel evidence.']})
 for r in customers.values():emit(['C',*r])
 c=sqlite3.connect(src/'analysis.sqlite')
 for sn,tab,row,co,store,day,inv,raw,model,sku,qty,amount,p,status in c.execute("SELECT src,sheet,rownum,company,shop,date,invoice,cat,model,sku,qty,value,phone,approved FROM sales WHERE cat<>'GIFT'"):
  p=phone_norm(p)
  if p not in customers or not day or not qty:skipped+=1;continue
  try: date.fromisoformat(day)
  except ValueError:skipped+=1;continue
  model=model or sku or ''
  emit(['S',f'RETAIL:{sn}:{tab}:{row}',customers[p][0],inv or '',co or '',store or '',day,sku or '',cat(raw,model),model,qty,taka_minor(amount) if amount else None,status,'RETURN' if qty<0 else 'SALE','']);n+=1
 for r in csv.DictReader(open(ev/'DXNE_sales_validated.csv',encoding='utf-8-sig')):
  p=phone_norm(r['normalized_mobile']);qty=int(float(r['quantity'] or 0));price=taka_minor(r['reported_unit_price'])
  if p not in customers or qty<=0 or not r['sale_date']:skipped+=1;continue
  emit(['S','DXNE:'+r['source_row'],customers[p][0],r['invoice'],'DXNE',r['dealer_name'],r['sale_date'],r['sku'],'EV',r['model'],qty,price*qty if price and price>0 else None,'Completed','SALE','']);n+=1
print(json.dumps({'customers':len(customers),'lines':n,'skipped_non_gift_and_ev':skipped,'bytes':out.stat().st_size}))
