import argparse,getpass,json,re
from .db import db,initialize
from .main import phash
from .importer import load_seed,load_csv
from .staff import audit,set_enabled

p=argparse.ArgumentParser(description='DX Customer 360 administration');s=p.add_subparsers(dest='command',required=True)
s.add_parser('init')
u=s.add_parser('user');u.add_argument('username');u.add_argument('role',choices=['admin','manager','agent','operator','viewer'])
s.add_parser('users')
for cmd in ('enable','disable'):s.add_parser(cmd).add_argument('username')
for cmd in ('load-seed','import-csv'):s.add_parser(cmd).add_argument('path')
a=p.parse_args()
if a.command=='user':
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]{1,79}',a.username):raise SystemExit('Use a unique lowercase username with 2–80 letters, digits, dots, underscores or hyphens.')
    initialize();password=getpass.getpass('New password (15+ characters): ')
    if not 15<=len(password)<=500 or password!=getpass.getpass('Confirm password: '):raise SystemExit('Password mismatch or invalid length.')
    role='operator' if a.role=='agent' else a.role
    with db() as d:
        existed=d.scalar('SELECT 1 FROM users WHERE username=?',(a.username,))
        d.q('INSERT INTO users(username,password_hash,role) VALUES (?,?,?) ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash,role=excluded.role',(a.username,phash(password),role))
        d.q('DELETE FROM sessions WHERE username=?',(a.username,))
        audit(d,'DX IT','Account updated' if existed else 'Account created',a.username+' · '+role)
    print('User saved.')
elif a.command in ('enable','disable'):
    initialize()
    with db() as d:
        if not set_enabled(d,a.username,a.command=='enable'):raise SystemExit('Account not found.')
    print('Account '+('enabled' if a.command=='enable' else 'disabled; sessions revoked')+'.')
elif a.command=='users':
    initialize()
    with db() as d:print(json.dumps(d.rows('SELECT username,role,enabled FROM users ORDER BY username'),indent=2))
elif a.command=='init':initialize();print('Database ready.')
elif a.command=='load-seed':print(json.dumps(load_seed(a.path)))
else:print(json.dumps(load_csv(a.path)))
