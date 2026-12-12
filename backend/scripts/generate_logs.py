import random,json,uuid
from datetime import datetime,timedelta
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/'data'
CASES=[('DB connection pool exhausted','Pool exhausted: all connections checked out','pool exhausted'),('Slow query after a deploy','Deploy completed; query plan regression: sequential scan','slow query'),('Short network interruption to the DB','DB network interruption: connection reset by peer','network interruption'),('Memory leak leading to OOM kill','Memory leak detected; worker OOM kill','memory leak'),('Expired TLS certificate on upstream','Upstream TLS certificate expired','certificate expired'),('Redis cache outage causing a DB stampede','Redis cache outage; cache miss storm','redis'),('Bad config in a deploy (missing env var)','Deploy failed: missing env var PAYMENT_SECRET','missing env'),('Disk full on the log or DB volume','Disk full: no space left on DB volume','disk full')]
def generate():
    rng=random.Random(42); ground={}; (ROOT/'incidents').mkdir(parents=True,exist_ok=True)
    for i,(label,cause,keyword) in enumerate(CASES,1):
        name=f'incident_{i:02}'; lines=[]; start=datetime(2026,12,2,10,0); n=rng.randint(3500,5900)
        for j in range(n):
            t=start+timedelta(seconds=j//3); stamp=t.strftime('%Y-%m-%d %H:%M:%S'); rid=str(uuid.UUID(int=rng.getrandbits(128))); ip=f'10.0.{rng.randrange(255)}.{rng.randrange(255)}'; ms=rng.randrange(2,400)
            if j==n//3: line=f'{stamp} ERROR payments-api: {cause}'
            elif j>n//3 and j%9==0: line=f'{stamp} ERROR payments-api: {cause} request={rid}'
            elif j>n//3+12 and j%7==0: line=f'{stamp} ERROR payments-api: checkout failed request={rid}\nTraceback (most recent call last):\n  File "/app/checkout.py", line 42, in checkout\n    db.execute(query)\nRuntimeError: dependency unavailable'
            elif j>n//3+12 and j%11==0: line=f'{stamp} [db] ERROR: connection timeout after 30s request={rid}'
            elif j%5==0: line=f'{ip} - - [{t.strftime("%d/%b/%Y:%H:%M:%S")} +0000] "GET /health HTTP/1.1" 200 42 duration={ms}ms'
            elif j%13==0: line=f'{stamp} WARN payments-api: metrics batch delayed {ms}ms'
            elif j%17==0: line=f'{stamp} [warn] worker recycled pid={rng.randrange(1000)}'
            else: line=f'{stamp} INFO payments-api: request completed request={rid} client={ip} duration={ms}ms'
            lines.append(line)
        (ROOT/'incidents'/f'{name}.log').write_text('\n'.join(lines)+'\n'); ground[name]={'root_cause':label,'description':cause,'keywords':[keyword]}
    (ROOT/'ground_truth.json').write_text(json.dumps(ground,indent=2))
if __name__=='__main__': generate()
