"""Deterministic synthetic campaign data, SQLite marts and verified public exports."""
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
import csv, json, math, random, sqlite3

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGNS = [
    ('PS-01','Paid search','Brand search', 0.042, 160, 105),
    ('PS-02','Paid search','Category search', 0.026, 230, 115),
    ('SO-01','Paid social','Prospecting', 0.017, 290, 65),
    ('SO-02','Paid social','Retargeting', 0.036, 125, 80),
    ('OR-01','Organic','Organic content', 0.035, 210, 0),
    ('EM-01','Email','Lifecycle email', 0.058, 85, 0),
]
START=date(2026,1,1)

def generate():
    """One synthetic session per row; ad costs separately at campaign/day grain."""
    rng=random.Random(42); sessions=[]; media=[]; first={}; sid=0
    for day in range(90):
        daystr=(START+timedelta(days=day)).isoformat()
        for campaign,channel,name,rate,volume,cpc in CAMPAIGNS:
            n=max(1,int(volume*rng.uniform(.78,1.22)))
            paid=cpc>0
            media.append((daystr,campaign,channel,name,n*rng.randint(12,30) if paid else None,n if paid else None,n*cpc if paid else None))
            for _ in range(n):
                sid+=1
                # User pool grows over time; observed return visits are possible.
                user=rng.randint(1,1800+day*25)
                purchase=rng.random()<rate
                checkout=purchase or rng.random()<.055
                cart=checkout or rng.random()<.13
                view=cart or rng.random()<.67
                revenue=rng.randint(3200,24000) if purchase else 0
                new=int(purchase and user not in first)
                if new:first[user]=daystr
                sessions.append((sid,user,daystr,campaign,int(view),int(cart),int(checkout),int(purchase),revenue,new))
    return sessions,media

def experiment():
    """Independent, seeded randomized two-arm experiment, one observation per subject."""
    rng=random.Random(2026); assignments=['A']*1400+['B']*1400; rng.shuffle(assignments)
    return [(i,arm,int(rng.random() < (.08 if arm=='A' else .105))) for i,arm in enumerate(assignments,1)]

SCHEMA='''
CREATE TABLE media(day TEXT,campaign TEXT,channel TEXT,name TEXT,impressions INTEGER,clicks INTEGER,spend_cents INTEGER,PRIMARY KEY(day,campaign));
CREATE TABLE sessions(id INTEGER PRIMARY KEY,visitor INTEGER,day TEXT,campaign TEXT,viewed INTEGER,cart INTEGER,checkout INTEGER,purchase INTEGER,revenue_cents INTEGER,new_buyer INTEGER,FOREIGN KEY(day,campaign) REFERENCES media(day,campaign));
CREATE TABLE experiment(subject INTEGER PRIMARY KEY,arm TEXT,converted INTEGER);
CREATE VIEW campaign_daily AS
SELECT m.day,m.campaign,m.channel,m.name,m.impressions,m.clicks,m.spend_cents,
COUNT(s.id) sessions,SUM(s.viewed) viewed,SUM(s.cart) cart,SUM(s.checkout) checkout,
SUM(s.purchase) purchases,SUM(s.new_buyer) new_buyers,SUM(s.revenue_cents) revenue_cents
FROM media m JOIN sessions s ON s.day=m.day AND s.campaign=m.campaign GROUP BY m.day,m.campaign;
'''
def wilson(k,n):
    if n<=0: raise ValueError('empty arm')
    p=k/n; z=1.959963984540054; den=1+z*z/n
    center=(p+z*z/(2*n))/den; half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0,center-half),min(1,center+half)

def experiment_stats(arms):
    a,b=arms; n1,n2=a['n'],b['n']; k1,k2=a['converted'],b['converted']
    if min(n1,n2)<=0 or not (0<=k1<=n1 and 0<=k2<=n2):raise ValueError('invalid arms')
    p1,p2=k1/n1,k2/n2; pool=(k1+k2)/(n1+n2); diff=p2-p1
    se=math.sqrt(pool*(1-pool)*(1/n1+1/n2)); z=diff/se if se else 0
    lo1,hi1=wilson(k1,n1);lo2,hi2=wilson(k2,n2)
    low=diff-math.sqrt((p2-lo2)**2+(hi1-p1)**2); high=diff+math.sqrt((hi2-p2)**2+(p1-lo1)**2)
    return {'difference':diff,'ci95':[max(-1,low),min(1,high)],'p_value':math.erfc(abs(z)/math.sqrt(2)), 'relative_lift':diff/p1 if p1 else None}

