import re
from datetime import timedelta
from .parser import Entry

RULES = [(r'\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b','<UUID>'),(r'\b(?:\d{1,3}\.){3}\d{1,3}\b','<IP>'),(r'\b(?:0x[0-9a-f]+|[0-9a-f]{12,})\b','<HEX>'),(r'\b\d+(?:\.\d+)?\s*(?:ms|secs?|s|minutes?)\b','<DURATION>'),(r'(?<=/)\d+(?=/|\b)','<ID>'),(r'\b\d+(?:\.\d+)?\b','<NUM>')]
def normalize(message: str) -> str:
    message = message.lower()
    for pattern, replacement in RULES: message = re.sub(pattern,replacement,message,flags=re.I)
    return re.sub(r'\s+',' ',message).strip()

def condense(entries: list[Entry], service: str='', window: str='1h', top_n: int=15) -> dict:
    latest = max((e.timestamp for e in entries if e.timestamp),default=None)
    minutes = {'15m':15,'1h':60,'6h':360,'24h':1440}
    cutoff = latest-timedelta(minutes=minutes[window]) if latest and window!='all' else None
    selected = [e for e in entries if (not service or e.service.lower()==service.lower()) and (not cutoff or (e.timestamp is not None and e.timestamp>=cutoff))]
    if not selected: raise ValueError('No log entries match the service and window')
    groups = {}
    for e in selected:
        sig = normalize(re.sub(r'\s+request=[^\s]+', '', e.message)); key = (e.service,e.level,sig); ts = e.timestamp.isoformat(sep=' ') if e.timestamp else None
        g = groups.setdefault(key,dict(signature=sig[:500],count=0,first_seen=ts,last_seen=ts,level=e.level,service=e.service,example=e.message[:500],trace=[]))
        g['count']+=1
        if ts:
            g['first_seen']=min(g['first_seen'] or ts,ts); g['last_seen']=max(g['last_seen'] or ts,ts)
        if e.trace and not g['trace']: g['trace']=[s[:300] for s in e.trace[-20:]]
    weights={'ERROR':3,'WARN':2,'INFO':1}
    patterns=sorted(groups.values(),key=lambda g:(-weights[g['level']],-g['count'],g['first_seen'] or ''))[:top_n]
    hints=sorted([dict(time=g['first_seen'],severity=g['level'],event=g['signature']) for g in patterns if g['first_seen']],key=lambda h:h['time'])
    return dict(window=window,service=service or 'all',total_lines=sum(e.lines for e in selected),patterns=patterns,sorted_timeline_hints=hints)
