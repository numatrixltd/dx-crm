'use strict';
const DEMO=window.DX_DEMO===true, REVIEW=window.DX_REVIEW===true;
const root=document.querySelector('#app'), drawer=document.querySelector('#drawer');
const fmt=new Intl.NumberFormat('en-BD'), tfmt=new Intl.NumberFormat('en-BD',{maximumFractionDigits:2});
const money=v=>v==null?'—':'BDT '+tfmt.format(v/100);
const number=v=>fmt.format(Number(v)||0);
const html=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const shortDate=s=>s?new Date(s.slice(0,10)+'T00:00:00Z').toLocaleDateString('en-GB',{day:'2-digit',month:'short',year:'numeric',timeZone:'UTC'}):'—';
const purchaseDate=s=>REVIEW&&s?new Date(s.slice(0,7)+'-01T00:00:00Z').toLocaleDateString('en-GB',{month:'short',year:'numeric',timeZone:'UTC'}):shortDate(s);
const purchaseValue=v=>REVIEW?({0:'Zero value',1000000:'Below BDT 20,000',3000000:'BDT 20,000–40,000',5000000:'Above BDT 40,000'}[v]||'—'):money(v);
const addDays=(s,n)=>{let d=new Date(s+'T00:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
const dd=s=>s?s.slice(0,10):'';
const OPTIONS=['SMS','WhatsApp','Call','Email'];
const CATS=['ANY','SMARTPHONE','TABLET','ECOSYSTEM','TV','AC','HOME_APPLIANCE','EV','LAPTOP','SERVICE'];
const CAT_LABEL={ANY:'All categories',SMARTPHONE:'Smartphones',TABLET:'Tablets',ECOSYSTEM:'Ecosystem',TV:'TVs',AC:'Air conditioners',HOME_APPLIANCE:'Home appliances',EV:'EVs',LAPTOP:'Laptops',SERVICE:'Services'};
const labelCat=s=>CAT_LABEL[s]||s||'—';
const NAV=[['overview','Overview','grid'],['queue','Outreach queue','queue'],['customers','Eligible customers','people'],['cohorts','Cohorts','layers'],['campaigns','Campaigns','send'],['activity','Activity & sales','pulse'],['performance','Performance','pulse'],['ingest','Data import','db'],['contacts','Contact register','people'],['data','Data sources','db'],['feedback','Feedback','info']];
const paths={grid:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',queue:'<path d="M8 6h13M8 12h13M8 18h13M3 6h.1M3 12h.1M3 18h.1"/>',people:'<circle cx="9" cy="8" r="3"/><path d="M3 20v-2a6 6 0 0112 0v2m1-15a3 3 0 010 6m2 3a5 5 0 013 4v2"/>',layers:'<path d="m12 3 9 5-9 5-9-5zm-9 9 9 5 9-5m-18 4 9 5 9-5"/>',send:'<path d="M22 2 9 15m13-13-8 20-5-7-7-5z"/>',pulse:'<path d="M2 12h5l3-7 4 14 3-7h5"/>',db:'<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>',info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.1"/>',calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18m-12-7v4m6-4v4"/>',clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',check:'<path d="m5 12 4 4L19 6"/>',arrow:'<path d="M4 12h15m-6-6 6 6-6 6"/>',search:'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',close:'<path d="m6 6 12 12M6 18 18 6"/>',plus:'<path d="M12 5v14m-7-7h14"/>',filter:'<path d="M3 5h18l-7 8v6l-4 2v-8z"/>',refresh:'<path d="M20 7v5h-5M4 17v-5h5m-4-3a8 8 0 0114-3m-14 12a8 8 0 0014-3"/>'};
const ico=n=>'<svg class="ico" viewBox="0 0 24 24" aria-hidden="true">'+(paths[n]||paths.info)+'</svg>';
const chip=(s,t='')=>'<span class="chip '+t+'">'+html(s)+'</span>';
const stageColor=s=>({Approved:'green','Ready to plan':'green','Offer pending':'amber','Channel check':'amber','Review identity':'amber','Contact pause':'blue',Suppressed:'red',Draft:'amber',Review:'amber','Review only':'amber',Paused:'blue',Planned:'blue',Completed:'green'}[s]||'');
const S={view:'queue',data:null,queue:null,activity:null,performance:null,feedback:[],range:{start:'',end:''},filters:{q:'',cohort:'',company:'',category:'',offer:'',page:1},detail:null,detailView:'history'};
const demoDate=window.DX_REVIEW_DATE||'2026-11-10', demoCut=window.DX_REVIEW_CUTOFF||'2021-11-10', demoAge=window.DX_REVIEW_AGE||'2026-10-26';
function demoSeed(){
 const defs=[
 ['R01','Value phone replacement','SMARTPHONE','2019-01-01','2025-12-31',1,1999999,'Smartphone bought below BDT 20,000.'],
 ['R02','Premium phone replacement or TV','SMARTPHONE','2019-01-01','2025-12-31',4000001,null,'Smartphone bought above BDT 40,000.'],
 ['R03','Mid-price phone upgrade','SMARTPHONE','2019-01-01','2025-12-31',2000000,4000000,'Smartphone bought from BDT 20,000 through 40,000.'],
 ['R04','Recent phone accessories','SMARTPHONE','2026-01-01','2099-12-31',null,null,'Smartphone bought from 2026 onward.'],
 ['R05','Tablet productivity','TABLET','2019-01-01','2099-12-31',null,null,'Tablet owners; consider compatible accessories.'],
 ['R06','Ecosystem expansion','ECOSYSTEM','2019-01-01','2099-12-31',null,null,'Ecosystem buyers; consider a related product.'],
 ['R07','Home entertainment','TV','2019-01-01','2099-12-31',null,null,'TV owners; consider audio or service.'],
 ['R08','EV care and cross-sale','EV','2019-01-01','2099-12-31',null,null,'DXNE owners; consider care or cross-sale.'],
 ['R09','TCL AC clearance prospects','ANY',demoCut,'2099-12-31',null,null,'Proposed DX buyer audience; check cooling need and local availability.'],
 ['R10','Mobile exchange prospects','SMARTPHONE',demoCut,'2099-12-31',null,null,'Proposed retained smartphone owners; confirm trade-in eligibility.']];
 const cohorts=defs.map(([id,name,category,start_date,end_date,min_paid,max_paid,description])=>({id,name,category,start_date,end_date,min_paid,max_paid,description}));
 const offerList=[['O01','R01','Trade in for a new smartphone · up to 50% off'],['O02','R02','Premium smartphone replacement · 50% off'],['O03','R02','TCL 43-inch Google TV · BDT 30,000 · 6-month EMI'],['O04','R03','Smartphone upgrade options'],['O05','R04','Compatible accessory bundle'],['O06','R05','Tablet productivity accessories'],['O07','R06','Complementary ecosystem product'],['O08','R07','Home audio or service'],['O09','R08','EV service or DX cross-sale']];
 const offers=offerList.map(([id,cohort_id,name],i)=>({id,cohort_id,name,status:i===0||i===5?'Approved':'Draft',terms:i===0||i===5?'Demonstration terms only. No actual offer or redemption.':'',catalogue:i===0||i===5?'https://example.com/demo-catalogue':'',starts:'2026-11-01',ends:'2026-12-31',priority:i+1,journey:'SMS → WhatsApp'}));
 offers.push(
 {id:'TCL-AC',cohort_id:'R09',name:'TCL AC Stock Clearance',status:'Draft',terms:'Confirm models, prices, stock by outlet, installation, warranty and validity.',catalogue:'',starts:'',ends:'',priority:20,journey:'SMS → WhatsApp'},
 {id:'MOB-EX',cohort_id:'R10',name:'Mobile Exchange Program',status:'Draft',terms:'Working proposal of up to 50% off for an eligible trade-in. Terms and valuation pending.',catalogue:'',starts:'',ends:'',priority:21,journey:'SMS → WhatsApp'});
 const raw=[
 ['Amina S.','2022-01-12','2022-01-12','Redmi 10','SMARTPHONE',14999,'DXTEL','Shop 19'],
 ['Rafi H.','2022-04-03','2022-04-03','Redmi Note 11','SMARTPHONE',17999,'DXTEL','Shops 5 & 6'],
 ['Nadia I.','2022-05-19','2022-05-19','Xiaomi 12 Pro','SMARTPHONE',65999,'DXTEL','Shop 51'],
 ['Imran K.','2023-02-23','2023-02-23','Redmi Note 12','SMARTPHONE',22499,'DXTEL','Shop 19'],
 ['Samira N.','2023-04-07','2023-04-07','Xiaomi Smart Band','ECOSYSTEM',4499,'DXTEL','Shop 51'],
 ['Farhan A.','2023-06-20','2023-06-20','Xiaomi Pad 6','TABLET',34999,'DXTEL','Shops 5 & 6'],
 ['Rumana F.','2023-10-08','2023-10-08','Redmi 12','SMARTPHONE',16299,'DXTEL','Shop 19'],
 ['Hasan M.','2024-01-10','2024-01-10','Xiaomi Smart TV','TV',38999,'DXTEL','Shop 51'],
 ['Maliha R.','2024-04-23','2024-04-23','Redmi Note 13 Pro','SMARTPHONE',36599,'DXTEL','Shops 5 & 6'],
 ['Rashed B.','2024-08-12','2024-08-12','Redmi Buds','ECOSYSTEM',3699,'DXTEL','Shop 19'],
 ['Tanvir S.','2025-02-09','2025-02-09','Aima electric scooter','EV',null,'DXNE','Demo dealer'],
 ['Shaila D.','2025-03-17','2025-03-17','Xiaomi 14','SMARTPHONE',72000,'DXTEL','Shop 51'],
 ['Omar J.','2025-07-26','2025-07-26','Redmi 14C','SMARTPHONE',14299,'DXTEL','Shop 19'],
 ['Raisa A.','2026-02-16','2026-02-16','Redmi Note 15','SMARTPHONE',24999,'DXTEL','Shops 5 & 6'],
 ['Kamal M.','2024-09-07','2026-10-24','Redmi Note 15','SMARTPHONE',25499,'DXTEL','Shop 51'],
 ['Boundary example','2026-10-26','2026-10-26','Redmi A7','SMARTPHONE',11999,'DXTEL','Shop 19'],
 ['Recent sample A','2026-10-27','2026-10-27','Redmi 15C','SMARTPHONE',15799,'DXTEL','Shop 19'],
 ['Recent sample B','2026-11-06','2026-11-06','Xiaomi Smart Band','ECOSYSTEM',4499,'DXTEL','Shop 51'],
 ['Old sample','2021-11-09','2021-11-09','Redmi 9A','SMARTPHONE',9999,'DXTEL','Shop 51']];
 const customers=raw.map(([name,first_date,last_date,latest_model,latest_category,price,latest_company,latest_store],i)=>({id:'DEMO-'+String(i+1).padStart(3,'0'),name,phone:'Demo · •••• '+String(2100+i),first_date,last_date,latest_model,latest_category,latest_company,latest_store,identity:i===2||i===7?'Review':'Clear',review_note:i===2?'Demo identity conflict; confirm before contact.':'',permission:i===11?'Opted out':'Confirmed',channels:i===3?'':'SMS,WhatsApp,Call',evidence:'Demo consent only',owner:i===0?'demo-agent-01':'',location:'Demo Dhaka',gender:'Unknown',spend:price==null?0:price*100,purchases:i===14?2:1}));
 const sales=customers.flatMap((c,i)=>{
  const r={id:'LINE-'+c.id,customer_id:c.id,invoice:'INV-DEMO-'+(101+i),date:c.last_date,model:c.latest_model,category:c.latest_category,amount:raw[i][5]==null?null:raw[i][5]*100,company:c.latest_company,store:c.latest_store,sku:'SKU-'+(101+i),quantity:1,kind:'SALE',status:i===6?'N':'Y'};
  return i===14?[r,{...r,id:r.id+'-OLD',invoice:'INV-DEMO-OLD',date:c.first_date,model:'Redmi 12',amount:1450000}]:[r];
 });
 return {customers,sales,cohorts,offers,activity:[{id:'A0',customer_id:'DEMO-007',offer_id:'O01',action:'Promotion',channel:'SMS',date:'2026-11-06',at:'2026-11-06T13:00:00+06:00',result:'Sent',note:'Demonstration contact',actor:'demo-agent-01'}],tasks:[{id:'T0',customer_id:'DEMO-001',offer_id:'O01',channel:'SMS',due:demoDate,owner:'demo-agent-01',state:'Planned'}],coupons:[],conversions:[]};
}
let demo,demoRole='admin';
let drawerFocus=null,viewRequest=0;
if(REVIEW)S.view='overview';
const sampleStaff=[{username:'demo-agent-01',role:'operator'},{username:'demo-agent-02',role:'operator'},{username:'demo-manager',role:'manager'},{username:'demo-admin',role:'admin'}];
const demoUser=()=>REVIEW?{username:'Dewan Kanon',role:'manager'}:sampleStaff.find(s=>s.role===demoRole);
if(DEMO&&!REVIEW){try{demo=JSON.parse(localStorage.getItem('dx-crm-preview-v6'))||demoSeed()}catch{demo=demoSeed()}}
const eligible=c=>!!(c.first_date&&c.last_date&&c.first_date<=demoAge&&c.last_date>=demoCut&&c.last_date<=demoDate);
const matches=(p,co)=>p.kind==='SALE'&&p.date>=co.start_date&&p.date<=co.end_date&&p.date<=demoDate&&(co.category==='ANY'||p.category===co.category)&&(co.min_paid==null||p.amount!=null&&p.amount>=p.quantity*co.min_paid)&&(co.max_paid==null||p.amount!=null&&p.amount<=p.quantity*co.max_paid);
let saleSource=null,salesIndex=new Map();
const salesFor=id=>{
 if(saleSource!==demo.sales){saleSource=demo.sales;salesIndex=new Map();for(const p of saleSource){if(!salesIndex.has(p.customer_id))salesIndex.set(p.customer_id,[]);salesIndex.get(p.customer_id).push(p)}}
 return salesIndex.get(id)||[];
};
const matched=(c,co)=>salesFor(c.id).filter(p=>REVIEW?p.cohorts?.includes(co.id):matches(p,co)).sort((a,b)=>b.date.localeCompare(a.date))[0];
const demoOffers=c=>demo.offers.filter(o=>demo.cohorts.some(co=>co.id===o.cohort_id&&matched(c,co))).sort((a,b)=>a.priority-b.priority);
const valid=o=>o&&o.status==='Approved'&&o.starts<=demoDate&&o.ends>=demoDate&&o.terms&&safeUrl(o.catalogue);
function safeUrl(s){try{let u=new URL(s);return u.protocol==='https:'&&u.hostname&&!u.username&&!u.password}catch{return false}}
const suppressed=c=>['Opted out','Wrong number','Declined'].includes(c.permission);
const demoTouches=c=>demo.activity.filter(a=>a.customer_id===c.id&&['Promotion','Day 1 call'].includes(a.action)).sort((a,b)=>b.at.localeCompare(a.at));
function demoEnrich(c,preferred=''){
 const offers=demoOffers(c), chosen=offers.find(o=>o.id===preferred), active=(chosen?[chosen]:offers).find(valid), last=demoTouches(c)[0], next=last?addDays(last.date,16):'';
 return {...c,cohort_ids:demo.cohorts.filter(co=>matched(c,co)).map(co=>co.id),offer_ids:offers.map(o=>o.id),recommendation:(chosen||active||(REVIEW&&offers.find(o=>o.id==='MOB-EX'))||offers[0])?.name||'Needs a mapped offer',last_touch:last?.date||'',next_allowed:next,
 stage:REVIEW?'Review only':suppressed(c)?'Suppressed':c.identity!=='Clear'?'Review identity':next>demoDate?'Contact pause':!active?'Offer pending':c.permission!=='Confirmed'||!c.channels?'Channel check':'Ready to plan'};
}
function persist(){if(DEMO&&!REVIEW)localStorage.setItem('dx-crm-preview-v6',JSON.stringify(demo))}
function demoCheck(ok,msg){if(!ok)throw new Error(msg)}
function demoEvent(c,offer,action,channel,result,note){demo.activity.unshift({id:crypto.randomUUID(),customer_id:c.id,offer_id:offer?.id||null,action,channel,result,note,actor:demoUser().username,date:demoDate,at:demoDate+'T'+new Date().toISOString().slice(11,23)+'+06:00'})}
function demoApi(url,b){
 let [path,query]=url.split('?'),p=new URLSearchParams(query), live=demo.customers.filter(eligible);
 if(path==='/api/overview')return {user:demoUser(),staff:demoUser().role==='operator'?[demoUser()]:sampleStaff,date:demoDate,cutoff:demoCut,age_cutoff:demoAge,
 metrics:{eligible:live.length,waiting:demo.customers.filter(c=>c.first_date>demoAge&&c.first_date<=demoDate).length,reviews:live.filter(c=>c.identity!=='Clear').length,due:demo.tasks.filter(t=>t.state==='Planned'&&t.due<=demoDate).length,customers:demo.customers.length,lines:demo.sales.length,touches:demo.activity.filter(a=>['Promotion','Day 1 call'].includes(a.action)).length,conversions:demo.conversions.length,conversion_value:demo.conversions.reduce((a,b)=>a+b.amount,0)},
 cohorts:demo.cohorts.map(co=>({...co,count:live.filter(c=>matched(c,co)).length})),offers:demo.offers,companies:[...new Set(live.map(c=>c.latest_company))].map(value=>({value})),imports:[{source:REVIEW?'Random de-identified historical sample':'Synthetic demonstration records',at:demoDate,rows:demo.sales.length,customers:demo.customers.length,exceptions:0}]};
 if(path==='/api/queue'){
   const q=(p.get('q')||'').toLowerCase(),co=p.get('cohort'),company=p.get('company'),category=p.get('category'),offer=p.get('offer'),page=+p.get('page')||1;
   const items=live.filter(c=>(!q||[c.name,c.phone,c.latest_model,c.id].some(v=>v.toLowerCase().includes(q)))&&(!company||c.latest_company===company)&&(!category||c.latest_category===category)&&(!offer||demoOffers(c).some(o=>o.id===offer))&&(!co||demo.cohorts.some(r=>r.id===co&&matched(c,r)))).sort((a,b)=>a.last_date.localeCompare(b.last_date)||a.first_date.localeCompare(b.first_date)||a.id.localeCompare(b.id));
   return {items:items.slice((page-1)*25,page*25).map(c=>demoEnrich(c,offer)),total:items.length,page,size:25};
 }
 if(path==='/api/activity'){
  const named=a=>({...a,name:live.find(c=>c.id===a.customer_id)?.name});
  const u=demoUser(),own=u.role==='operator';
  return {tasks:demo.tasks.filter(t=>!own||t.owner===u.username).map(t=>named({...t,offer_name:demo.offers.find(o=>o.id===t.offer_id)?.name})).filter(x=>x.name),activity:demo.activity.filter(t=>!own||t.actor===u.username).map(named).filter(x=>x.name),conversions:demo.conversions.filter(t=>!own||t.logged_by===u.username).map(named).filter(x=>x.name)};
 }
 if(path.startsWith('/api/task/')&&b){
  const t=demo.tasks.find(x=>x.id===path.split('/')[3]&&x.state==='Planned');demoCheck(t&&['manager','admin'].includes(demoUser().role)&&sampleStaff.some(s=>s.username===b.owner),'Select an active staff member for a planned task.');
  t.owner=b.owner;persist();return {message:'Demo task reassigned.'};
 }
 if(path==='/api/performance'){
  const u=demoUser(),start=p.get('start')||addDays(demoDate,-6),end=p.get('end')||demoDate;
  demoCheck(start<=end&&end<=demoDate,'Choose a valid date range.');
  const inRange=x=>x>=start&&x<=end;
  const rows=sampleStaff.filter(s=>u.role!=='operator'||s.username===u.username).map(s=>{
   const touches=demo.activity.filter(a=>a.actor===s.username&&inRange(a.date)&&['Promotion','Day 1 call'].includes(a.action)),sales=demo.conversions.filter(a=>a.logged_by===s.username&&inRange(a.date));
   return {...s,enabled:1,contacts:touches.length,customers_contacted:new Set(touches.map(a=>a.customer_id)).size,interested:new Set(touches.filter(a=>a.result==='Interested').map(a=>a.customer_id)).size,tasks_completed:demo.tasks.filter(t=>t.completed_by===s.username&&inRange(t.completed_date)).length,open_due:demo.tasks.filter(t=>t.owner===s.username&&t.state==='Planned'&&inRange(t.due)).length,conversions:sales.length,value:sales.reduce((n,a)=>n+a.amount,0)};
  });
  const totals={};for(const k of ['contacts','interested','tasks_completed','open_due','conversions','value'])totals[k]=rows.reduce((n,a)=>n+a[k],0);
  return {rows,totals,work:demo.activity.filter(a=>inRange(a.date)&&(u.role!=='operator'||a.actor===u.username)).slice(0,100),account:[],start,end};
 }
 if(path==='/api/plan-batch'&&b){
  const o=demo.offers.find(x=>x.id===b.offer_id),limit=Number(b.limit);
  demoCheck(valid(o)&&b.due>=demoDate&&b.due<=o.ends&&limit>=1&&limit<=500,'Choose an approved offer, due date and batch size.');
  const pool=live.filter(c=>c.identity==='Clear'&&c.permission==='Confirmed'&&c.channels.split(',').includes(b.channel)&&demoOffers(c).some(x=>x.id===o.id)&&!demo.tasks.some(t=>t.customer_id===c.id&&t.state==='Planned')&&(!demoTouches(c)[0]||addDays(demoTouches(c)[0].date,16)<=b.due)).sort((a,b)=>a.last_date.localeCompare(b.last_date)).slice(0,limit);
  for(const c of pool){demo.tasks.push({id:crypto.randomUUID(),customer_id:c.id,offer_id:o.id,channel:b.channel,due:b.due,owner:b.owner||demoUser().username,state:'Planned'});demoEvent(c,o,'Task',b.channel,'Planned',b.due)}
  persist();return {planned:pool.length,message:pool.length+' demo tasks scheduled. No messages sent.'};
 }
 if(path.startsWith('/api/reference/')){
  const ref=path.split('/').at(-1).toUpperCase(), c=live.find(x=>x.id===ref),o=c&&demoOffers(c).find(valid);
  demoCheck(c&&o,'Use the sample reference DEMO-001.');
  return {customer_id:c.id,offer_id:o.id,offer_name:o.name,terms:o.terms,catalogue:o.catalogue,reference:ref};
 }
 if(path==='/api/cohorts'&&b){
  demoCheck(b.name&&b.start_date&&b.end_date&&b.start_date<=b.end_date,'Check the cohort date range.');
  const min=b.min_bdt===''?null:Math.round(Number(b.min_bdt)*100),max=b.max_bdt===''?null:Math.round(Number(b.max_bdt)*100);
  demoCheck(min==null||max==null||min<=max,'Check the price range.');
  const co={...b,id:b.id||'R-'+crypto.randomUUID().slice(0,7),min_paid:min,max_paid:max};
  demo.cohorts=demo.cohorts.filter(x=>x.id!==co.id).concat(co);persist();return {message:'Cohort rule saved.'};
 }
 if(path==='/api/offers'&&b){
  demoCheck(b.name&&b.cohort_id&&(!b.starts||!b.ends||b.starts<=b.ends),'Check offer name and date range.');
  demoCheck(b.status!=='Approved'||b.terms&&safeUrl(b.catalogue)&&b.starts&&b.ends,'Approved offers require final terms, dates and an HTTPS catalogue.');
  const o={...b,id:b.id||'O-'+crypto.randomUUID().slice(0,7),priority:+b.priority};
  demo.offers=demo.offers.filter(x=>x.id!==o.id).concat(o);persist();return {message:'Offer saved.'};
 }
 if(path.startsWith('/api/customer/')){
  const c=live.find(x=>x.id===path.split('/')[3]);demoCheck(c,'Customer is outside the CS audience.');
   if(!b)return {customer:demoEnrich(c),sales:salesFor(c.id),evidence:demo.cohorts.map(co=>{let x=matched(c,co);return x?{...x,cohort_id:co.id}:null}).filter(Boolean),activity:demo.activity.filter(x=>x.customer_id===c.id),tasks:demo.tasks.filter(x=>x.customer_id===c.id),coupons:demo.coupons.filter(x=>x.customer_id===c.id),conversions:demo.conversions.filter(x=>x.customer_id===c.id)};
  let message='Saved to this demonstration.';
  if(b.action==='preferences'){
   demoCheck(b.note,'Record the evidence or reason.');Object.assign(c,{permission:b.permission,identity:b.identity,owner:b.owner,channels:b.permission==='Confirmed'?b.channels.join(','):'',evidence:b.note});
   if(suppressed(c))demo.tasks.forEach(t=>{if(t.customer_id===c.id&&t.state==='Planned')t.state='Cancelled'});
   demoEvent(c,null,'Preference','','Updated',b.note);
  }else if(b.action==='note'){demoCheck(b.note,'Enter a note.');demoEvent(c,null,'Note','','Recorded',b.note)}
  else if(b.action==='cancel'){
   const t=demo.tasks.find(x=>x.id===b.task_id&&x.customer_id===c.id&&x.state==='Planned');demoCheck(t,'Task is not planned.');t.state='Cancelled';demoEvent(c,null,'Task','','Cancelled','');
  }else{
   const offer=demoOffers(c).find(o=>o.id===b.offer_id);demoCheck(valid(offer),'Select a current approved offer for this cohort.');
   if(['record','day1','schedule','offerlink'].includes(b.action)){
    demoCheck(c.identity==='Clear'&&!suppressed(c),'Resolve the identity or suppression hold first.');
    demoCheck(c.permission==='Confirmed'&&c.channels.split(',').includes(b.channel),'Confirm permission for this channel.');
    const last=demoTouches(c)[0];
    if(b.action==='day1')demoCheck(offer.journey==='WhatsApp → Day 1 call'&&b.channel==='Call'&&last?.channel==='WhatsApp'&&last.offer_id===offer.id&&last.action==='Promotion'&&addDays(last.date,1)===demoDate,'A next-day call must follow this offer’s WhatsApp contact.');
    else demoCheck(!last||addDays(last.date,16)<=demoDate,'Contact pause is active.');
    if(b.action==='offerlink')return {link:'https://example.com/dx-offer/DEMO-'+c.id.slice(-3),message:'Example only. No link or message was sent.'};
    if(b.action==='schedule'){
     demoCheck(b.due>=demoDate&&b.due<=offer.ends,'Choose a due date within offer validity.');
     demoCheck(!demo.tasks.some(t=>t.customer_id===c.id&&t.state==='Planned'),'Cancel the existing planned task first.');
     demo.tasks.push({id:crypto.randomUUID(),customer_id:c.id,offer_id:offer.id,channel:b.channel,due:b.due,owner:b.owner||demoUser().username,state:'Planned'});demoEvent(c,offer,'Task',b.channel,'Planned',b.due);
     message='Demo task scheduled. No message sent.';
    }else{
     demoEvent(c,offer,b.action==='day1'?'Day 1 call':'Promotion',b.channel,b.result,b.note||'');
     if(['Opted out','Wrong number','Declined'].includes(b.result)){c.permission=b.result;c.channels=''}
     demo.tasks.forEach(t=>{if(t.customer_id===c.id&&t.state==='Planned'){t.state=t.offer_id===offer.id&&t.channel===b.channel&&t.due<=demoDate?'Completed':'Cancelled';if(t.state==='Completed'){t.completed_by=demoUser().username;t.completed_date=demoDate}}});
     message='Demo contact logged. The 15-day pause is active.';
    }
   }else if(b.action==='coupon'){
    demoCheck(c.identity==='Clear'&&!suppressed(c),'Resolve the customer hold first.');
    demoCheck(b.expires>=demoDate&&b.expires<=offer.ends,'Choose an expiry within offer validity.');
    demoCheck(!demo.coupons.some(x=>x.customer_id===c.id&&x.offer_id===offer.id&&x.state==='Issued'&&x.expires>=demoDate),'An unexpired coupon already exists.');
    const code='DX-DEMO-'+crypto.randomUUID().slice(0,8).toUpperCase();demo.coupons.push({code,customer_id:c.id,offer_id:offer.id,expires:b.expires,state:'Issued',store:b.store||''});
    demoEvent(c,offer,'Coupon','','Issued',code);message='Demo coupon issued: '+code;
   }else if(b.action==='conversion'){
    demoCheck(b.invoice&&b.company&&b.store&&b.amount!==''&&Number(b.amount)>=0,'Enter company, store, invoice and amount.');
    demoCheck(!demo.conversions.some(v=>v.company===b.company&&v.invoice===b.invoice),'Invoice already attributed.');
    if(b.code){const cp=demo.coupons.find(x=>x.code===b.code.toUpperCase()&&x.customer_id===c.id&&x.offer_id===offer.id&&x.state==='Issued'&&x.expires>=demoDate&&(!x.store||x.store===b.store));demoCheck(cp,'Coupon is invalid, used, expired or restricted.');cp.state='Redeemed'}
    demo.conversions.push({id:crypto.randomUUID(),customer_id:c.id,offer_id:offer.id,date:demoDate,invoice:b.invoice,company:b.company,store:b.store,amount:Math.round(+b.amount*100),state:'Awaiting reconciliation',logged_by:demoUser().username});
    demoEvent(c,offer,'Conversion','','Logged',b.invoice);message='Demo conversion logged.';
   }else throw new Error('Unknown action.');
  }
  persist();return {message};
 }
 throw new Error('Action unavailable.');
}
async function api(url,b){
 if(DEMO&&!(REVIEW&&url.startsWith('/api/review/'))){if(url.startsWith('/api/ingest')||url.startsWith('/api/contacts'))return demoIngest(url,b);return demoApi(url,b)}
 const r=await fetch(url,b===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});
 let json;try{json=await r.json()}catch{throw new Error('The server response could not be read. Please retry.')}
 if(r.status===401&&!DEMO){drawer.close();S.data=null;loginView('Your session ended. Sign in again.');const e=new Error('Your session ended.');e.status=401;throw e}
 if(!r.ok){const e=new Error(typeof json.detail==='string'?json.detail:'Request failed.');e.status=r.status;throw e}
 return json;
}
const current=()=>S.data.date;
const launchGaps=o=>{
 const gaps=[];
 if(o.status!=='Approved')gaps.push('Commercial approval');
 if(!o.terms)gaps.push('Final terms');
 if(!safeUrl(o.catalogue))gaps.push('Catalogue');
 if(!o.starts||!o.ends)gaps.push('Dates');
 else if(o.starts>current()||o.ends<current())gaps.push(o.ends<current()?'Expired':'Not started');
 return gaps;
};
const readyOffer=o=>launchGaps(o).length===0;
const offerState=o=>o.status==='Approved'&&(o.ends&&o.ends<current()||o.starts&&o.starts>current())?(o.ends<current()?'Expired':'Not started'):o.status;
const emptyFilters=()=>({q:'',cohort:'',company:'',category:'',offer:'',page:1});
const admin=()=>S.data.user.role==='admin';
const lead=()=>['admin','manager'].includes(S.data.user.role);
const writer=()=>!REVIEW&&S.data.user.role!=='viewer';
const roleName=s=>({admin:'Administrator',manager:'CS manager',operator:'CS agent',viewer:'Viewer'}[s]||s);
const visibleNav=()=>NAV.filter(x=>(x[0]!=='performance'||S.data.user.role!=='viewer')&&(x[0]!=='feedback'||REVIEW)&&(x[0]!=='ingest'||writer()||REVIEW)&&(x[0]!=='contacts'||lead()));
const select=(name,values,value='',label='')=>'<select name="'+html(name)+'"'+(label?' aria-label="'+html(label)+'"':'')+'>'+values.map(v=>{const [k,t]=Array.isArray(v)?v:[v,v];return '<option value="'+html(k)+'"'+(String(k)===String(value)?' selected':'')+'>'+html(t)+'</option>'}).join('')+'</select>';
const field=(label,name,value='',type='text',extra='')=>'<label class="field"><span>'+html(label)+'</span><input name="'+html(name)+'" type="'+type+'" value="'+html(value)+'" '+extra+'></label>';
const selField=(label,name,values,value)=>'<label class="field"><span>'+html(label)+'</span>'+select(name,values,value,label)+'</label>';
const ownerField=(label,value='')=>{const opts=(S.data.staff||[]).map(s=>[s.username,s.username+' · '+roleName(s.role)]);return selField(label,'owner',opts,opts.some(x=>x[0]===value)?value:S.data.user.username)};
const textarea=(label,name,val,required=false)=>'<label class="field span2"><span>'+html(label)+'</span><textarea name="'+html(name)+'" '+(required?'required':'')+(name==='message'?' maxlength="2000"':'')+'>'+html(val)+'</textarea></label>';
const btn=(label,data='',type='')=>'<button type="button" class="button '+type+'" '+data+'>'+html(label)+'</button>';
const no=(h,s)=>'<div class="empty"><b>'+html(h)+'</b>'+html(s)+'</div>';
const table=(head,rows,compact=false)=>'<div class="scroll" role="region" aria-label="Scrollable results table" tabindex="0"><table class="data-table '+(compact?'compact':'')+'"><thead><tr>'+head.map(x=>'<th scope="col">'+html(x)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map((v,i)=>'<td data-label="'+html(head[i])+'">'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
function metric(label,value,sub,ic){return '<div class="metric"><div class="metric-label">'+html(label)+'<span class="metric-ico">'+ico(ic)+'</span></div><div class="metric-value num">'+html(value)+'</div><p class="small muted">'+html(sub)+'</p></div>'}
function head(title,sub,right=''){return '<header class="hero"><div><div class="eyebrow">DX Customer 360</div><h1>'+html(title)+'</h1><p class="sub">'+html(sub)+'</p></div>'+right+'</header>'}
const notice=(s)=>'<div class="notice">'+ico('info')+'<span>'+s+'</span></div>';
function render(){
 const user=S.data.user, section=NAV.find(x=>x[0]===S.view);
 const content={overview:overviewView,queue:()=>queueView(false),customers:()=>queueView(true),cohorts:cohortView,campaigns:offerView,activity:activityView,performance:performanceView,feedback:feedbackView,ingest:ingestView,contacts:contactsView,data:dataView}[S.view]();
 const foot=REVIEW?btn('Leave feedback','data-nav="feedback"','small primary'):DEMO?selField('Preview as','demo_role',[['admin','Administrator'],['manager','CS manager'],['operator','CS agent']],demoRole)+btn('Reset sample workspace','data-reset','small'):btn('Change password','data-password','small')+btn('Sign out','data-logout','small');
 root.innerHTML='<div class="shell"><aside class="sidebar"><div class="brand"><span class="mark">DX</span><div><b>Customer 360</b><small>'+(REVIEW?'CEO review':'CS workspace')+'</small></div></div><div class="nav-label">Workspace</div><nav class="nav" aria-label="Workspace">'+visibleNav().map(([k,t,i])=>'<button data-nav="'+k+'" '+(S.view===k?'aria-current="page"':'')+'>'+ico(i)+html(t)+'</button>').join('')+'</nav><div class="sidebar-foot">'+chip(REVIEW?'Protected CEO demo':DEMO?'Private preview':'DX hosted workspace','blue')+'<div class="usercard"><span class="avatar">'+html(user.username.slice(0,2).toUpperCase())+'</span><div><b>'+html(user.username)+'</b><small>'+html(REVIEW?'Executive reviewer':roleName(user.role))+'</small></div></div>'+foot+'</div></aside><main class="main"><div class="topbar"><span class="crumb">'+html(section[1])+'</span><div class="top-meta"><span class="small muted hide-mobile">'+(REVIEW?'Snapshot · ':DEMO?'Demo date · ':'')+shortDate(current())+(DEMO?'':' · Dhaka time')+'</span>'+chip(REVIEW?'CEO review':DEMO?'Preview':'CS workspace',DEMO?'blue':'green')+select('mobile_nav',visibleNav().map(x=>[x[0],x[1]]),S.view,'Navigate workspace').replace('<select ','<select class="mobile-nav" ')+'</div></div><div class="mobile-account">'+foot+'</div><div class="workspace" id="workspace" tabindex="-1">'+(REVIEW?notice('<strong>CEO review.</strong> This is a random sample of 5,000 eligible records. Names, contact details and source identifiers are removed. Dates, products and values are generalized. Snapshot: 11 Nov 2026; activity and results are illustrative, not live sales.'):DEMO?notice('<strong>Review mode.</strong> All names and transactions here are fictional. Tasks, coupons and messages are simulated.'):'')+content+'</div></main></div>';
}
function overviewView(){
 const m=S.data.metrics,max=Math.max(1,...S.data.cohorts.map(x=>x.count));
 return head('CS overview','Follow customer eligibility, campaign readiness and logged results.',btn('Open outreach queue','data-nav="queue"','primary'))+
 '<div class="grid4">'+metric('Eligible customer records',number(m.eligible),'Five-year purchase window','people')+metric('First-purchase wait',REVIEW?'Not sampled':number(m.waiting),REVIEW?'This sample contains eligible buyers only':'Names hidden for 15 days','clock')+metric('Tasks due',number(m.due),'Planned actions to review','calendar')+metric(REVIEW?'Illustrative sale entries':'Sales logged',number(m.conversions),REVIEW?'Demonstration only · no real revenue':money(m.conversion_value)+' · awaiting reconciliation','check')+'</div>'+
 '<div class="grid2"><section class="card pad"><h2>Cohort coverage</h2><p class="sub small">Counts can overlap across purchase-based cohorts.</p>'+S.data.cohorts.map(c=>'<div class="barrow"><span>'+html(c.name)+'</span><b class="num">'+number(c.count)+'</b><progress aria-label="'+html(c.name)+'" max="'+max+'" value="'+Number(c.count)+'"></progress></div>').join('')+'</section><section class="card pad"><h2>How customers enter the queue</h2><div class="rule-card"><span class="rule-n">1</span><div><b>Recent enough to qualify</b><p class="muted small">A retained purchase from '+shortDate(S.data.cutoff)+' through '+shortDate(current())+'.</p></div><span class="rule-n">2</span><div><b>Wait 15 days after first purchase</b><p class="muted small">First recorded purchase on or before '+shortDate(S.data.age_cutoff)+'.</p></div><span class="rule-n">3</span><div><b>Older purchases first</b><p class="muted small">The oldest last purchase appears first. Offer, identity and channel checks govern contact.</p></div></div><p class="section-gap small muted">'+number(m.reviews)+' identity or purchase history reviews · '+number(m.touches)+' logged contacts</p></section></div>';
}
function queueView(directory){
 const q=S.queue||{items:[],total:0,page:1,size:25},m=S.data.metrics,f=S.filters;
 const h=directory?'Eligible customers':'Outreach queue';
 const selected=S.data.offers.find(o=>o.id===f.offer);
 const rows=q.items.map(c=>[
 '<button class="namebutton" data-customer="'+html(c.id)+'">'+html(c.name||'Name unavailable')+'</button><span class="table-sub mono">'+html(c.phone)+'</span>',
 '<span class="table-main">'+html(c.latest_model||'Unknown product')+'</span><span class="table-sub">'+html(c.latest_company)+' · '+html(c.latest_store||'Unknown shop')+'</span>',
 '<span class="nowrap">'+purchaseDate(c.last_date)+'</span><span class="table-sub nowrap">First: '+purchaseDate(c.first_date)+'</span>',
 c.cohort_ids.length?'<div class="flex">'+c.cohort_ids.slice(0,3).map(x=>chip(x,'blue')).join('')+(c.cohort_ids.length>3?chip('+'+(c.cohort_ids.length-3)):'')+'</div>':'<span class="muted small">Unmapped</span>',
 '<span class="table-main small">'+html(c.recommendation)+'</span>'+chip(c.stage,stageColor(c.stage)),
 btn('Open profile','aria-label="Open profile for '+html(c.name||c.id)+'" data-customer="'+html(c.id)+'"','small')]);
 const filters='<form id="queue-filter" class="filterbar"><label class="field search"><span>Find a customer or product</span><input name="q" type="search" placeholder="Search name, phone or product" value="'+html(f.q)+'"></label>'+
 selField('Campaign','offer',[['','All campaigns'],...S.data.offers.map(o=>[o.id,o.name])],f.offer)+selField('Cohort','cohort',[['','All cohorts'],...S.data.cohorts.map(c=>[c.id,c.id+' · '+c.name])],f.cohort)+selField('Business','company',[['','All businesses'],...S.data.companies.map(c=>c.value)],f.company)+selField('Last product','category',[['','All categories'],...CATS.filter(x=>x!=='ANY').map(x=>[x,labelCat(x)])],f.category)+'<button class="button" type="submit">'+ico('filter')+'Apply</button>'+btn('Clear','data-clear')+'</form>';
 return head(h,directory?'This view shows eligible buyers only. New or out-of-window customers remain in the underlying database.':'Find relevant DX offers for existing customers, then plan and record outreach.',btn('View due tasks','data-nav="activity"','primary'))+
 '<div class="grid4">'+metric('Eligible records',number(m.eligible),'Within five years · aged 15+ days','people')+metric('Waiting 15 days',REVIEW?'Not sampled':number(m.waiting),REVIEW?'Eligible-only review sample':'Hidden from CS results','clock')+metric('Review identity',number(m.reviews),'Verify before outreach','check')+metric('Due tasks',number(m.due),'Review and record outcomes','calendar')+'</div>'+
 (selected?notice('<b>Campaign focus: '+html(selected.name)+'.</b> Customers match this campaign’s cohort. '+html(launchGaps(selected).length?'Launch pending: '+launchGaps(selected).join(', ')+'.':'Ready for manual planning.')):'')+'<section class="card"><div class="card-head"><div><h2>Eligible customers</h2><p>'+number(q.total)+' matches · '+shortDate(S.data.cutoff)+' to '+shortDate(current())+'</p></div>'+chip('Oldest last purchase first','blue')+'</div><div class="rule-strip"><span><b>5-year window</b> · retained purchases</span><span><b>15-day wait</b> · first purchase must be on or before '+shortDate(S.data.age_cutoff)+'</span></div>'+filters+
 (rows.length?table(['Customer','Latest product','Purchase dates','Cohorts','Suggested action','Actions'],rows):no('No matching customers','Try a different filter. Customers still in the first-purchase wait are excluded.'))+
 '<div class="pagination"><span>'+number(q.total?((q.page-1)*q.size+1):0)+'–'+number(Math.min(q.page*q.size,q.total))+' of '+number(q.total)+'</span><div class="flex"><button class="button small" data-page="'+(q.page-1)+'" '+(q.page<=1?'disabled':'')+'>Previous</button><button class="button small" data-page="'+(q.page+1)+'" '+(q.page*q.size>=q.total?'disabled':'')+'>Next</button></div></div></section>';
}
function cohortView(){
 return head('Purchase cohorts','Build audiences from recorded products, prices and purchase dates. Customers can match more than one rule.',admin()?btn('New cohort','data-cohort-edit=""','primary'):'')+
 '<div class="cards3">'+S.data.cohorts.map(c=>'<article class="card pad cohort-card"><div class="flex">'+chip(c.id,'blue')+chip(labelCat(c.category))+'</div><h2 class="section-gap">'+html(c.name)+'</h2><p class="muted small">'+html(c.description)+'</p><p class="muted small">'+shortDate(c.start_date)+' → '+(c.end_date==='2099-12-31'?'Ongoing':shortDate(c.end_date))+'</p><div class="statrow"><span class="small muted">Eligible customers</span><b class="num">'+number(c.count)+'</b></div><div class="flex push">'+btn('View audience','data-cohort-open="'+html(c.id)+'"','small primary')+(admin()?btn('Edit rule','data-cohort-edit="'+html(c.id)+'"','small'):'')+'</div></article>').join('')+'</div>';
}
function offerView(){
 const rows=S.data.offers.map(o=>['<span class="table-main">'+html(o.name)+'</span><span class="table-sub">'+html(o.id)+'</span>',chip(o.cohort_id,'blue'),chip(offerState(o),stageColor(offerState(o))),html(o.journey),o.starts&&o.ends?'<span class="nowrap">'+shortDate(o.starts)+'</span><span class="table-sub nowrap">'+shortDate(o.ends)+'</span>':chip('Dates pending','amber'),'<div class="row-actions">'+btn('View offer','aria-label="View offer: '+html(o.name)+'" data-offer-view="'+html(o.id)+'"','small')+(admin()?btn('Configure','aria-label="Configure offer: '+html(o.name)+'" data-offer-edit="'+html(o.id)+'"','small'):'')+'</div>',launchGaps(o).length?html(launchGaps(o).join(' · ')):chip('Ready to plan','green')]);
 return head('Campaigns & offers','Review the offer, target audience and contact journey.','<div class="flex">'+(writer()&&lead()?btn('Plan cohort batch','data-batch','soft'):'')+(admin()?btn('New offer','data-offer-edit=""','primary'):'')+'</div>')+
 notice(REVIEW?'Review the campaign terms and suggested audience. This demo does not send messages or activate offers.':'Approving an offer makes it available for planning. No messages are sent by changing its status.')+'<section class="card campaign-table">'+table(['Offer','Cohort','Status','Journey','Validity','Actions','Launch requirements'],rows)+'</section>';
}
function performanceView(){
 const p=S.performance;if(!p)return head('Performance','Loading the report…');
 const t=p.totals;
 const rows=p.rows.map(x=>['<b>'+html(x.username)+'</b><span class="table-sub">'+html(roleName(x.role))+(x.enabled?'':' · Disabled')+'</span>',number(x.contacts),number(x.customers_contacted),number(x.interested),number(x.tasks_completed),number(x.open_due),number(x.conversions),money(x.value)]);
 const work=p.work.map(a=>[shortDate(dd(a.at)),html(a.actor),html(a.customer_id),html(a.action),html(a.channel||'—'),html(a.result)]);
 return head(lead()?'Team performance':'My performance',REVIEW?'Illustrative staff activity. These are not DX employee results or reconciled sales.':'Track work by the account that performed it. Logged sales await ERP reconciliation.',btn('Download CSV','data-report-download','soft'))+
 '<div class="grid4">'+metric('Contact attempts',number(t.contacts),'Logged promotional activity','send')+metric('Interested',number(t.interested),'Unique per agent','people')+metric('Tasks completed',number(t.tasks_completed),'Credited to the completing account','check')+metric(REVIEW?'Illustrative sale entries':'Sales logged',number(t.conversions),REVIEW?'Demonstration only · no real revenue':money(t.value)+' · not reconciled','pulse')+'</div>'+
 '<section class="card"><form id="performance-filter" class="filterbar">'+field('From','start',p.start,'date','required')+field('Through','end',p.end,'date','required')+'<button class="button" type="submit">Apply dates</button></form>'+table(['Staff account','Attempts','Unique customers','Interested','Completed','Open due','Sales logged','Value logged'],rows)+'</section>'+
 '<section class="card"><div class="card-head"><div><h2>Action log</h2><p>Latest 100 actions in the selected period.</p></div></div>'+(work.length?table(['Date','Actor','Customer ID','Action','Channel','Result'],work):no('No actions in this period','Try another date range.'))+'</section>'+
 (p.account.length?'<section class="card"><div class="card-head"><h2>Account and configuration activity</h2></div>'+table(['Date','Actor','Action','Subject'],p.account.map(a=>[shortDate(dd(a.at)),html(a.actor),html(a.action),html(a.subject||'—')]))+'</section>':'');
}
function feedbackView(){
 return head('Feedback','Leave a review for the DX project team.')+
 '<div class="grid2"><section class="card pad"><h2>Leave feedback</h2><p class="sub small">Share what works and what needs changing. Please leave out customer details.</p><form id="feedback-form" class="section-gap"><div class="form-grid">'+selField('Topic','topic',['Overall review','Outreach queue','TCL campaign','Mobile exchange','Staff performance','Other'],'Overall review')+textarea('Your feedback (maximum 2,000 characters)','message','',true)+'</div><div class="form-foot"><button type="submit" class="button primary">Save feedback</button></div><p class="error" data-error></p></form></section><section class="card pad"><h2>Feedback saved</h2>'+(S.feedback.length?'<ul class="timeline">'+S.feedback.map(f=>'<li><b>'+html(f.topic)+'</b><span class="table-sub">'+shortDate(dd(f.at))+'</span><p class="wrap-any">'+html(f.message)+'</p></li>').join('')+'</ul>':no('No feedback yet','Your feedback will appear here after you save it.'))+'</section></div>';
}
function viewOffer(id){
 const o=S.data.offers.find(x=>x.id===id);if(!o)return;
 const co=S.data.cohorts.find(c=>c.id===o.cohort_id);
 openDrawer(o.name,o.id+' · '+o.status,
 '<section class="card pad">'+notice('<b>Launch status:</b> '+html(launchGaps(o).length?launchGaps(o).join(' · '):'Ready for manual planning'))+'<h2>Offer terms</h2><p class="sub wrap-any">'+html(o.terms||'Final terms are pending.')+'</p><div class="summary-grid section-gap">'+fact('Audience',co?.name||o.cohort_id)+fact('Journey',o.journey)+fact('Validity',o.starts&&o.ends?shortDate(o.starts)+' – '+shortDate(o.ends):'Pending')+'</div>'+
 (o.review_note?'<p class="small muted">'+html(o.review_note)+'</p>':'')+
 (safeUrl(o.catalogue)?'<p class="section-gap"><a class="button" target="_blank" rel="noopener noreferrer" href="'+html(o.catalogue)+'">Open catalogue</a></p>':'')+
 '<div class="section-gap">'+btn('View campaign audience','data-offer-audience="'+html(o.id)+'"','soft')+'</div></section>');
}
function activityView(){
 const a=S.activity||{tasks:[],activity:[],conversions:[]};
 return head('Activity & sales','Track due work, contact history, single-use coupons and attributed invoices.',(REVIEW?'':btn('Find offer reference','data-reference','soft')))+
 '<section class="card"><div class="card-head"><div><h2>Scheduled outreach</h2><p>Actions are handled by the assigned operator.</p></div></div>'+
 (a.tasks.length?table(['Due date','Customer','Offer','Channel','Owner','Status'],a.tasks.map(t=>[shortDate(t.due),'<button class="namebutton" data-customer="'+html(t.customer_id)+'">'+html(t.name)+'</button>',html(t.offer_name),html(t.channel),html(t.owner),chip(t.state,stageColor(t.state))+(writer()&&lead()&&t.state==='Planned'?' '+btn('Reassign','data-task-assign="'+html(t.id)+'"','small'):'')])):no('No scheduled tasks','Plan an action from a customer profile.'))+'</section>'+
 '<div class="grid2"><section class="card pad"><h2>Contact log</h2>'+(a.activity.length?'<ul class="timeline">'+a.activity.slice(0,30).map(t=>'<li><b>'+html(t.name)+'</b><div class="small muted">'+shortDate(t.date)+' · '+html(t.channel||t.action)+' · '+html(t.result)+' · '+html(t.actor||'Unattributed')+'</div></li>').join('')+'</ul>':no('No contacts logged','Recorded outcomes will appear here.'))+'</section><section class="card pad"><h2>Attributed invoices</h2>'+(a.conversions.length?'<ul class="timeline">'+a.conversions.slice(0,30).map(t=>'<li><b>'+html(t.invoice)+' · '+money(t.amount)+'</b><div class="small muted">'+html(t.name)+' · '+html(t.state)+' · '+html(t.logged_by||'Unattributed')+'</div></li>').join('')+'</ul>':no('No attributed invoices','Log a conversion or redeem a coupon from the customer profile.'))+'</section></div>';
}
function dataView(){
 const m=S.data.metrics;
 return head('Data sources','Check the records available for the CS team and the status of connections.')+
 notice('<b>Operational scope:</b> '+(REVIEW?'Historical review sample; source retail data ends 26 Oct 2026 and DXNE ends 24 Oct 2026.':'Batch-import pilot; the last import below is the freshness reference.')+' This CRM is not yet a live ERP feed or a reconciled management P&amp;L.')+'<div class="grid4">'+metric('Customer records',number(m.customers),'Imported identities','people')+metric('Purchase lines',number(m.lines),'Sales and return history','db')+metric('Eligible',number(m.eligible),'Pass both date rules','check')+metric('New-customer wait',REVIEW?'Not sampled':number(m.waiting),REVIEW?'Eligible-only review sample':'Names excluded from CS','clock')+'</div>'+
 '<div class="grid2"><section class="card pad"><h2>Import history</h2><ul class="timeline">'+S.data.imports.map(r=>'<li><b>'+html(r.source)+'</b><div class="small muted">'+shortDate(dd(r.at))+' · '+number(r.rows)+' lines · '+number(r.customers)+' customer rows · '+number(r.exceptions)+' source exceptions</div></li>').join('')+'</ul>'+(S.data.imports.length?'':no('No imports yet','DX IT can load the historical seed or mapped ERP batch.'))+'</section><section class="card pad"><h2>Connections</h2><ul class="timeline"><li><b>Techno Bangla ERP</b><p class="small muted">API documentation and test access are pending. This workspace supports mapped batch imports.</p></li><li><b>SMS and WhatsApp</b><p class="small muted">Live providers are not connected. Plan tasks, prepare messages and record outcomes here.</p></li><li><b>Sales attribution</b><p class="small muted">Record invoices and coupon redemption; confirm against ERP after import.</p></li></ul></section></div>';
}
function openDrawer(title,sub,body){
 if(!drawer.open)drawerFocus=document.activeElement;
 drawer.innerHTML='<div class="drawerhead"><div><h2 id="drawer-title">'+html(title)+'</h2><p class="sub small">'+html(sub)+'</p></div><button class="iconbutton" type="button" aria-label="Close panel" data-close>'+ico('close')+'</button></div><div class="drawerbody">'+body+'</div>';
 if(!drawer.open)drawer.showModal();
 drawer.scrollTop=0;
 for(const form of drawer.querySelectorAll('form'))actionFields(form);
}
const fact=(label,value)=>'<div class="fact"><span>'+html(label)+'</span><b>'+html(value)+'</b></div>';
function detailView(){
 const d=S.detail,c=d.customer,tab=S.detailView;
 const summary='<div class="summary-grid">'+fact('First purchase',purchaseDate(c.first_date))+fact('Last purchase',purchaseDate(c.last_date))+fact(REVIEW?'Sample purchase lines':'Purchase invoices',number(c.purchases))+fact('Contact permission',c.permission)+fact(REVIEW?'Illustrative next contact':'Next contact allowed',c.next_allowed?shortDate(c.next_allowed):'No recent contact')+fact('CS owner',c.owner||'Unassigned')+'</div><div class="flex">'+chip(c.stage,stageColor(c.stage))+c.cohort_ids.map(x=>chip(x,'blue')).join('')+'</div>';
 const tabs='<div class="drawer-tabs" role="group" aria-label="Customer sections">'+[['history','Purchases'],['work','Outreach'],['permissions','Permissions'],['log','Activity'],['sale','Coupons & sales']].map(([k,l])=>'<button class="button small '+(tab===k?'active':'')+'" aria-pressed="'+(tab===k)+'" data-detail="'+k+'">'+l+'</button>').join('')+'</div>';
 let body='';
 if(tab==='history'){
  body='<section class="card"><div class="card-head"><div><h2>Purchase history</h2><p>'+(REVIEW?'Representative purchase lines. Dates and price bands are generalized.':'Latest 150 recorded lines. N indicates an internal check is pending.')+'</p></div></div>'+
  table(['Date','Product / SKU','Invoice','Qty','Line value'],d.sales.map(p=>[purchaseDate(p.date),'<b>'+html(p.model)+'</b><span class="table-sub">'+html(p.sku)+' · '+html(p.kind)+'</span>',html(p.invoice)+ '<span class="table-sub">'+html(p.store)+'</span>',html(p.quantity),purchaseValue(p.amount)]),true)+'</section>'+
  '<section class="card pad"><h2>Why this customer matches</h2>'+(d.evidence.length?'<ul class="timeline">'+d.evidence.map(p=>'<li>'+chip(p.cohort_id,'blue')+' <b>'+html(p.model)+'</b><div class="small muted">'+purchaseDate(p.date)+' · '+purchaseValue(p.amount==null?null:p.amount/Number(p.quantity))+' per unit · '+html(p.invoice)+'</div></li>').join('')+'</ul>':no('No mapped cohort','Create a rule for this purchase category.'))+'</section>';
 }else if(tab==='work'){
  const offers=S.data.offers.filter(o=>c.offer_ids.includes(o.id));const opt=offers.map(o=>[o.id,o.id+' · '+o.name+' ('+o.status+')']);
  body='<section class="card pad"><h2>Plan or record a contact</h2><p class="sub small">A planned task does not send a message. Record the outcome after a contact has actually taken place.</p>'+
  (writer()&&opt.length?'<form id="contact-form" class="section-gap"><div class="form-grid">'+selField('Action','action',[['schedule','Schedule task'],['record','Record contact'],['day1','Record permitted Day 1 call'],['offerlink','Create SMS offer link']],'schedule')+
  selField('Offer','offer_id',opt,(offers.find(o=>o.id===S.filters.offer)||offers.find(o=>readyOffer(o))||offers[0]).id)+selField('Channel','channel',OPTIONS,'SMS')+field('Due date (schedule only)','due',current(),'date')+ownerField('Owner',c.owner)+
  selField('Contact result (record only)','result',['Sent','Seen','Not seen','Interested','Declined','No answer','Opted out','Wrong number'],'Sent')+textarea('Notes','note','')+'</div>'+
  '<div class="form-foot">'+btn('Preview message','data-message')+'<button class="button primary" type="submit" data-action-label>Save task</button></div><p class="error" data-error></p><div id="message-preview"></div></form>':no(REVIEW?'Read-only executive review':'No actionable offer',REVIEW?'Explore purchase history and campaign audiences, then leave feedback. Live contact actions are disabled.':'A matching offer and a write-enabled role are required.'))+'</section>'+
  '<section class="card pad"><h2>Tasks</h2>'+(d.tasks.length?d.tasks.map(t=>'<div class="taskline"><div><b>'+html(t.channel)+' · '+html(t.offer_id)+'</b><p class="small muted">'+shortDate(t.due)+' · '+html(t.owner)+'</p></div><div class="flex">'+chip(t.state,stageColor(t.state))+(writer()&&t.state==='Planned'&&(lead()||t.owner===S.data.user.username)?btn('Cancel','data-task-cancel="'+html(t.id)+'"','small'):'')+'</div></div>').join(''):no('No planned tasks','Use the form above to schedule work.'))+'</section>';
 }else if(tab==='permissions'){
  body='<section class="card pad"><h2>Identity and channel permissions</h2><p class="sub small">'+html(c.review_note||'Check source history before changing contact permissions.')+'</p><p class="sub small">'+html(c.evidence||'No evidence recorded.')+'</p>'+
 (writer()?'<form id="preferences-form" class="section-gap"><div class="form-grid">'+selField('Customer status','permission',['Unknown','Confirmed','Opted out','Wrong number','Declined'],c.permission)+selField('Identity / history','identity',['Clear','Review'],c.identity)+(lead()?selField('CS owner','owner',[['','Unassigned'],...(S.data.staff||[]).map(x=>x.username)],c.owner):'')+
  '<div class="field span2"><span>Permitted channels</span><div class="checkrow">'+OPTIONS.map(o=>'<label><input name="channels" type="checkbox" value="'+o+'" '+(c.channels.split(',').includes(o)?'checked':'')+'>'+o+'</label>').join('')+'</div></div>'+textarea('Evidence or reason','note','',true)+'</div><div class="form-foot"><button class="button primary" type="submit">Save preferences</button></div><p class="error" data-error></p></form>':'')+'</section>';
 }else if(tab==='log'){
  body='<section class="card pad"><h2>Customer activity</h2>'+(d.activity.length?'<ul class="timeline">'+d.activity.map(a=>'<li><b>'+html(a.action)+' · '+html(a.result)+'</b><div class="small muted">'+shortDate(a.date)+' · '+html(a.channel||a.actor)+'</div><div class="small wrap-any">'+html(a.note)+'</div></li>').join('')+'</ul>':no('No activity yet','Contacts, changes and notes will be recorded here.'))+
  (writer()?'<form id="note-form" class="section-gap">'+textarea('Add note','note','',true)+'<div class="form-foot"><button class="button primary" type="submit">Add note</button></div><p class="error" data-error></p></form>':'')+'</section>';
 }else{
  const opts=S.data.offers.filter(o=>c.offer_ids.includes(o.id)).map(o=>[o.id,o.id+' · '+o.name+' ('+o.status+')']);
  body='<section class="card pad"><h2>Coupons and attributed sales</h2><p class="sub small">Issue a coupon for a current approved offer, or log an actual invoice for reconciliation.</p>'+
  (writer()&&opts.length?'<form id="sale-form" class="section-gap"><div class="form-grid">'+selField('Action','action',[['coupon','Issue coupon'],['conversion','Record conversion / redeem coupon']],'coupon')+selField('Offer','offer_id',opts,opts.some(o=>o[0]===S.filters.offer)?S.filters.offer:opts[0][0])+field('Coupon expiry','expires',current(),'date')+field('Store / restriction','store',c.latest_store)+field('Company (conversion)','company',c.latest_company)+field('Invoice (conversion)','invoice')+field('Paid BDT (conversion)','amount','','number','min="0" step="0.01"')+field('Coupon code (optional on conversion)','code')+'</div><div class="form-foot"><button class="button primary" type="submit" data-action-label>Save task</button></div><p class="error" data-error></p></form>':'')+
  '<ul class="timeline section-gap">'+d.coupons.map(x=>'<li><b class="mono">'+html(x.code)+'</b> '+chip(x.state,stageColor(x.state))+'<div class="small muted">Expires '+shortDate(x.expires)+(x.store?' · '+html(x.store):'')+'</div></li>').join('')+
  d.conversions.map(x=>'<li><b>'+html(x.invoice)+' · '+money(x.amount)+'</b><div class="small muted">'+html(x.state)+' · '+shortDate(x.date)+'</div></li>').join('')+'</ul></section>';
 }
 openDrawer(c.name||'Customer profile',c.id+' · '+c.phone,summary+tabs+(S.filters.offer?notice('<b>Selected campaign:</b> '+html(S.data.offers.find(o=>o.id===S.filters.offer)?.name||S.filters.offer)):'')+body);
}
function editCohort(id){
 let c=S.data.cohorts.find(x=>x.id===id)||{id:'',name:'',category:'ANY',start_date:S.data.cutoff,end_date:'2099-12-31',min_paid:null,max_paid:null,description:''};
 openDrawer(id?'Edit cohort rule':'New cohort','Match any retained purchase in this range. Audience age checks still apply.',
 '<form id="cohort-form" class="card pad"><input type="hidden" name="id" value="'+html(c.id)+'"><div class="form-grid">'+field('Name','name',c.name,'text','required')+selField('Product category','category',CATS.map(x=>[x,labelCat(x)]),c.category)+field('Purchase from','start_date',c.start_date,'date','required')+field('Purchase through','end_date',c.end_date,'date','required')+field('Minimum paid per unit (BDT)','min_bdt',c.min_paid==null?'':c.min_paid/100,'number','min="0" step="0.01"')+field('Maximum paid per unit (BDT)','max_bdt',c.max_paid==null?'':c.max_paid/100,'number','min="0" step="0.01"')+textarea('Description','description',c.description)+'</div><div class="form-foot"><button class="button primary" type="submit">Save rule</button></div><p class="error" data-error></p></form>');
}
function editOffer(id){
 const o=S.data.offers.find(x=>x.id===id)||{id:'',cohort_id:S.data.cohorts[0]?.id,name:'',status:'Draft',journey:'SMS → WhatsApp',starts:current(),ends:'',catalogue:'',terms:'',priority:100};
 openDrawer(id?'Configure offer':'New offer','Add final terms and catalogue before setting an offer to Approved.',
 '<form id="offer-form" class="card pad"><input type="hidden" name="id" value="'+html(o.id)+'"><div class="form-grid">'+field('Offer title','name',o.name,'text','required')+selField('Target cohort','cohort_id',S.data.cohorts.map(c=>[c.id,c.id+' · '+c.name]),o.cohort_id)+selField('Status','status',['Draft','Approved','Paused'],o.status)+selField('Journey','journey',['SMS → WhatsApp','WhatsApp → Day 1 call','Manual outreach'],o.journey)+field('Starts','starts',o.starts,'date')+field('Ends','ends',o.ends,'date')+field('Catalogue HTTPS URL','catalogue',o.catalogue,'url')+field('Priority (lower first)','priority',o.priority,'number','min="0" max="10000"')+textarea('Final terms','terms',o.terms)+'</div><div class="form-foot"><button class="button primary" type="submit">Save offer</button></div><p class="error" data-error></p></form>');
}
function planBatch(){
 const opts=S.data.offers.filter(readyOffer).map(o=>[o.id,o.id+' · '+o.name]);
 openDrawer('Plan cohort batch','Queue a limited group of eligible customers, oldest purchases first. No messages are sent.',
 opts.length?'<form id="batch-form" class="card pad"><div class="form-grid">'+selField('Approved offer','offer_id',opts,opts[0][0])+selField('Channel','channel',OPTIONS,'SMS')+field('Due date','due',current(),'date','required')+field('Maximum customers','limit',25,'number','required min="1" max="500"')+ownerField('CS owner',S.data.user.username)+'</div><div class="form-foot"><button type="submit" class="button primary">Schedule batch</button></div><p class="error" data-error></p></form>':no('No approved offers','Configure final terms, catalogue and validity in Campaigns.'));
}
function passwordForm(){
 openDrawer('Change password','Changing your password signs out all current sessions.',
 '<form id="password-form" class="card pad"><div class="form-grid">'+field('Current password','current','','password','required autocomplete="current-password"')+field('New password','new','','password','required minlength="15" maxlength="500" autocomplete="new-password"')+field('Confirm new password','confirm','','password','required minlength="15" maxlength="500" autocomplete="new-password"')+'</div><div class="form-foot"><button type="submit" class="button primary">Change password</button></div><p class="error" data-error></p></form>');
}
function assignForm(id){
 const t=S.activity?.tasks.find(x=>x.id===id);if(!t)return;
 openDrawer('Reassign planned task',t.channel+' · '+t.offer_name,
 '<form id="assign-form" class="card pad"><input type="hidden" name="id" value="'+html(t.id)+'">'+ownerField('Assigned staff account',t.owner)+'<div class="form-foot"><button type="submit" class="button primary">Save assignment</button></div><p class="error" data-error></p></form>');
}
function downloadReport(){
 const p=S.performance;if(!p)return;
 const safe=v=>{let s=String(v??'');if(/^[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
 const rows=[['From','Through','Staff account','Role','Attempts','Unique customers','Interested','Completed','Open due','Sales logged','BDT logged'],...p.rows.map(r=>[p.start,p.end,r.username,roleName(r.role),r.contacts,r.customers_contacted,r.interested,r.tasks_completed,r.open_due,r.conversions,r.value/100])];
 const url=URL.createObjectURL(new Blob([rows.map(r=>r.map(safe).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
 const a=document.createElement('a');a.href=url;a.download='DX_CS_Performance_'+p.end+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function referenceForm(){
 openDrawer('Find offer reference','Match the WhatsApp reference to an approved offer. Verify the sender before discussing purchase history.',
 '<form id="reference-form" class="card pad">'+field('Offer reference','reference',DEMO?'DEMO-001':'','text','required maxlength="40"')+'<div class="form-foot"><button class="button primary" type="submit">Find offer</button></div><p class="error" data-error></p><div id="reference-result"></div></form>');
}
function toast(s){
 const t=document.querySelector('#toast');t.textContent=s;clearTimeout(toast.timer);toast.timer=setTimeout(()=>{t.textContent=''},4500);
}
async function loadView(view=S.view){
 const token=++viewRequest;S.view=view;
 if(!S.data)S.data=await api('/api/overview');
 if(token!==viewRequest)return;
 if(view==='queue'||view==='customers')S.queue=await api('/api/queue?'+new URLSearchParams(S.filters));
 if(view==='activity')S.activity=await api('/api/activity');
 if(view==='performance')S.performance=await api('/api/performance?'+new URLSearchParams(S.range));
 if(view==='ingest')I.history=REVIEW?[]:(await api('/api/ingest')).items;
 if(view==='contacts')I.register=REVIEW?{items:demo.customers.filter(c=>!I.q||c.name.toLowerCase().includes(I.q.toLowerCase())).slice((I.page-1)*25,I.page*25).map(c=>({...c,audience:eligible(c)?'Eligible':'Waiting / outside window'})),total:demo.customers.length,page:I.page,size:25}:await api('/api/contacts?'+new URLSearchParams({q:I.q,page:I.page}));
 if(view==='feedback')S.feedback=(await api('/api/review/feedback')).items;
 if(token!==viewRequest)return;
 render();
 window.scrollTo({top:0,behavior:'instant'});
 root.querySelector('h1')?.setAttribute('tabindex','-1');
 root.querySelector('h1')?.focus({preventScroll:true});
}
async function reload(){S.data=await api('/api/overview');await loadView()}
async function openCustomer(id){S.detail=await api('/api/customer/'+encodeURIComponent(id));S.detailView='history';detailView()}
function loginView(message=''){
 root.innerHTML='<main class="login-wrap"><form class="card login" id="login-form"><div class="brand"><span class="mark">DX</span><div><b>Customer 360</b><small>CS workspace</small></div></div><h1>Sign in</h1><p class="sub small">Use the staff account provided by DX IT.</p>'+field('Username','username','','text','required autocomplete="username"')+field('Password','password','','password','required autocomplete="current-password"')+'<button class="button primary" type="submit">Sign in</button><p class="error" data-error>'+html(message)+'</p></form></main>';
}
function actionFields(form){
 if(!form||!['contact-form','sale-form'].includes(form.id))return;
 const action=form.elements.action.value;
 const visible={schedule:['offer_id','channel','due','owner','note'],record:['offer_id','channel','result','note'],day1:['offer_id','channel','result','note'],offerlink:['offer_id','note'],coupon:['offer_id','expires','store'],conversion:['offer_id','store','company','invoice','amount','code']}[action]||[];
 for(const input of form.querySelectorAll('input,select,textarea')){
  if(input.name==='action')continue;
  const shown=visible.includes(input.name);input.disabled=!shown;input.closest('.field')?.classList.toggle('hide',!shown);
 }
 if(action==='day1'){form.elements.channel.value='Call';form.elements.channel.disabled=true}
 const submit=form.querySelector('[data-action-label]');
 if(submit)submit.textContent=({schedule:'Save task',record:'Log contact',day1:'Log next-day call',offerlink:'Create offer link',coupon:'Issue coupon',conversion:'Log sale / redeem coupon'})[action];
}
function messagePreview(form,link=''){
 const b=Object.fromEntries(new FormData(form)),o=S.data.offers.find(x=>x.id===b.offer_id);
 if(!o)return;
 const channel=b.channel||'SMS';
 const s=channel==='SMS'?'DX: You have a DX offer to review. '+(link||'[Unique offer link]')+' Use the link to start a WhatsApp conversation.':channel==='Call'?'Hello, this is DX. I’m calling to check whether you saw our offer. Can I help with any questions?':'Hello, this is DX. '+o.name+'. '+(o.terms||'[Offer terms pending]')+' Catalogue: '+(o.catalogue||'[Catalogue pending]');
 form.querySelector('#message-preview').innerHTML='<div class="msg-preview section-gap">'+html(s)+'</div><p class="small muted section-gap">'+(link?'Copy this draft only through the approved contact process.':DEMO?'Sample preview. No message was sent.':'Draft preview. Verify the terms and contact permission before using it.')+'</p>';
}
drawer.addEventListener('close',()=>{if(drawerFocus?.isConnected)drawerFocus.focus({preventScroll:true})});
document.addEventListener('click',async e=>{
 const b=e.target.closest('button');if(!b||b.disabled)return;const x=b.dataset;
 try{
  if(await importClick(x))return;
  if(x.close!==undefined){drawer.close();return}
  if(x.nav){if(drawer.open)drawer.close();await loadView(x.nav);return}
  if(x.customer){await openCustomer(x.customer);return}
  if(x.detail){S.detailView=x.detail;detailView();return}
  if(x.page){S.filters.page=+x.page;await loadView();return}
  if(x.clear!==undefined){S.filters={q:'',cohort:'',company:'',category:'',offer:'',page:1};await loadView();return}
  if(x.cohortOpen){if(drawer.open)drawer.close();S.filters={...emptyFilters(),cohort:x.cohortOpen};await loadView('queue');return}
  if(x.offerAudience){if(drawer.open)drawer.close();S.filters={...emptyFilters(),offer:x.offerAudience};await loadView('queue');return}
  if(x.offerView){viewOffer(x.offerView);return}
  if(x.cohortEdit!==undefined){editCohort(x.cohortEdit);return}
  if(x.offerEdit!==undefined){editOffer(x.offerEdit);return}
  if(x.batch!==undefined){planBatch();return}
  if(x.reference!==undefined){referenceForm();return}
  if(x.password!==undefined){passwordForm();return}
  if(x.reportDownload!==undefined){downloadReport();return}
  if(x.taskAssign){assignForm(x.taskAssign);return}
  if(x.message!==undefined){messagePreview(b.closest('form'));return}
  if(x.taskCancel){const cid=S.detail.customer.id;await api('/api/customer/'+encodeURIComponent(cid)+'/action',{action:'cancel',task_id:x.taskCancel});await reload();S.detail=await api('/api/customer/'+encodeURIComponent(cid));detailView();toast('Task cancelled.');return}
  if(x.reset!==undefined){demo=demoSeed();persist();importDemoState={batches:[],receipts:{}};importDemoSave();Object.assign(I,{history:[],batch:null,file:null,inspect:null,register:null,q:'',page:1});S.filters={q:'',cohort:'',company:'',category:'',offer:'',page:1};await reload();toast('Sample workspace reset.');return}
  if(x.logout!==undefined){await api('/api/logout',{});S.data=null;loginView()}
 }catch(err){toast(err.message)}
});
document.addEventListener('change',e=>{
 if(e.target.name==='action')actionFields(e.target.form);
 if(e.target.name==='mobile_nav')loadView(e.target.value).catch(err=>toast(err.message));
 if(e.target.name==='demo_role'&&!REVIEW){demoRole=e.target.value;reload().catch(err=>toast(err.message))}
});
document.addEventListener('submit',async e=>{
 const f=e.target;e.preventDefault();const body=Object.fromEntries(new FormData(f));const err=f.querySelector('[data-error]');const submit=f.querySelector('button[type=submit]');
 if(err)err.textContent='';if(submit)submit.disabled=true;
 try{
  if(await importSubmit(f,body))return;
  if(f.id==='login-form'){await api('/api/login',body);await reload();return}
  if(f.id==='queue-filter'){S.filters={...body,page:1};await loadView();return}
  if(f.id==='performance-filter'){S.range=body;await loadView();return}
  if(f.id==='feedback-form'){await api('/api/review/feedback',body);await loadView();toast('Feedback saved.');return}
  if(f.id==='password-form'){if(body.new!==body.confirm)throw new Error('The new passwords do not match.');const x=await api('/api/password',body);drawer.close();S.data=null;loginView(x.message);return}
  if(f.id==='assign-form'){const x=await api('/api/task/'+encodeURIComponent(body.id)+'/assign',{owner:body.owner});drawer.close();await reload();toast(x.message);return}
  if(f.id==='cohort-form'||f.id==='offer-form'){const res=await api(f.id==='cohort-form'?'/api/cohorts':'/api/offers',body);drawer.close();await reload();toast(res.message||'Saved.');return}
  if(f.id==='batch-form'){const res=await api('/api/plan-batch',body);drawer.close();await reload();toast(res.message);return}
  if(f.id==='reference-form'){const res=await api('/api/reference/'+encodeURIComponent(body.reference.trim()));f.querySelector('#reference-result').innerHTML='<div class="msg-preview section-gap"><b>'+html(res.offer_name)+'</b><p>'+html(res.terms)+'</p><p class="wrap-any">'+html(res.catalogue)+'</p></div><div class="section-gap">'+btn('Open customer','data-customer="'+html(res.customer_id)+'"','small')+'</div>';return}
  if(f.id==='preferences-form'){body.action='preferences';body.channels=new FormData(f).getAll('channels')}
  if(f.id==='note-form')body.action='note';
  if(['preferences-form','note-form','contact-form','sale-form'].includes(f.id)){
   const cid=S.detail.customer.id;
   if(body.action==='offerlink')body.channel='SMS';
   if(body.action==='day1')body.channel='Call';
   const res=await api('/api/customer/'+encodeURIComponent(cid)+'/action',body);
   if(res.link){messagePreview(f,res.link);toast(res.message);return}
   await reload();S.detail=await api('/api/customer/'+encodeURIComponent(cid));detailView();toast(res.message||'Saved.');
  }
 }catch(x){if(err)err.textContent=x.message;else toast(x.message)}
 finally{if(submit)submit.disabled=false}
});
const IMPORT_CONTACT_FIELDS=['name','phone','address','location','dob','gender','permission','channels','evidence','source'];
const IMPORT_PURCHASE_FIELDS=['line_id','invoice','company','store','date','sku','category','model','quantity','paid_bdt','status'];
const IMPORT_REQUIRED={contacts:['name','phone'],purchases:['name','phone','line_id','invoice','company','store','date','sku','category','model','quantity']};
const IMPORT_LABELS={name:'Full name',phone:'Mobile number',address:'Present address',location:'City / district',dob:'Date of birth',gender:'Gender',permission:'Contact permission',channels:'Permitted channels',evidence:'Consent evidence / reference',source:'Source',line_id:'Stable sale-line ID',invoice:'Invoice number',company:'Business / SBU',store:'Shop / outlet',date:'Purchase date',sku:'SKU / product code',category:'Product category',model:'Product / model',quantity:'Quantity',paid_bdt:'Line sales value (BDT)',status:'Sale status'};
const IMPORT_ALIASES={name:['name','full name','customer name','customer'],phone:['phone','mobile','mobile number','mobile no','phone number','contact number'],address:['address','present address','customer address'],location:['location','city','district'],dob:['dob','date of birth','birthday'],gender:['gender','sex'],permission:['permission','consent','contact permission'],channels:['channels','permitted channels'],evidence:['evidence','consent evidence','consent reference'],source:['source','lead source'],line_id:['line_id','line id','sales line id','transaction line id'],invoice:['invoice','invoice number','invoice no'],company:['company','business','sbu'],store:['store','shop','shop id','outlet'],date:['date','sale date','sales date','purchase date'],sku:['sku','sku code','product code'],category:['category','product category'],model:['model','product model','product name','product'],quantity:['quantity','qty','units'],paid_bdt:['paid_bdt','paid bdt','line amount','sales value','sales amount'],status:['status','completed','checked']};
const I={history:[],batch:null,file:null,inspect:null,register:null,q:'',page:1};
const importKey=s=>String(s).toLowerCase().replace(/[^a-z0-9]/g,'');
const importPhone=s=>{let n=String(s||'').replace(/[^0-9]/g,'');if(n.startsWith('00880'))n=n.slice(2);if(/^01\d{9}$/.test(n))n='88'+n;if(/^1\d{9}$/.test(n))n='880'+n;return /^8801[3-9]\d{8}$/.test(n)?'+'+n:''};
const importState=s=>chip(s,({Ready:'green',Imported:'green',Updated:'green',Committed:'green',Review:'amber',Invalid:'red',Duplicate:'blue',Skipped:'blue',Cancelled:'blue',Staged:'amber'})[s]||'');
function csvRows(text){
 text=text.replace(/^\uFEFF/,'');const delim=text.split(/\r?\n/,1)[0].includes('\t')?'\t':',';let rows=[],row=[],value='',quoted=false;
 for(let i=0;i<text.length;i++){const c=text[i];if(quoted){if(c==='"'&&text[i+1]==='"'){value+='"';i++}else if(c==='"')quoted=false;else value+=c}
 else if(c==='"'){if(value)throw Error('Unexpected quote in CSV.');quoted=true}else if(c===delim){row.push(value);value=''}else if(c==='\r'||c==='\n'){if(c==='\r'&&text[i+1]==='\n')i++;row.push(value);rows.push(row);row=[];value=''}else value+=c;
 if(rows.length>5001)throw Error('Upload no more than 5,000 data rows.');}
 if(quoted)throw Error('The CSV has an unclosed quoted value.');if(value||row.length){row.push(value);rows.push(row)}return rows;
}
async function xlsxRows(bytes){
 const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength),decoder=new TextDecoder();let end=-1;
 for(let i=bytes.length-22;i>=Math.max(0,bytes.length-65557);i--)if(v.getUint32(i,true)===0x06054b50){end=i;break}
 if(end<0)throw Error('The XLSX archive is invalid.');const count=v.getUint16(end+10,true),files=new Map();let pos=v.getUint32(end+16,true),total=0;
 if(count>500)throw Error('The workbook contains too many entries.');
 for(let i=0;i<count;i++){if(pos+46>bytes.length||v.getUint32(pos,true)!==0x02014b50)throw Error('The workbook archive is invalid.');const n=v.getUint16(pos+28,true),extra=v.getUint16(pos+30,true),comment=v.getUint16(pos+32,true),size=v.getUint32(pos+24,true);total+=size;if(total>40*1024*1024)throw Error('Workbook expansion exceeds 40 MB.');const name=decoder.decode(bytes.slice(pos+46,pos+46+n));files.set(name,{method:v.getUint16(pos+10,true),compressed:v.getUint32(pos+20,true),size,offset:v.getUint32(pos+42,true)});pos+=46+n+extra+comment;}
 if([...files.keys()].some(k=>k.includes('vbaProject')||k.includes('externalLinks/')))throw Error('Upload a workbook without macros or external links.');
 async function xml(name){const f=files.get(name);if(!f)return null;const p=f.offset;if(p+30>bytes.length||v.getUint32(p,true)!==0x04034b50)throw Error('Invalid worksheet entry.');const start=p+30+v.getUint16(p+26,true)+v.getUint16(p+28,true);let part=bytes.slice(start,start+f.compressed);if(f.method===8){const reader=new Blob([part]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();let parts=[],n=0;for(;;){const x=await reader.read();if(x.done)break;n+=x.value.length;if(n>f.size||n>40*1024*1024){await reader.cancel();throw Error('Workbook expansion exceeds its limit.')}parts.push(x.value)}part=new Uint8Array(n);let o=0;for(const a of parts){part.set(a,o);o+=a.length}}else if(f.method!==0)throw Error('Unsupported workbook compression.');const text=decoder.decode(part);if(/<!DOCTYPE|<!ENTITY/i.test(text))throw Error('Unsupported XML declarations.');const doc=new DOMParser().parseFromString(text,'application/xml');if(doc.getElementsByTagName('parsererror').length)throw Error('Invalid workbook XML.');return doc;}
 const book=await xml('xl/workbook.xml'),rels=await xml('xl/_rels/workbook.xml.rels');if(!book||!rels)throw Error('Workbook metadata is missing.');const sheet=[...book.getElementsByTagName('sheet')].find(x=>!['hidden','veryHidden'].includes(x.getAttribute('state')));if(!sheet)throw Error('No visible sheet.');const rid=sheet.getAttribute('r:id'),target=[...rels.getElementsByTagName('Relationship')].find(x=>x.getAttribute('Id')===rid)?.getAttribute('Target');if(!target)throw Error('Sheet reference is missing.');let path=target.startsWith('/')?target.slice(1):'xl/'+target;path=path.replace(/\/\.\//g,'/');if(path.includes('..'))throw Error('Unsupported worksheet path.');
 const shared=await xml('xl/sharedStrings.xml'),strings=shared?[...shared.getElementsByTagName('si')].map(x=>[...x.getElementsByTagName('t')].map(t=>t.textContent).join('')):[];
 const doc=await xml(path);if(!doc)throw Error('Worksheet data is missing.');const output=[];
 for(const r of doc.getElementsByTagName('row')){const row=[];for(const c of r.getElementsByTagName('c')){if(c.getElementsByTagName('f').length)throw Error('Paste formulas as values before uploading.');const ref=c.getAttribute('r')||'',col=ref.replace(/[0-9]/g,'');let n=0;for(const ch of col)n=n*26+ch.charCodeAt(0)-64;if(n<1||n>80)throw Error('Use at most 80 columns.');const raw=c.getElementsByTagName('v')[0]?.textContent||'';row[n-1]=c.getAttribute('t')==='s'?(strings[Number(raw)]||''):c.getAttribute('t')==='inlineStr'?[...c.getElementsByTagName('t')].map(t=>t.textContent).join(''):raw;}output.push(Array.from({length:row.length},(_,i)=>row[i]||''));if(output.length>5001)throw Error('Upload at most 5,000 data rows.');}return output;
}
async function importFileData(b){
 if(b.manual)return {headers:IMPORT_CONTACT_FIELDS,values:[IMPORT_CONTACT_FIELDS.map(f=>String(b.manual[f]||''))],filename:'Manual contact'};
 const raw=Uint8Array.from(atob(b.content),c=>c.charCodeAt(0));if(!raw.length||raw.length>4*1024*1024)throw Error('Upload a file no larger than 4 MB.');
 const all=b.filename.toLowerCase().endsWith('.xlsx')?await xlsxRows(raw):csvRows(new TextDecoder('utf-8',{fatal:true}).decode(raw));if(!all.length)throw Error('Empty file.');const headers=all[0].map(x=>String(x).trim());while(headers.length&&!headers.at(-1))headers.pop();if(!headers.length||headers.length>80||headers.some(x=>!x)||new Set(headers).size!==headers.length)throw Error('Use unique non-empty headers in the first row.');const values=all.slice(1).filter(r=>r.some(x=>String(x).trim()));if(!values.length)throw Error('The file has no data rows.');if(values.some(r=>r.slice(headers.length).some(x=>String(x).trim())))throw Error('A row has more values than the header.');return {headers,values,filename:b.filename};
}
function importMapped(headers,kind){return Object.fromEntries((kind==='contacts'?IMPORT_CONTACT_FIELDS:[...IMPORT_CONTACT_FIELDS,...IMPORT_PURCHASE_FIELDS]).map(f=>[f,headers.find(h=>IMPORT_ALIASES[f].some(a=>importKey(a)===importKey(h)))||'']))}
function importNormalize(c,kind){
 c=Object.fromEntries(Object.entries(c).map(([k,v])=>[k,String(v??'').trim()]));c.phone=importPhone(c.phone);
 if(!c.name||c.name.length>180)throw Error('Enter a full name of up to 180 characters.');if(!c.phone)throw Error('Enter a valid Bangladesh mobile number.');
 for(const f of ['dob','date'])if(c[f]&&/^\d{4,5}(\.\d+)?$/.test(c[f]))c[f]=new Date(Date.UTC(1899,11,30)+Number(c[f])*86400000).toISOString().slice(0,10);
 const dateOk=x=>/^\d{4}-\d{2}-\d{2}$/.test(x)&&!isNaN(Date.parse(x))&&new Date(x).toISOString().slice(0,10)===x;
 if(c.dob&&(!dateOk(c.dob)||c.dob>current()||c.dob<'1900-01-01'))throw Error('DOB must be a valid past date in YYYY-MM-DD.');
 c.gender=c.gender||'Unknown';if(!['Unknown','Female','Male','Other'].includes(c.gender))throw Error('Use Female, Male, Other or Unknown.');
 c.permission=({yes:'Confirmed',y:'Confirmed',no:'Unknown',n:'Unknown'})[(c.permission||'').toLowerCase()]||c.permission||'Unknown';
 if(!['Unknown','Confirmed','Opted out','Wrong number','Declined'].includes(c.permission))throw Error('Contact permission is not recognized.');
 if(c.permission==='Confirmed'&&!c.evidence)throw Error('Reference the existing consent evidence.');const ch=(c.channels||'').split(/[,;|]/).map(x=>x.trim()).filter(Boolean);if(ch.some(x=>!OPTIONS.some(o=>o.toLowerCase()===x.toLowerCase())))throw Error('Use SMS, WhatsApp, Call or Email.');c.channels=c.permission==='Confirmed'?[...new Set(ch.map(x=>OPTIONS.find(o=>o.toLowerCase()===x.toLowerCase())))].sort().join(','):'';
 if(kind==='purchases'){if(IMPORT_REQUIRED.purchases.some(f=>!c[f]))throw Error('Complete the required purchase fields.');if(!dateOk(c.date)||c.date>current()||c.date<'1900-01-01')throw Error('Use a valid purchase date on or before the demo date.');c.category=c.category.toUpperCase().replaceAll(' ','_');if(!CATS.includes(c.category)||c.category==='ANY')throw Error('Use a supported product category.');if(!Number.isFinite(+c.quantity)||+c.quantity<=0||+c.quantity>1e6)throw Error('Enter a positive quantity no greater than 1,000,000.');c.status=c.status||'Completed';if(!['Y','N','Completed'].includes(c.status))throw Error('Import completed sales only.');c.amount=c.paid_bdt?Math.round(Number(c.paid_bdt.replaceAll(',',''))*100):null;if(c.amount!==null&&(!Number.isFinite(c.amount)||c.amount<0||c.amount>1e14))throw Error('Enter a non-negative line sales value.');}
 return c;
}
let importDemoState;
function importDemoStore(){if(!importDemoState){try{importDemoState=JSON.parse(localStorage.getItem('dx-import-preview-v1'))}catch{}importDemoState??={batches:[],receipts:{}}}return importDemoState}
function importDemoSave(){if(!REVIEW)localStorage.setItem('dx-import-preview-v1',JSON.stringify(importDemoState))}
function importDemoDetail(batch,page=1){const rows=batch.items,counts={};for(const r of rows)counts[r.state]=(counts[r.state]||0)+1;const {items,...meta}=batch;return {batch:meta,items:rows.slice((page-1)*50,page*50).map(r=>({...r,existing_customer:lead()?demo.customers.find(c=>c.id===r.customer_id):null})),counts,total:rows.length,page,size:50,can_review:lead()}}
async function demoIngest(url,b){
 if(REVIEW)throw Error('Import changes are disabled in the CEO review.');const state=importDemoStore(),[path,query]=url.split('?'),params=new URLSearchParams(query),me=demoUser();
 if(path==='/api/contacts'){demoCheck(lead(),'The full contact register is for managers.');const q=(params.get('q')||'').toLowerCase(),page=+params.get('page')||1,items=demo.customers.filter(c=>!q||[c.name,c.phone,c.id].some(x=>String(x).toLowerCase().includes(q))).sort((a,b)=>a.name.localeCompare(b.name));return {items:items.slice((page-1)*25,page*25).map(c=>({...c,audience:eligible(c)?'Eligible':c.last_date?'Waiting / outside window':'No qualifying purchase'})),total:items.length,page,size:25}}
 if(path==='/api/ingest')return {items:state.batches.filter(x=>lead()||x.created_by===me.username).map(({items,...meta})=>meta).reverse()};
 if(path==='/api/ingest/inspect'||path==='/api/ingest/preview'){
  const {headers,values,filename}=await importFileData(b),fields=b.kind==='contacts'?IMPORT_CONTACT_FIELDS:[...IMPORT_CONTACT_FIELDS,...IMPORT_PURCHASE_FIELDS],mapping=b.mapping||importMapped(headers,b.kind);
  if(path.endsWith('/inspect'))return {headers,sample:values.slice(0,5),rows:values.length,mapping,fields,required:IMPORT_REQUIRED[b.kind],filename};
  demoCheck(IMPORT_REQUIRED[b.kind].every(f=>mapping[f]&&headers.includes(mapping[f])),'Map all required columns.');const seen=new Map(),lines=new Set();
  const items=values.map((r,i)=>{const raw=Object.fromEntries(fields.map(f=>[f,mapping[f]?r[headers.indexOf(mapping[f])]||'':'']));let c=raw,s='Ready',reason='Create new contact.',cid='';try{c=importNormalize(raw,b.kind);const existing=demo.customers.find(x=>importPhone(x.phone)===c.phone),old=b.kind==='purchases'&&demo.sales.find(x=>x.id===c.line_id);cid=existing?.id||'';
    if(old){const same=existing&&old.customer_id===existing.id&&['invoice','company','store','date','sku','model','category','status'].every(k=>old[k]===c[k])&&Number(old.quantity)===Number(c.quantity)&&old.amount===c.amount;s=same?'Duplicate':'Invalid';reason=same?'Purchase line already exists; skipped.':'Line ID conflicts with a recorded sale.'}
    else if(b.kind==='purchases'&&lines.has(c.line_id)){s='Invalid';reason='Line ID repeats in this upload.'}
    else if(existing&&existing.name.toLowerCase()!==c.name.toLowerCase()){s='Review';reason='This phone has a different recorded name; manager review required.'}
    else if(seen.has(c.phone)&&seen.get(c.phone)!==c.name.toLowerCase()){s='Invalid';reason='Different names use the same phone in this file.'}
    else if(b.kind==='contacts'&&(existing||seen.has(c.phone))){s='Duplicate';reason='Existing contact; keep recorded details and permissions.'}
    else reason=existing?'Link purchase; preserve recorded contact details.':b.kind==='purchases'?'Create contact and record completed purchase.':'Create contact; no purchase history is assumed.';
    if(!seen.has(c.phone))seen.set(c.phone,c.name.toLowerCase());if(b.kind==='purchases')lines.add(c.line_id);
   }catch(e){s='Invalid';reason=e.message}return {row_no:i+2,data:c,state:s,reason,resolution:'',customer_id:cid};});
  const rawHash=JSON.stringify({kind:b.kind,items:values.map(r=>Object.fromEntries(fields.map(f=>[f,mapping[f]?r[headers.indexOf(mapping[f])]||'':''])))});
  const batch={id:crypto.randomUUID(),filename,kind:b.kind,state:'Staged',created_by:me.username,created_at:new Date().toISOString(),completed_at:'',summary:null,hash:rawHash,items};state.batches.push(batch);importDemoSave();return importDemoDetail(batch);
 }
 const id=path.split('/')[3],batch=state.batches.find(x=>x.id===id&&(lead()||x.created_by===me.username));demoCheck(batch,'Import not found.');
 if(path.endsWith('/report')){const safe=x=>/^[=+@-]/.test(String(x).trim())?"'"+x:x;return {filename:'DX_import_'+id+'.csv',csv:[['row','name','phone','state','detail'],...batch.items.map(r=>[r.row_no,r.data.name||'',r.data.phone||'',r.state,r.reason])].map(r=>r.map(x=>'\"'+String(safe(x)).replaceAll('\"','\"\"')+'\"').join(',')).join('\r\n')}}
 if(!b)return importDemoDetail(batch,+params.get('page')||1);
 const action=path.split('/')[4];
 if(action==='review'){demoCheck(lead()&&batch.state==='Staged','A manager must review a staged import.');const row=batch.items.find(x=>x.row_no===+b.row_no&&['Review','Duplicate'].includes(x.state));demoCheck(row&&['link','skip','fill_missing'].includes(b.decision)&&b.reason?.trim(),'Choose a duplicate row and record a reason.');if(b.decision==='fill_missing')demoCheck(batch.kind==='contacts'&&row.state==='Duplicate'&&row.customer_id,'Only a matching recorded contact can receive missing details.');row.state=['link','fill_missing'].includes(b.decision)?'Ready':'Skipped';row.resolution=b.decision;row.reason='Manager decision: '+b.reason;importDemoSave();return importDemoDetail(batch)}
 if(action==='cancel'){demoCheck(batch.state==='Staged','Only a staged import can be cancelled.');batch.state='Cancelled';importDemoSave();return {message:'Preview import cancelled.'}}
 if(action==='commit'){
  if(batch.state==='Committed')return batch.summary;demoCheck(batch.state==='Staged'&&b.confirm===true,'Confirm the staged import.');demoCheck(!batch.items.some(x=>x.state==='Review'),'Resolve duplicate-name reviews before importing.');
  if(state.receipts[batch.hash]){batch.state='Committed';batch.summary={...state.receipts[batch.hash],already_imported:true};importDemoSave();return batch.summary}
  const result={new_contacts:0,updated_contacts:0,linked_rows:0,purchase_lines:0,skipped:0,invalid:0,already_imported:false};
  for(const row of batch.items){if(row.state!=='Ready'){if(row.state==='Invalid')result.invalid++;else result.skipped++;continue}const x=row.data;let c=demo.customers.find(c=>importPhone(c.phone)===x.phone);
   if(!c){c={id:'DEMO-IMPORT-'+crypto.randomUUID(),name:x.name,phone:x.phone,first_date:null,last_date:null,latest_model:'',latest_category:'',latest_company:'',latest_store:'',identity:'Clear',review_note:'',permission:x.permission,channels:x.channels,evidence:x.evidence||'',owner:'',location:x.location||'',gender:x.gender,address:x.address||'',dob:x.dob||'',source:x.source||batch.filename,purchases:0};demo.customers.push(c);result.new_contacts++}else{result.linked_rows++;if(batch.kind==='contacts'&&row.resolution==='fill_missing'){for(const f of ['location','gender','address','dob','source'])if(!c[f]||c[f]==='Unknown')c[f]=x[f]||c[f];result.updated_contacts++;row.state='Updated';row.customer_id=c.id;continue}if(batch.kind==='contacts'){result.skipped++;row.state='Duplicate';continue}}
   if(batch.kind==='purchases'){demo.sales.push({id:x.line_id,customer_id:c.id,invoice:x.invoice,date:x.date,model:x.model,category:x.category,amount:x.amount,company:x.company,store:x.store,sku:x.sku,quantity:+x.quantity,kind:'SALE',status:x.status});c.first_date=c.first_date&&c.first_date<x.date?c.first_date:x.date;if(!c.last_date||c.last_date<=x.date)Object.assign(c,{last_date:x.date,latest_model:x.model,latest_category:x.category,latest_company:x.company,latest_store:x.store});c.purchases++;result.purchase_lines++}
   row.state='Imported';row.customer_id=c.id;
  }
  batch.state='Committed';batch.completed_at=new Date().toISOString();batch.summary=result;state.receipts[batch.hash]=result;saleSource=null;persist();importDemoSave();return result;
 }
 throw Error('Unknown import action.');
}
function ingestView(){
 const buttons='<div class="flex">'+btn('Add contact','data-add-contact','primary')+btn('Upload CSV / Excel','data-upload-open','soft')+'</div>';
 const rows=I.history.map(b=>[html(b.filename),html(b.kind),importState(b.state),html(b.created_by),shortDate(dd(b.created_at)),btn('Open import','data-import-open="'+html(b.id)+'"','small')]);
 return head('Data import','Add contacts, validate files and record completed purchases without an ERP connection.',REVIEW?'':buttons)+
 notice(REVIEW?'<b>Executive review.</b> The operational build includes manual entry, CSV/XLSX column mapping, row validation, duplicate review and import history. Import changes are disabled in this review.':DEMO?'<b>Browser-only demonstration.</b> Use synthetic test contacts. Imports are stored in this browser, not DX’s database. Dates use the displayed demo date.': '<b>Staff import.</b> Preview first, then explicitly import ready rows. Contacts without qualifying purchases stay out of the CS outreach queue.')+
 '<div class="grid2"><section class="card pad"><h2>Contacts</h2><p class="sub">Name and Bangladesh mobile are required. Address, city, date of birth, gender and consent references are optional unless a permission is marked Confirmed. Managers can fill missing details on exact-name duplicates; recorded preferences are preserved.</p><div class="flex section-gap">'+btn('Download contact template','data-template="contacts"')+'</div></section><section class="card pad"><h2>Completed purchases</h2><p class="sub">Import product, invoice, stable line ID, shop, price and purchase date. Y and N count as completed sales; N awaits internal checking. Preview flags invalid rows and conflicting IDs.</p><div class="flex section-gap">'+btn('Download purchase template','data-template="purchases"')+'</div></section></div>'+
 '<section class="card pad"><h2>How validation works</h2><p class="sub">Upload a UTF-8 CSV or values-only XLSX workbook, map its columns, then inspect every row status. Managers resolve conflicting customer names by linking the recorded profile or skipping the row. No contact detail or opt-out is overwritten. Upload limits: 4 MB, 5,000 rows; the first visible Excel sheet is read.</p><p class="sub">An imported purchase must pass the five-year window and 15-day first-purchase wait before the customer appears in outreach. No message is sent by importing.</p></section>'+
 '<section class="card"><div class="card-head"><div><h2>Import history</h2><p>Latest 100 imports. Agents see their own; managers see the team.</p></div>'+btn('Refresh history','data-import-refresh','small')+'</div>'+(rows.length?table(['File / entry','Type','Status','Staff account','Created','Actions'],rows):no('No imports yet','Start with Add contact or Upload CSV / Excel.'))+'</section>';
}
function manualContactForm(){
 openDrawer('Add contact','This creates a contact record. Purchase history is added separately; the outreach age rules still apply.',
 '<form id="manual-contact-form" class="card pad"><div class="form-grid">'+field('Full name','name','','text','required maxlength="180"')+field('Mobile number','phone','','tel','required placeholder="01XXXXXXXXX"')+field('Present address','address')+field('City / district','location')+field('Date of birth (optional)','dob','','date','max="'+current()+'"')+selField('Gender','gender',['Unknown','Female','Male','Other'],'Unknown')+selField('Contact permission','permission',['Unknown','Confirmed','Opted out','Wrong number','Declined'],'Unknown')+field('Permitted channels (comma-separated)','channels','','text','placeholder="SMS,WhatsApp,Call"')+field('Existing consent evidence / reference','evidence')+field('Source','source','Manual entry')+'</div><p class="sub small section-gap">If consent is already recorded, reference that evidence. Importing does not override an existing customer’s preferences.</p><div class="form-foot"><button type="submit" class="button primary">Validate contact</button></div><p class="error" data-error></p></form>');
}
function uploadForm(){
 I.file=null;I.inspect=null;openDrawer('Upload contacts or purchases','The first row must contain headers. Excel imports read the first visible sheet; paste formulas as values.',
 '<form id="file-inspect-form" class="card pad"><div class="form-grid">'+selField('Import type','kind',[['contacts','Contacts only'],['purchases','Completed purchases']],'contacts')+'<label class="field span2"><span>CSV or XLSX file (maximum 4 MB)</span><input type="file" name="file" accept=".csv,.xlsx" required></label></div><div class="form-foot"><button type="submit" class="button primary">Read file and map columns</button></div><p class="error" data-error></p></form>');
}
function mappingForm(){
 const x=I.inspect;openDrawer('Map file columns',x.filename+' · '+number(x.rows)+' data rows. Asterisks indicate required fields.',
 '<form id="mapping-form" class="card pad"><div class="form-grid">'+x.fields.map(f=>selField(IMPORT_LABELS[f]+(x.required.includes(f)?' *':''),'map_'+f,[['','Not supplied'],...x.headers.map(h=>[h,h])],x.mapping[f])).join('')+'</div><p class="sub small section-gap">Dates: YYYY-MM-DD. Price is the complete line amount in BDT, not a unit price. Stable line IDs prevent duplicate invoices from adding the same purchase again.</p><div class="form-foot"><button type="submit" class="button primary">Validate rows</button></div><p class="error" data-error></p></form>');
}
async function openImport(id,page=1){I.batch=await api('/api/ingest/'+encodeURIComponent(id)+'?page='+page);importBatchForm()}
function importBatchForm(){
 const x=I.batch,b=x.batch,c=x.counts,staged=b.state==='Staged',ready=c.Ready||0,review=c.Review||0;
 const rows=x.items.map(r=>[html(r.row_no),html(r.data.name||'—')+'<span class="table-sub">'+html(r.data.phone||'—')+'</span>',importState(r.state),html(r.reason),(r.state==='Review'||r.state==='Duplicate'&&b.kind==='contacts'&&r.customer_id)&&x.can_review&&staged?btn('Review match','data-import-row="'+r.row_no+'"','small'):'']);
 openDrawer('Import preview',b.filename+' · '+b.kind+' · '+b.created_by,
 notice('<b>'+html(b.state)+'.</b> '+(staged?number(ready)+' ready; '+number(review)+' need manager review. Invalid, duplicate and skipped rows are excluded.':'This import is closed.'))+
 '<div class="flex section-gap">'+btn('Download validation report','data-import-report','small')+'</div><div class="import-counts">'+Object.entries(c).map(([k,n])=>'<span>'+importState(k)+' <b>'+number(n)+'</b></span>').join('')+'</div>'+
 (b.summary?'<section class="card pad"><h2>Import result</h2><p class="sub">'+html(importResult(b.summary))+'</p></section>':'')+
 '<section class="card">'+table(['Row','Customer','Status','Validation / duplicate detail','Actions'],rows)+
 '<div class="pagination"><span>'+number((x.page-1)*50+1)+'–'+number(Math.min(x.page*50,x.total))+' of '+number(x.total)+'</span><div class="flex">'+btn('Previous','data-import-page="'+(x.page-1)+'" '+(x.page<=1?'disabled':''),'small')+btn('Next','data-import-page="'+(x.page+1)+'" '+(x.page*50>=x.total?'disabled':''),'small')+'</div></div></section>'+
 (staged?'<form id="import-commit-form" class="card pad"><label class="confirm-row"><input type="checkbox" name="confirm" required> <span>Import only ready rows. I have checked the source, field mapping and purchase details.</span></label><div class="form-foot">'+btn('Cancel this import','data-import-cancel','')+'<button type="submit" class="button primary" '+(review||!ready?'disabled':'')+'>Import '+number(ready)+' ready rows</button></div><p class="error" data-error></p></form>':'')+
 (review&&!x.can_review?notice('A manager must resolve the conflicting names before this import can continue.'):'')
 );
}
function importResult(r){return (r.already_imported?'This file was imported previously. No records were added again. ': '')+number(r.new_contacts)+' new contacts · '+number(r.updated_contacts||0)+' updated contacts · '+number(r.purchase_lines)+' purchase lines · '+number(r.skipped)+' skipped · '+number(r.invalid)+' invalid rows. No messages sent.'}
function importReviewForm(num){const r=I.batch.items.find(x=>x.row_no===+num);if(!r)return;openDrawer('Review duplicate name','Row '+num+' · '+r.data.name+' · '+r.data.phone,
 '<form id="import-review-form" class="card pad">'+(r.existing_customer?notice('<b>Recorded profile:</b> '+html(r.existing_customer.name)+' · '+html(r.existing_customer.id)+' · '+html(r.existing_customer.permission)):'')+'<input type="hidden" name="row_no" value="'+num+'"><p class="sub">'+html(r.reason)+'</p><p class="sub">Linking uses the recorded customer ID and keeps the recorded name, contact details and opt-out settings. For a contact-only upload, linking keeps existing details. For an exact-name duplicate, Fill missing details adds only blank address, DOB, city or gender fields; recorded preferences stay unchanged. For purchases, the purchase is linked to that profile.</p><div class="form-grid section-gap">'+selField('Decision','decision',[['skip','Skip this row'],['link','Link to recorded customer'],...(I.batch.batch.kind==='contacts'&&r.state==='Duplicate'&&r.customer_id?[['fill_missing','Fill missing details only']]:[])],'skip')+textarea('Reason / identity check','reason','',true)+'</div><div class="form-foot"><button type="submit" class="button primary">Save review decision</button></div><p class="error" data-error></p></form>')}
function contactsView(){
 const x=I.register||{items:[],total:0,page:1,size:25};return head('Contact register','Manager view of all documented contacts, including those without a qualifying purchase. The CS outreach queue remains eligibility-gated.',REVIEW?'':btn('Add contact','data-add-contact','primary'))+
 (DEMO?notice(REVIEW?'The CEO snapshot remains de-identified. New contact imports are disabled here.':'This contact register is a browser-only demonstration. Use synthetic test records.'):'')+
 '<section class="card"><form id="contacts-search" class="filterbar">'+field('Find name, phone or ID','q',I.q,'search')+'<button type="submit" class="button">Search contacts</button></form>'+
 (x.items.length?table(['Contact','Location / address','DOB / source','Outreach eligibility'],x.items.map(c=>[html(c.name)+'<span class="table-sub">'+html(c.phone)+'</span>',html(c.location||'—')+'<span class="table-sub">'+html(c.address||'')+'</span>',html(c.dob||'Not supplied')+'<span class="table-sub">'+html(c.source||'Historical / existing')+'</span>',chip(c.audience,c.audience==='Eligible'?'green':'amber')])):no('No contacts found','Try another search or add a contact.'))+
 '<div class="pagination"><span>'+number(x.total)+' contacts</span><div class="flex">'+btn('Previous','data-contact-page="'+(x.page-1)+'" '+(x.page<=1?'disabled':''),'small')+btn('Next','data-contact-page="'+(x.page+1)+'" '+(x.page*25>=x.total?'disabled':''),'small')+'</div></div></section>';
}
function templateDownload(kind){const cols=kind==='contacts'?IMPORT_CONTACT_FIELDS:[...IMPORT_CONTACT_FIELDS,...IMPORT_PURCHASE_FIELDS];downloadText('DX_'+kind+'_template.csv',cols.join(',')+'\r\n','text/csv;charset=utf-8')}
function downloadText(name,content,type){const url=URL.createObjectURL(new Blob([content],{type}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
async function importClick(x){
 if(x.template){templateDownload(x.template);return true}
 if(x.addContact!==undefined){manualContactForm();return true}
 if(x.uploadOpen!==undefined){uploadForm();return true}
 if(x.importOpen){await openImport(x.importOpen);return true}
 if(x.importReport!==undefined){const r=await api('/api/ingest/'+I.batch.batch.id+'/report');downloadText(r.filename,r.csv,'text/csv;charset=utf-8');return true}
 if(x.importRefresh!==undefined){await loadView('ingest');return true}
 if(x.importPage){await openImport(I.batch.batch.id,+x.importPage);return true}
 if(x.importRow){importReviewForm(x.importRow);return true}
 if(x.contactPage){I.page=+x.contactPage;await loadView('contacts');return true}
 if(x.importCancel!==undefined){await api('/api/ingest/'+I.batch.batch.id+'/cancel',{});await openImport(I.batch.batch.id);await loadView('ingest');toast('Import cancelled.');return true}
 return false;
}
async function importSubmit(f,body){
 if(f.id==='manual-contact-form'){I.batch=await api('/api/ingest/preview',{kind:'contacts',manual:body});importBatchForm();return true}
 if(f.id==='file-inspect-form'){const file=f.elements.file.files[0];if(!file||file.size>4*1024*1024)throw Error('Choose a file of up to 4 MB.');if(!/\.(csv|xlsx)$/i.test(file.name))throw Error('Choose a CSV or XLSX file.');const bytes=new Uint8Array(await file.arrayBuffer());let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));I.file={kind:body.kind,filename:file.name,content:btoa(binary)};I.inspect=await api('/api/ingest/inspect',I.file);mappingForm();return true}
 if(f.id==='mapping-form'){const mapping=Object.fromEntries(Object.entries(body).map(([k,v])=>[k.replace(/^map_/,''),v]));I.batch=await api('/api/ingest/preview',{...I.file,mapping});I.file=null;I.inspect=null;importBatchForm();return true}
 if(f.id==='import-review-form'){I.batch=await api('/api/ingest/'+I.batch.batch.id+'/review',{...body,row_no:+body.row_no});importBatchForm();return true}
 if(f.id==='import-commit-form'){const id=I.batch.batch.id,result=await api('/api/ingest/'+id+'/commit',{confirm:body.confirm==='on'});I.batch=await api('/api/ingest/'+id);await reload();importBatchForm();toast(importResult(result));return true}
 if(f.id==='contacts-search'){I.q=body.q;I.page=1;await loadView('contacts');return true}
 return false;
}

async function boot(){
 if(REVIEW){const x=await fetch('/sample.json');if(!x.ok)throw new Error('Unable to load the protected review sample.');demo=await x.json()}
 await loadView();
}
boot().catch(e=>{if(e.status===401&&!REVIEW)loginView();else root.innerHTML='<div class="boot">Unable to load the workspace: '+html(e.message)+'</div>'});
