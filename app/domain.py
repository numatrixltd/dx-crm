from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from uuid import uuid4
from urllib.parse import urlsplit

ZONE = ZoneInfo('Asia/Dhaka')
CHANNELS = {'SMS', 'WhatsApp', 'Call', 'Email'}

def clock():
    return datetime.now(ZONE)

def today():
    return clock().date()

def uid():
    return uuid4().hex

def five_years_before(d):
    try:
        return d.replace(year=d.year - 5)
    except ValueError:
        return d.replace(year=d.year - 5, day=28)

def date_window(d):
    return five_years_before(d).isoformat(), d.isoformat(), (d-timedelta(days=15)).isoformat()

def in_audience(c, now):
    start, end, age_cutoff = date_window(now)
    return bool(c.get('first_date') and c.get('last_date') and c['first_date'] <= age_cutoff and start <= c['last_date'] <= end)

def safe_catalogue(value):
    try:
        u=urlsplit(value)
        return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password
    except ValueError:
        return False

def date_value(s):
    return date.fromisoformat(str(s)).isoformat()

def outreach_reason(c, offer, channel, recent, now, belongs=True):
    if not in_audience(c, now): return 'Outside the five-year audience or first purchase is under 15 days old.'
    if c['permission'] in ('Opted out','Wrong number','Declined'): return 'Contact suppressed.'
    if c['identity']!='Clear': return 'Review the customer identity or purchase history.'
    if c['permission']!='Confirmed' or channel not in c['channels'].split(','): return 'Confirm permission for this channel and record evidence.'
    if not belongs: return 'Customer does not match this offer’s cohort.'
    day=now.isoformat()
    if (not offer or offer['status']!='Approved' or not offer['terms'] or not safe_catalogue(offer['catalogue'])
        or not offer['starts'] or not offer['ends'] or not offer['starts']<=day<=offer['ends']):
        return 'Offer needs approved terms, an HTTPS catalogue, and a current validity period.'
    touches=[r for r in recent if r['action'] in ('Promotion','Day 1 call')]
    if touches:
        last=max(r['date'] for r in touches)
        if now <= date.fromisoformat(last)+timedelta(days=15): return f'Contact pause until {(date.fromisoformat(last)+timedelta(days=16)).isoformat()}.'
    return ''

BASE_COHORTS=[
 ('R01','Value phone replacement','SMARTPHONE','2019-01-01','2025-12-31',1,1999999,'Paid smartphone purchase below BDT 20,000.'),
 ('R02','Premium phone replacement or TV','SMARTPHONE','2019-01-01','2025-12-31',4000001,None,'Paid smartphone purchase above BDT 40,000.'),
 ('R03','Mid-price phone upgrade','SMARTPHONE','2019-01-01','2025-12-31',2000000,4000000,'Paid smartphone purchase from BDT 20,000 through 40,000.'),
 ('R04','Recent phone accessories','SMARTPHONE','2026-01-01','2099-12-31',None,None,'Smartphone bought from 2026 onward.'),
 ('R05','Tablet productivity','TABLET','2019-01-01','2099-12-31',None,None,'Tablet owners; offer compatible accessories.'),
 ('R06','Ecosystem expansion','ECOSYSTEM','2019-01-01','2099-12-31',None,None,'Paid ecosystem item; consider related DX products.'),
 ('R07','Home entertainment','TV','2019-01-01','2099-12-31',None,None,'TV buyers; consider audio or service.'),
 ('R08','EV care and cross-sale','EV','2019-01-01','2099-12-31',None,None,'DXNE owners; confirm available service or DX offer.')
]
BASE_OFFERS=[
 ('O01','R01','Trade in for a new smartphone · up to 50% off'),
 ('O02','R02','Premium smartphone replacement · 50% off'),
 ('O03','R02','TCL 43-inch Google TV · BDT 30,000 · 6-month EMI'),
 ('O04','R03','Smartphone upgrade options'),('O05','R04','Compatible accessory bundle'),
 ('O06','R05','Tablet productivity accessories'),('O07','R06','Complementary ecosystem product'),
 ('O08','R07','Home audio or service'),('O09','R08','EV service or DX cross-sale')
]


REVIEW_COHORTS=[
 ('R09','TCL AC clearance prospects','ANY','2021-11-11','2099-12-31',None,None,
  'Proposed audience: eligible existing DX buyers. Confirm cooling need, installation area and outlet stock.'),
 ('R10','Mobile exchange prospects','SMARTPHONE','2021-11-11','2099-12-31',None,None,
  'Proposed audience: customers with a retained smartphone purchase. Confirm handset eligibility and valuation in store.')
]
REVIEW_OFFERS=[
 ('TCL-AC','R09','TCL AC Stock Clearance',
  'Draft. Confirm clearance SKUs, prices, available stock by outlet, participating stores, installation and warranty terms, and offer dates before activation.'),
 ('MOB-EX','R10','Mobile Exchange Program',
  'Draft working proposal: up to 50% off qualifying replacement for an eligible trade-in, subject to approved model matrix, handset assessment and final terms.')
]
