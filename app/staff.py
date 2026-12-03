from .domain import clock,uid

LEADS={'admin','manager'}
WRITERS={'admin','manager','operator'}

def audit(d,actor,action,subject=''):
    now=clock()
    d.q('INSERT INTO staff_audit VALUES (?,?,?,?,?,?)',(uid(),actor,action,subject,now.isoformat(),now.date().isoformat()))

def set_enabled(d,username,enabled,actor='DX IT'):
    n=d.q('UPDATE users SET enabled=? WHERE username=?',(int(enabled),username)).rowcount
    if n!=1:return False
    if not enabled:d.q('DELETE FROM sessions WHERE username=?',(username,))
    audit(d,actor,'Account enabled' if enabled else 'Account disabled',username)
    return True

def metrics(d,start,end,only=None):
    roster=d.rows('SELECT username,role,enabled FROM users'+(' WHERE username=?' if only else ''),(only,) if only else ())
    counters={s['username']:{**s,'contacts':0,'customers_contacted':0,'interested':0,'tasks_completed':0,'open_due':0,'conversions':0,'value':0} for s in roster}
    filter_actor=lambda col:(' AND '+col+'=?' if only else '')
    args=(start,end,only) if only else (start,end)
    for a in d.rows("SELECT actor,COUNT(*) contacts,COUNT(DISTINCT customer_id) customers_contacted,COUNT(DISTINCT CASE WHEN result='Interested' THEN customer_id END) interested FROM activity WHERE date BETWEEN ? AND ? AND action IN ('Promotion','Day 1 call')"+filter_actor('actor')+' GROUP BY actor',args):
        if a['actor'] in counters:
            for k in ('contacts','customers_contacted','interested'):counters[a['actor']][k]=a[k]
    for group,measure,sql in [
        ('completed_by','tasks_completed',"SELECT completed_by,COUNT(*) n FROM tasks WHERE state='Completed' AND completed_date BETWEEN ? AND ?"),
        ('owner','open_due',"SELECT owner,COUNT(*) n FROM tasks WHERE state='Planned' AND due BETWEEN ? AND ?"),
        ('logged_by','conversions',"SELECT logged_by,COUNT(*) n,COALESCE(SUM(amount),0) value FROM conversions WHERE date BETWEEN ? AND ?")
    ]:
        for a in d.rows(sql+filter_actor(group)+' GROUP BY '+group,args):
            if a[group] in counters:
                counters[a[group]][measure]=a['n']
                if measure=='conversions':counters[a[group]]['value']=a['value']
    rows=sorted(counters.values(),key=lambda a:a['username'].casefold())
    totals={k:sum(x[k] for x in rows) for k in ('contacts','interested','tasks_completed','open_due','conversions','value')}
    work=d.rows('SELECT actor,customer_id,action,channel,result,at FROM activity WHERE date BETWEEN ? AND ?'+filter_actor('actor')+' ORDER BY at DESC,id DESC LIMIT 100',args)
    account=d.rows('SELECT actor,action,subject,at FROM staff_audit WHERE date BETWEEN ? AND ?'+filter_actor('actor')+' ORDER BY at DESC,id DESC LIMIT 100',args)
    return {'rows':rows,'totals':totals,'work':work,'account':account,'start':start,'end':end}