def build():
    sessions,media=generate(); ex=experiment(); con=sqlite3.connect(':memory:');con.row_factory=sqlite3.Row
    try:
        con.execute('PRAGMA foreign_keys=ON');con.executescript(SCHEMA)
        with con:
            con.executemany('INSERT INTO media VALUES (?,?,?,?,?,?,?)',media)
            con.executemany('INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?,?)',sessions)
            con.executemany('INSERT INTO experiment VALUES (?,?,?)',ex)
        daily=[dict(r) for r in con.execute('SELECT * FROM campaign_daily ORDER BY day,campaign')]
        baseline=dict(con.execute('SELECT COUNT(*) sessions,SUM(viewed) viewed,SUM(cart) cart,SUM(checkout) checkout,SUM(purchase) purchases,SUM(new_buyer) new_buyers,SUM(revenue_cents) revenue_cents FROM sessions').fetchone())
        baseline['spend_cents']=con.execute('SELECT SUM(spend_cents) FROM media').fetchone()[0]
        baseline['buyers']=con.execute('SELECT COUNT(DISTINCT visitor) FROM sessions WHERE purchase=1').fetchone()[0]
        for k in ('sessions','viewed','cart','checkout','purchases','new_buyers','revenue_cents','spend_cents'):
            assert sum(r[k] or 0 for r in daily)==baseline[k],k
        assert baseline['new_buyers']==baseline['buyers']
        buyers=defaultdict(set)
        for r in con.execute('SELECT DISTINCT visitor,substr(day,1,7) month FROM sessions WHERE purchase=1'):
            buyers[r['visitor']].add(r['month'])
        months=sorted({m for ms in buyers.values() for m in ms}); cohorts=[]
        for i,m in enumerate(months):
            members=[ms for ms in buyers.values() if min(ms)==m]
            cohorts.append({'month':m,'buyers':len(members),'retained':[sum(x in ms for ms in members) for x in months[i:]]})
        arms=[dict(r) for r in con.execute('SELECT arm,COUNT(*) n,SUM(converted) converted FROM experiment GROUP BY arm ORDER BY arm')]
    finally:con.close()
    return {'meta':{'mode':'synthetic demo','period':['2026-01-01','2026-03-31'],'currency':'EUR','attribution':'purchase session campaign','seed':42},'daily':daily,'baseline':baseline,'cohorts':cohorts,'experiment':{'arms':arms,**experiment_stats(arms)}}

def validate(data):
    rows=data['daily']; base=data['baseline']; keys=('sessions','viewed','cart','checkout','purchases','new_buyers','revenue_cents','spend_cents')
    if not rows or len({(r['day'],r['campaign']) for r in rows})!=len(rows): raise ValueError('invalid grain')
    for r in rows:
        if not (r['sessions']>=r['viewed']>=r['cart']>=r['checkout']>=r['purchases']>=r['new_buyers']>=0):raise ValueError('funnel invalid')
        if r['revenue_cents']<0 or (r['purchases']==0)!=(r['revenue_cents']==0):raise ValueError('revenue invalid')
        if r['spend_cents'] is not None and not (r['spend_cents']>=0 and r['impressions']>=r['clicks']>=0):raise ValueError('media invalid')
    if any(sum(r[k] or 0 for r in rows)!=base[k] for k in keys):raise ValueError('source reconciliation failed')
    if sum(c['buyers'] for c in data['cohorts'])!=base['buyers'] or base['buyers']!=base['new_buyers']:raise ValueError('cohort count mismatch')
    if any(not c['retained'] or c['retained'][0]!=c['buyers'] or any(n<0 or n>c['buyers'] for n in c['retained']) for c in data['cohorts']):raise ValueError('cohort invalid')
    if data['experiment']!={'arms':data['experiment']['arms'],**experiment_stats(data['experiment']['arms'])}:raise ValueError('experiment mismatch')
    return True

def render(data,output):
    # No public renderer accepts arbitrary input, including a modified synthetic snapshot.
    if data!=build():raise ValueError('Public export requires canonical synthetic data')
    validate(data);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(data,ensure_ascii=True,separators=(',',':'),sort_keys=True)
    (output/'snapshot.json').write_text(payload+'\n',encoding='utf-8')
    # Portable aggregate fact table for BI tools; missing cost is preserved as blank.
    with (output/'campaign_daily.csv').open('w',encoding='utf-8',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(data['daily'][0]),lineterminator='\n')
        writer.writeheader();writer.writerows(data['daily'])
    template=(ROOT/'web/index.html').read_text(encoding='utf-8')
    (output/'index.html').write_text(template.replace('/*__DATA__*/',payload.replace('<','\\u003c')),encoding='utf-8')

def main():
    data=build();render(data,ROOT/'docs');print(json.dumps(data['baseline'],indent=2));print(data['experiment'])
if __name__=='__main__':main()
