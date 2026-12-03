import hashlib,hmac,os,re,secrets,time
from html import escape
from urllib.parse import urlencode
from pathlib import Path
from datetime import date,timedelta
from fastapi import FastAPI,Request,HTTPException
from fastapi.responses import FileResponse,JSONResponse,Response,HTMLResponse,RedirectResponse
from contextlib import asynccontextmanager
from .db import db,initialize,rebuild_cohort,DB_URL
from .domain import today,clock,uid,date_value,date_window,in_audience,outreach_reason,safe_catalogue,CHANNELS
from .importer import taka_minor
from .staff import audit,metrics,LEADS,WRITERS

WEB=Path(__file__).resolve().parents[1]/'web'
if not WEB.exists(): WEB=Path(__file__).resolve().parents[1]/'preview'/'dist'
SECURE=os.getenv('DX_ALLOW_HTTP')!='1'
ORIGIN=os.getenv('DX_ORIGIN','http://127.0.0.1:8765')
COOKIE='dx_session'
ATTEMPTS={}

@asynccontextmanager
async def lifespan(app):
    initialize();yield

app=FastAPI(title='DX Customer 360',docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)

def phash(password,salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+'$'+hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()

def digest(t):return hashlib.sha256(t.encode()).hexdigest()

@app.middleware('http')
async def security(request,call_next):
    if request.method not in ('GET','HEAD','OPTIONS') and request.headers.get('origin','').rstrip('/')!=ORIGIN.rstrip('/'):
        return JSONResponse({'detail':'Request origin is not allowed.'},403)
    if request.method=='POST':
        try:n=int(request.headers.get('content-length','0'))
        except ValueError:n=0
        limit=6*1024*1024 if request.url.path in ('/api/ingest/inspect','/api/ingest/preview') else 65536
        if not 0<n<=limit:return JSONResponse({'detail':'Invalid request size.'},413)
        chunks=[];actual=0
        async for chunk in request.stream():
            actual+=len(chunk)
            if actual>limit:return JSONResponse({'detail':'Invalid request size.'},413)
            chunks.append(chunk)
        request._body=b''.join(chunks)
    response=await call_next(request)
    response.headers['Cache-Control']='no-store'
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return response

def who(d,r,write=False,admin=False):
    t=r.cookies.get(COOKIE,'')
    if not t or len(t)>128:raise HTTPException(401,'Sign in to continue.')
    u=d.one('SELECT u.username,u.role FROM sessions s JOIN users u ON s.username=u.username WHERE s.digest=? AND s.expiry>? AND u.enabled=1',(digest(t),int(time.time())))
    if not u:raise HTTPException(401,'Sign in to continue.')
    if admin and u['role']!='admin' or write and u['role']=='viewer':raise HTTPException(403,'Your role cannot make this change.')
    return u

def textval(b,key,limit=1000):return str(b.get(key) or '').strip()[:limit]
def dayval(b,key):
    try:return date_value(b.get(key,''))
    except (ValueError,TypeError):raise HTTPException(400,f'Enter a valid {key} date.')
def require(ok,msg,status=400):
    if not ok:raise HTTPException(status,msg)

@app.post('/api/login')
def login(b:dict,r:Request):
    name=textval(b,'username',100);pwd=str(b.get('password') or '')[:500];now=int(time.time())
    # Reject repeated guesses per account for a short interval. Production ingress also rate limits.
    ip=r.client.host if r.client else '';k=(ip,name.lower())
    for key,val in list(ATTEMPTS.items()):
        if now-val[0]>900:ATTEMPTS.pop(key,None)
    since,attempts=ATTEMPTS.get(k,(now,0));require(attempts<10,'Too many attempts; try later.',429)
    ATTEMPTS[k]=(since,attempts+1)
    with db() as d:
        u=d.one('SELECT * FROM users WHERE username=?',(name,))
        s=u['password_hash'].split('$')[0] if u else '0'*32
        candidate=phash(pwd,s)
        require(bool(u and hmac.compare_digest(candidate,u['password_hash']) and u['enabled']==1),'Incorrect sign-in.',401)
        ATTEMPTS.pop(k,None);t=secrets.token_urlsafe(32)
        d.q('DELETE FROM sessions WHERE expiry<=?',(now,));d.q('INSERT INTO sessions VALUES (?,?,?)',(digest(t),name,now+28800))
        audit(d,name,'Signed in')
        res=JSONResponse({'username':name,'role':u['role']});res.set_cookie(COOKIE,t,max_age=28800,httponly=True,secure=SECURE,samesite='strict');return res

@app.post('/api/logout')
def logout(r:Request,b:dict):
    with db() as d:
        token=digest(r.cookies.get(COOKIE,''))
        u=d.one('SELECT username FROM sessions WHERE digest=? AND expiry>?',(token,int(time.time())))
        if u:audit(d,u['username'],'Signed out')
        d.q('DELETE FROM sessions WHERE digest=?',(token,))
    res=JSONResponse({'ok':True});res.delete_cookie(COOKIE);return res

@app.post('/api/password')
def change_password(b:dict,r:Request):
    old=str(b.get('current') or '');new=str(b.get('new') or '')
    require(15<=len(new)<=500 and len(old)<=500 and new!=old,'Use a different password of 15–500 characters.')
    with db() as d:
        u=who(d,r)
        row=d.one('SELECT password_hash FROM users WHERE username=?'+(' FOR UPDATE' if DB_URL else ''),(u['username'],))
        require(hmac.compare_digest(phash(old,row['password_hash'].split('$')[0]),row['password_hash']),'Current password is incorrect.',403)
        n=d.q('UPDATE users SET password_hash=? WHERE username=? AND password_hash=?',(phash(new),u['username'],row['password_hash'])).rowcount
        require(n==1,'Password changed in another session. Sign in again.',409)
        d.q('DELETE FROM sessions WHERE username=?',(u['username'],));audit(d,u['username'],'Password changed')
    res=JSONResponse({'message':'Password changed. Sign in again.'});res.delete_cookie(COOKIE);return res

@app.get('/api/performance')
def performance(r:Request,start:str='',end:str=''):
    now=today();start=dayval({'start':start},'start') if start else (now-timedelta(days=6)).isoformat()
    end=dayval({'end':end},'end') if end else now.isoformat()
    require(start<=end<=now.isoformat() and (date.fromisoformat(end)-date.fromisoformat(start)).days<=365,'Choose a reporting range within the last day shown, up to 366 days.')
    with db() as d:
        u=who(d,r);require(u['role'] in WRITERS,'Performance is available to CS staff and managers.',403)
        return metrics(d,start,end,None if u['role'] in LEADS else u['username'])

def assignable(d,u):
    if u['role'] in LEADS:
        return d.rows("SELECT username,role FROM users WHERE enabled=1 AND role IN ('admin','manager','operator') ORDER BY username")
    return [u] if u['role']=='operator' else []

def task_owner(d,u,requested):
    name=requested or u['username']
    require(any(x['username']==name for x in assignable(d,u)),'Choose an active staff account you can assign.',403)
    return name

@app.post('/api/task/{task_id}/assign')
def assign_task(task_id:str,b:dict,r:Request):
    with db() as d:
        u=who(d,r,write=True);require(u['role'] in LEADS,'A manager must reassign this task.',403)
        t=d.one('SELECT * FROM tasks WHERE id=?',(task_id,));require(t and t['state']=='Planned','Only planned tasks can be reassigned.',404)
        get_customer(d,t['customer_id'],lock=True)
        owner=task_owner(d,u,textval(b,'owner',100))
        n=d.q("UPDATE tasks SET owner=? WHERE id=? AND state='Planned'",(owner,task_id)).rowcount
        require(n==1,'Task no longer planned.',409)
        event(d,t['customer_id'],t['offer_id'],'Task',t['channel'],'Reassigned',t['owner']+' → '+owner,u['username'])
    return {'message':'Task reassigned.'}

@app.get('/mode.js')
def mode():return Response('window.DX_DEMO = false;',media_type='application/javascript')

@app.get('/')
def home():return FileResponse(WEB/'index.html')

@app.get('/assets/{name}')
def assets(name:str):
    require(name in ('style.css','app.js'), 'Not found.',404)
    return FileResponse(WEB/'assets'/name)

@app.get('/healthz')
def health():
    with db() as d:d.scalar('SELECT 1')
    return {'status':'ok'}

def whatsapp_number():
    value=os.getenv('DX_WHATSAPP_NUMBER','').strip()
    return value if re.fullmatch(r'[1-9][0-9]{7,14}',value) else ''

@app.get('/l/{token}')
@app.get('/l/{token}/{step}')
def open_offer_link(token:str,step:str=''):
    require(bool(re.fullmatch(r'[A-Za-z0-9_-]{24,64}',token)) and step in ('','chat'),'Offer link unavailable.',404)
    with db() as d:
        link=d.one("SELECT * FROM offer_links WHERE digest=? AND state='Active' AND expires>=?",(digest(token),today().isoformat()))
        require(bool(link),'Offer link expired or unavailable.',404)
        customer=d.one('SELECT * FROM customers WHERE id=?',(link['customer_id'],))
        offer=d.one('SELECT * FROM offers WHERE id=?',(link['offer_id'],))
        require(bool(customer and offer and visible(customer) and customer['identity']=='Clear' and customer['permission']=='Confirmed' and 'SMS' in customer['channels'].split(',') and offer['status']=='Approved' and offer['starts']<=today().isoformat()<=offer['ends'] and member(d,customer['id'],offer) and whatsapp_number()),'Offer link expired or unavailable.',404)
        if step=='chat':
            d.q('UPDATE offer_links SET chat_clicks=chat_clicks+1 WHERE digest=?',(link['digest'],))
            return RedirectResponse('https://wa.me/'+whatsapp_number()+'?'+urlencode({'text':'Hello DX. I would like details about offer reference '+link['reference']+'.'}),303)
        d.q('UPDATE offer_links SET opens=opens+1 WHERE digest=?',(link['digest'],))
        # The public page and WhatsApp text never include a name, number or purchase detail.
        return HTMLResponse('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DX offer</title><link rel="stylesheet" href="/assets/style.css"></head><body><main class="login-wrap"><section class="card login"><div class="mark">DX</div><h1 class="section-gap">Your DX offer</h1><p class="sub">Open WhatsApp and send the prefilled offer reference to speak with DX.</p><p class="section-gap"><a class="button primary" href="/l/'+escape(token)+'/chat">Continue in WhatsApp</a></p></section></main></body></html>')

@app.get('/api/reference/{reference}')
def reference_lookup(reference:str,r:Request):
    with db() as d:
        who(d,r);link=d.one("SELECT * FROM offer_links WHERE reference=? AND state='Active' AND expires>=?",(reference.upper(),today().isoformat()))
        require(bool(link),'Offer reference not found or expired.',404)
        c=get_customer(d,link['customer_id']);o=d.one('SELECT * FROM offers WHERE id=?',(link['offer_id'],))
        require(bool(o and o['status']=='Approved' and o['starts']<=today().isoformat()<=o['ends'] and member(d,c['id'],o) and c['permission']=='Confirmed' and c['identity']=='Clear'),'Offer reference is no longer active.',404)
        return {'customer_id':c['id'],'offer_id':o['id'],'offer_name':o['name'],'terms':o['terms'],'catalogue':o['catalogue'],'reference':link['reference']}

def visible(c,now=None):return in_audience(c,now or today())
def get_customer(d,cid,lock=False):
    c=d.one('SELECT * FROM customers WHERE id=?'+(' FOR UPDATE' if lock and DB_URL else ''),(cid,))
    require(bool(c and visible(c)), 'Customer is outside the CS audience.',404)
    return c
def allowed_sql(alias='c'):
    return f'{alias}.last_date>=? AND {alias}.last_date<=? AND {alias}.first_date<=?'
def get_offers(d):return d.rows('SELECT * FROM offers ORDER BY priority,id')
def contact_events(d,cid):
    # Eligibility must not depend on the 300-row display limit for notes.
    return d.rows("SELECT * FROM activity WHERE customer_id=? AND action IN ('Promotion','Day 1 call') ORDER BY at DESC,id DESC LIMIT 2",(cid,))
def events(d,cid):return d.rows('SELECT * FROM activity WHERE customer_id=? ORDER BY at DESC LIMIT 300',(cid,))
def member(d,cid,offer):
    return bool(d.scalar('SELECT 1 FROM memberships WHERE cohort_id=? AND customer_id=?',(offer['cohort_id'],cid)))
def event(d,cid,offer,action,channel,result,note,actor):
    now=clock();d.q('INSERT INTO activity VALUES (?,?,?,?,?,?,?,?,?,?)',(uid(),cid,offer,action,channel,now.isoformat(),now.date().isoformat(),result,note,actor))

def enrich(d,rows,offers,preferred=""):
    if not rows:return rows
    ids=[x['id'] for x in rows];bind=','.join('?'*len(ids));byid={x['id']:x for x in rows}
    for x in rows:x['cohort_ids']=[];x['offer_ids']=[];x['last_touch']='';x['next_allowed']=''
    for x in d.rows(f'SELECT customer_id,cohort_id FROM memberships WHERE customer_id IN ({bind}) ORDER BY cohort_id',ids):byid[x['customer_id']]['cohort_ids'].append(x['cohort_id'])
    for x in d.rows(f"SELECT customer_id,MAX(date) AS last FROM activity WHERE customer_id IN ({bind}) AND action IN ('Promotion','Day 1 call') GROUP BY customer_id",ids):
        row=byid[x['customer_id']];row['last_touch']=x['last'];row['next_allowed']=(date.fromisoformat(x['last'])+timedelta(days=16)).isoformat()
    for x in rows:
        x['offer_ids']=[o['id'] for o in offers if o['cohort_id'] in x['cohort_ids']]
        candidates=[o for o in offers if o['id'] in x['offer_ids'] and (not preferred or o['id']==preferred)]
        avail=[o for o in candidates if o['status']=='Approved' and o['terms'] and safe_catalogue(o['catalogue']) and o['starts']<=today().isoformat()<=o['ends']]
        x['recommendation']=avail[0]['name'] if avail else next((o['name'] for o in candidates),'Needs a mapped offer')
        x['stage']=('Suppressed' if x['permission'] in ('Opted out','Wrong number','Declined') else
                    'Review identity' if x['identity']!='Clear' else 'Contact pause' if x['next_allowed']>today().isoformat() else
                    'Offer pending' if not avail else 'Channel check' if x['permission']!='Confirmed' or not x['channels'] else 'Ready to plan')
    return rows

@app.get('/api/overview')
def overview(r:Request):
    with db() as d:
        u=who(d,r);w=date_window(today());c=d.rows('SELECT * FROM cohorts ORDER BY id')
        memberships=d.rows(f'SELECT m.cohort_id,COUNT(*) n FROM memberships m JOIN customers c ON c.id=m.customer_id WHERE {allowed_sql()} GROUP BY m.cohort_id',w)
        counts={x['cohort_id']:x['n'] for x in memberships}
        for x in c:x['count']=counts.get(x['id'],0)
        k=d.one(f'''SELECT COUNT(*) AS eligible,COALESCE(SUM(CASE WHEN c.identity<>'Clear' THEN 1 ELSE 0 END),0) AS reviews
                   FROM customers c WHERE {allowed_sql()}''',w)
        k['waiting']=d.scalar('SELECT COUNT(*) FROM customers WHERE first_date>? AND first_date<=? AND last_date>=? AND last_date<=?',(w[2],w[1],w[0],w[1]))
        k['customers']=d.scalar('SELECT COUNT(*) FROM customers')
        k['lines']=d.scalar('SELECT COUNT(*) FROM sales')
        k['conversions']=d.scalar('SELECT COUNT(*) FROM conversions')
        k['conversion_value']=d.scalar('SELECT COALESCE(SUM(amount),0) FROM conversions')
        own=u['role']=='operator';person=(u['username'],) if own else ()
        k['due']=d.scalar(f"SELECT COUNT(*) FROM tasks t JOIN customers c ON c.id=t.customer_id WHERE {allowed_sql()} AND t.state='Planned' AND t.due<=?"+(' AND t.owner=?' if own else ''),(*w,w[1],*person))
        k['touches']=d.scalar("SELECT COUNT(*) FROM activity WHERE action IN ('Promotion','Day 1 call')"+(' AND actor=?' if own else ''),person)
        if own:
            k['conversions']=d.scalar('SELECT COUNT(*) FROM conversions WHERE logged_by=?',person)
            k['conversion_value']=d.scalar('SELECT COALESCE(SUM(amount),0) FROM conversions WHERE logged_by=?',person)
        return {'user':u,'staff':assignable(d,u),'date':w[1],'cutoff':w[0],'age_cutoff':w[2],'metrics':k,'cohorts':c,'offers':get_offers(d),'imports':d.rows('SELECT * FROM imports ORDER BY at DESC LIMIT 10'),
         'companies':d.rows("SELECT latest_company AS value, COUNT(*) n FROM customers WHERE latest_company<>'' GROUP BY latest_company ORDER BY n DESC LIMIT 30")}

@app.get('/api/queue')
def queue(r:Request,q:str='',cohort:str='',company:str='',category:str='',offer:str='',page:int=1):
    with db() as d:
        who(d,r);where=[allowed_sql()];vals=list(date_window(today()))
        if q.strip():
            needle='%'+q.strip().lower()[:80]+'%';where.append('(LOWER(c.name) LIKE ? OR c.phone LIKE ? OR LOWER(c.latest_model) LIKE ? OR LOWER(c.id) LIKE ?)');vals.extend([needle]*4)
        if cohort:where.append('EXISTS(SELECT 1 FROM memberships m WHERE m.customer_id=c.id AND m.cohort_id=?)');vals.append(cohort)
        if offer:
            where.append('EXISTS(SELECT 1 FROM memberships m JOIN offers o ON o.cohort_id=m.cohort_id WHERE m.customer_id=c.id AND o.id=?)');vals.append(offer)
        if company:where.append('c.latest_company=?');vals.append(company)
        if category:where.append('c.latest_category=?');vals.append(category)
        filters=' AND '.join(where);page=max(1,min(page,20000));total=d.scalar('SELECT COUNT(*) FROM customers c WHERE '+filters,vals)
        data=d.rows('SELECT c.* FROM customers c WHERE '+filters+' ORDER BY c.last_date,c.first_date,c.id LIMIT 25 OFFSET ?',vals+[(page-1)*25])
        return {'items':enrich(d,data,get_offers(d),offer),'total':total,'page':page,'size':25}

@app.get('/api/customer/{cid}')
def customer(cid:str,r:Request):
    with db() as d:
        who(d,r);c=get_customer(d,cid);enrich(d,[c],get_offers(d))
        return {'customer':c,'sales':d.rows('SELECT * FROM sales WHERE customer_id=? ORDER BY date DESC,id DESC LIMIT 150',(cid,)),
          'evidence':d.rows('SELECT m.cohort_id,p.date,p.model,p.amount,p.quantity,p.invoice FROM memberships m JOIN sales p ON p.id=m.sale_id WHERE m.customer_id=? ORDER BY m.cohort_id',(cid,)),
          'activity':events(d,cid),'tasks':d.rows('SELECT * FROM tasks WHERE customer_id=? ORDER BY due,id LIMIT 100',(cid,)),
          'coupons':d.rows('SELECT * FROM coupons WHERE customer_id=? ORDER BY created DESC LIMIT 100',(cid,)),
          'conversions':d.rows('SELECT * FROM conversions WHERE customer_id=? ORDER BY date DESC LIMIT 100',(cid,))}

@app.get('/api/activity')
def activity(r:Request):
    with db() as d:
        u=who(d,r);w=date_window(today());f=allowed_sql();own=u['role']=='operator';args=(*w,u['username']) if own else w
        return {'tasks':d.rows(f"SELECT t.*,c.name,o.name AS offer_name FROM tasks t JOIN customers c ON c.id=t.customer_id JOIN offers o ON o.id=t.offer_id WHERE {f}"+(' AND t.owner=?' if own else '')+" ORDER BY t.due,t.id LIMIT 200",args),
          'activity':d.rows(f'SELECT a.*,c.name FROM activity a JOIN customers c ON c.id=a.customer_id WHERE {f}'+(' AND a.actor=?' if own else '')+' ORDER BY a.at DESC LIMIT 150',args),
          'conversions':d.rows(f'SELECT v.*,c.name FROM conversions v JOIN customers c ON c.id=v.customer_id WHERE {f}'+(' AND v.logged_by=?' if own else '')+' ORDER BY v.date DESC LIMIT 150',args)}

@app.post('/api/cohorts')
def save_cohort(b:dict,r:Request):
    cid=textval(b,'id',40) or 'R-'+uid()[:8];name=textval(b,'name',150);category=textval(b,'category',50)
    require(name and category,'Name and category are required.')
    start,end=dayval(b,'start_date'),dayval(b,'end_date');require(start<=end,'The start date must precede the end date.')
    lo=taka_minor(b.get('min_bdt')) if b.get('min_bdt') not in ('',None) else None
    hi=taka_minor(b.get('max_bdt')) if b.get('max_bdt') not in ('',None) else None
    require((lo is not None or b.get('min_bdt') in ('',None)) and (hi is not None or b.get('max_bdt') in ('',None)) and (lo is None or lo>=0) and (hi is None or hi>=0) and (lo is None or hi is None or lo<=hi),'Invalid price range.')
    with db() as d:
        u=who(d,r,admin=True)
        d.q('INSERT INTO cohorts VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,category=excluded.category,start_date=excluded.start_date,end_date=excluded.end_date,min_paid=excluded.min_paid,max_paid=excluded.max_paid,description=excluded.description',(cid,name,category,start,end,lo,hi,textval(b,'description',500)))
        rebuild_cohort(d,d.one('SELECT * FROM cohorts WHERE id=?',(cid,)),today().isoformat())
        audit(d,u['username'],'Cohort saved',cid)
    return {'ok':True}

@app.post('/api/offers')
def save_offer(b:dict,r:Request):
    oid=textval(b,'id',40) or 'O-'+uid()[:8];co=textval(b,'cohort_id',40);name=textval(b,'name',180);status=textval(b,'status',20)
    terms=textval(b,'terms',2000);catalogue=textval(b,'catalogue',1200);journey=textval(b,'journey',50)
    require(name and status in ('Draft','Approved','Paused') and journey in ('SMS → WhatsApp','WhatsApp → Day 1 call','Manual outreach'),'Check offer name, status and journey.')
    start=dayval(b,'starts') if b.get('starts') else '';end=dayval(b,'ends') if b.get('ends') else ''
    require(not(start and end) or start<=end,'Offer validity dates are reversed.')
    require(status!='Approved' or bool(start and end and terms and safe_catalogue(catalogue)),'Approved offers require final terms, validity and an HTTPS catalogue.')
    try:priority=int(b.get('priority',100));require(0<=priority<=10000,'Priority must be 0–10000.')
    except (ValueError,TypeError):raise HTTPException(400,'Invalid priority.')
    with db() as d:
        u=who(d,r,admin=True);require(d.scalar('SELECT 1 FROM cohorts WHERE id=?',(co,)),'Select a valid cohort.')
        d.q('INSERT INTO offers VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET cohort_id=excluded.cohort_id,name=excluded.name,terms=excluded.terms,catalogue=excluded.catalogue,status=excluded.status,starts=excluded.starts,ends=excluded.ends,journey=excluded.journey,priority=excluded.priority',(oid,co,name,terms,catalogue,status,start,end,journey,priority))
        audit(d,u['username'],'Offer saved',oid+' · '+status)
    return {'ok':True}

@app.post('/api/plan-batch')
def plan_batch(b:dict,r:Request):
    oid=textval(b,'offer_id',40);channel=textval(b,'channel',20);due=dayval(b,'due');now=today();when=date.fromisoformat(due)
    try:limit=int(b.get('limit',25))
    except (ValueError,TypeError):raise HTTPException(400,'Enter a batch size from 1 to 500.')
    require(1<=limit<=500 and channel in CHANNELS and when>=now,'Choose a valid channel, date and batch size (1–500).')
    with db() as d:
        if not DB_URL:d.q('BEGIN IMMEDIATE')
        u=who(d,r,write=True);require(u['role'] in LEADS,'A manager must plan cohort batches.',403)
        actor=u['username'];owner=task_owner(d,u,textval(b,'owner',100))
        o=d.one('SELECT * FROM offers WHERE id=?',(oid,))
        require(bool(o and o['status']=='Approved' and o['starts']<=due<=o['ends'] and o['terms'] and safe_catalogue(o['catalogue'])),'Choose an approved offer valid on the due date.')
        w=date_window(now);w=(max(w[0],date_window(when)[0]),w[1],w[2]);pause=(when-timedelta(days=15)).isoformat()
        rows=d.rows(f'''SELECT c.* FROM customers c JOIN memberships m ON m.customer_id=c.id
             WHERE m.cohort_id=? AND {allowed_sql()} AND c.permission='Confirmed' AND c.identity='Clear'
             AND (',' || c.channels || ',') LIKE ?
             AND NOT EXISTS (SELECT 1 FROM activity a WHERE a.customer_id=c.id AND a.action IN ('Promotion','Day 1 call') AND a.date>=?)
             AND NOT EXISTS (SELECT 1 FROM tasks t WHERE t.customer_id=c.id AND t.state='Planned')
             ORDER BY c.last_date,c.first_date,c.id LIMIT ?'''+(' FOR UPDATE OF c SKIP LOCKED' if DB_URL else ''),(o['cohort_id'],*w,'%,'+channel+',%',pause,limit))
        n=0
        for c in rows:
            inserted=d.q('INSERT INTO tasks(id,customer_id,offer_id,channel,due,owner,state,created_by) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING',(uid(),c['id'],oid,channel,due,owner,'Planned',actor)).rowcount
            if inserted:
                n+=1;event(d,c['id'],oid,'Task',channel,'Planned',due,actor)
    return {'ok':True,'planned':n,'message':f'{n} tasks scheduled. No messages sent.'}

@app.post('/api/customer/{cid}/action')
def action(cid:str,b:dict,r:Request):
    a=textval(b,'action',30);note=textval(b,'note',1500);now=today();day=now.isoformat()
    with db() as d:
        if not DB_URL:d.q('BEGIN IMMEDIATE')
        u=who(d,r,write=True);c=get_customer(d,cid,lock=True);actor=u['username']
        if a=='preferences':
            permission=textval(b,'permission',30);identity=textval(b,'identity',20);owner=textval(b,'owner',100)
            require(permission in ('Unknown','Confirmed','Opted out','Wrong number','Declined') and identity in ('Clear','Review'),'Invalid preference.')
            raw=b.get('channels',[]);require(isinstance(raw,list) and all(isinstance(x,str) and x in CHANNELS for x in raw),'Select valid channels.')
            require(bool(note),'Record the evidence or reason for the change.')
            if c['permission'] in ('Opted out','Wrong number','Declined') and permission=='Confirmed':require(u['role']=='admin','An admin must review re-consent.',403)
            owner=(task_owner(d,u,owner) if owner else '') if u['role'] in LEADS else c['owner']
            d.q('UPDATE customers SET permission=?,channels=?,evidence=?,identity=?,owner=? WHERE id=?',(permission,','.join(sorted(set(raw))) if permission=='Confirmed' else '',note,identity,owner,cid))
            if permission in ('Opted out','Wrong number','Declined'):d.q("UPDATE tasks SET state='Cancelled' WHERE customer_id=? AND state='Planned'",(cid,))
            event(d,cid,None,'Preference','','Updated',note,actor);return {'ok':True}
        if a=='note':
            require(note,'Enter a note.');event(d,cid,None,'Note','','Recorded',note,actor);return {'ok':True}
        if a=='cancel':
            t=d.one("SELECT owner FROM tasks WHERE id=? AND customer_id=? AND state='Planned'",(textval(b,'task_id',40),cid))
            require(bool(t and (u['role'] in LEADS or t['owner']==actor)),'You can cancel only your own planned task.',403)
            n=d.q("UPDATE tasks SET state='Cancelled' WHERE id=? AND customer_id=? AND state='Planned'",(textval(b,'task_id',40),cid)).rowcount
            require(n==1,'Task is not planned.');event(d,cid,None,'Task','','Cancelled',note,actor);return {'ok':True}
        oid=textval(b,'offer_id',40);offer=d.one('SELECT * FROM offers WHERE id=?',(oid,));require(bool(offer),'Select an offer.')
        belong=member(d,cid,offer);history=contact_events(d,cid)
        if u['role']=='operator' and a in ('schedule','record','day1','offerlink','coupon'):
            t=d.one("SELECT owner FROM tasks WHERE customer_id=? AND state='Planned'",(cid,))
            require(not t or t['owner']==actor,'This customer has a task assigned to another agent. Ask a manager to reassign it.',403)
        if a in ('schedule','record','day1','offerlink'):
            channel=textval(b,'channel',20);require(channel in CHANNELS,'Select a contact channel.')
            due=dayval(b,'due') if a=='schedule' else day
            require(due>=day,'Due date cannot be in the past.')
            reason=outreach_reason(c,offer,channel,history,date.fromisoformat(due),belong)
            if a=='day1':
                touches=[h for h in history if h['action'] in ('Promotion','Day 1 call')];last=touches[0] if touches else None
                require(offer['journey']=='WhatsApp → Day 1 call' and channel=='Call' and last and last['action']=='Promotion' and last['channel']=='WhatsApp' and last['offer_id']==oid and last['date']==(now-timedelta(days=1)).isoformat(),'The one next-day call is available only on the day after that offer’s WhatsApp contact.')
                reason=outreach_reason(c,offer,channel,[],now,belong)
            require(not reason,reason)
            if a=='offerlink':
                require(channel=='SMS' and offer['journey']=='SMS → WhatsApp','Choose an SMS to WhatsApp journey.')
                require(whatsapp_number() and ORIGIN.startswith('https://'),'DX IT must configure the HTTPS CRM address and DX WhatsApp number.')
                token=secrets.token_urlsafe(24);ref='DX-'+secrets.token_hex(5).upper()
                exp=min(offer['ends'],(now+timedelta(days=14)).isoformat())
                d.q("UPDATE offer_links SET state='Replaced' WHERE customer_id=? AND offer_id=? AND state='Active'",(cid,oid))
                d.q('INSERT INTO offer_links(digest,reference,customer_id,offer_id,expires,created,state) VALUES (?,?,?,?,?,?,?)',(digest(token),ref,cid,oid,exp,clock().isoformat(),'Active'))
                event(d,cid,oid,'Offer link','SMS','Prepared',ref,actor)
                return {'ok':True,'link':ORIGIN.rstrip('/')+'/l/'+token,'message':'Offer link prepared. No SMS was sent.'}
            if a=='schedule':
                require(not d.scalar("SELECT 1 FROM tasks WHERE customer_id=? AND state='Planned'",(cid,)),'There is already a planned task for this customer.')
                owner=task_owner(d,u,textval(b,'owner',100))
                n=d.q('INSERT INTO tasks(id,customer_id,offer_id,channel,due,owner,state,created_by) VALUES (?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING',(uid(),cid,oid,channel,due,owner,'Planned',actor)).rowcount
                require(n==1,'There is already a planned task for this customer.')
                event(d,cid,oid,'Task',channel,'Planned',due,actor);return {'ok':True,'message':'Task scheduled. No message sent.'}
            result=textval(b,'result',50);require(result in ('Sent','Seen','Not seen','Interested','Declined','No answer','Opted out','Wrong number'),'Record the contact result.')
            event(d,cid,oid,'Day 1 call' if a=='day1' else 'Promotion',channel,result,note,actor)
            d.q("UPDATE tasks SET state='Completed',completed_by=?,completed_date=? WHERE customer_id=? AND state='Planned' AND offer_id=? AND channel=? AND due<=?",(actor,day,cid,oid,channel,day))
            d.q("UPDATE tasks SET state='Cancelled' WHERE customer_id=? AND state='Planned'",(cid,))
            if result in ('Opted out','Wrong number','Declined'):d.q('UPDATE customers SET permission=?,channels=? WHERE id=?',(result,'',cid))
            return {'ok':True,'message':'Contact logged. The contact pause is now active.'}
        require(offer['status']=='Approved' and offer['starts']<=day<=offer['ends'] and belong,'A current approved matching offer is required.')
        if a=='coupon':
            require(c['identity']=='Clear' and c['permission'] not in ('Opted out','Wrong number','Declined'),'Resolve the customer hold before issuing a coupon.')
            require(not d.scalar("SELECT 1 FROM coupons WHERE customer_id=? AND offer_id=? AND state='Issued' AND expires>=?",(cid,oid,day)),'An unexpired coupon already exists for this offer.')
            expiry=dayval(b,'expires');require(day<=expiry<=offer['ends'],'Coupon expiry must fall within the offer validity period.')
            code='DX-'+secrets.token_hex(6).upper();store=textval(b,'store',200)
            d.q('INSERT INTO coupons VALUES (?,?,?,?,?,?,?)',(code,cid,oid,expiry,'Issued',store,clock().isoformat()))
            event(d,cid,oid,'Coupon','','Issued',code,actor);return {'ok':True,'message':'Coupon issued: '+code,'code':code}
        if a=='conversion':
            invoice=textval(b,'invoice',120);company=textval(b,'company',150);store=textval(b,'store',200);amount=taka_minor(b.get('amount'));code=textval(b,'code',40).upper()
            require(invoice and company and store and amount is not None and amount>=0,'Enter company, store, invoice and amount.')
            require(not d.scalar('SELECT 1 FROM conversions WHERE company=? AND invoice=?',(company,invoice)),'This invoice is already attributed.')
            if code:
                n=d.q("UPDATE coupons SET state='Redeemed' WHERE code=? AND customer_id=? AND offer_id=? AND state='Issued' AND expires>=? AND (store='' OR store=?)",(code,cid,oid,day,store)).rowcount
                require(n==1,'Coupon is invalid, expired, used or restricted to another store.')
            n=d.q('INSERT INTO conversions(id,customer_id,offer_id,company,store,invoice,amount,date,coupon,state,logged_by) VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(company,invoice) DO NOTHING',(uid(),cid,oid,company,store,invoice,amount,day,code or None,'Awaiting reconciliation',actor)).rowcount
            require(n==1,'This invoice is already attributed.')
            event(d,cid,oid,'Conversion','','Logged',invoice,actor);return {'ok':True,'message':'Conversion recorded for ERP reconciliation.'}
        raise HTTPException(400,'Unknown action.')


from .ingest import register as register_ingest
register_ingest(app,who,lambda:today())
