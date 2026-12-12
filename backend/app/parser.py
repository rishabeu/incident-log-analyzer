import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

STAMP = r'\d{4}[-/]\d{2}[-/]\d{2}[ T]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?'
APP = re.compile(rf'^(?P<ts>{STAMP})\s+(?P<level>DEBUG|INFO|WARN(?:ING)?|ERROR|CRITICAL|FATAL)\s+(?P<service>[\w.-]+)\s*[: ]\s*(?P<msg>.*)')
ACCESS = re.compile(r'^(?P<ip>\S+) .*?\[(?P<ts>[^]]+)\] "(?P<msg>[^\"]+)" (?P<status>\d{3})(?P<tail>.*)')
NGINX = re.compile(rf'^(?P<ts>{STAMP})\s+\[(?P<level>\w+)\]\s*(?P<msg>.*)')
DB = re.compile(rf'^(?P<ts>{STAMP})\s+\[(?P<service>[^]]+)\]\s+(?P<level>\w+):\s*(?P<msg>.*)')
@dataclass
class Entry:
    timestamp: datetime | None
    level: str
    service: str
    message: str
    trace: list[str] = field(default_factory=list)
    lines: int = 1

def timestamp(value: str) -> datetime | None:
    try:
        dt = datetime.fromisoformat(value.replace('/', '-').replace(',', '.').replace('Z','+00:00'))
    except ValueError:
        try: dt = datetime.strptime(value, '%d/%b/%Y:%H:%M:%S %z')
        except ValueError: return None
    return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt

def severity(value: str) -> str:
    return 'ERROR' if value.upper() in {'ERROR','CRITICAL','FATAL','EMERG','ALERT'} else 'WARN' if value.upper() in {'WARN','WARNING'} else 'INFO'

def parse(logs: str) -> list[Entry]:
    entries = []
    for line in logs.splitlines():
        if not line.strip(): continue
        m = APP.match(line) or DB.match(line) or NGINX.match(line)
        if m:
            d = m.groupdict(); entries.append(Entry(timestamp(d['ts']), severity(d['level']), d.get('service','nginx'), d['msg']))
        elif (m := ACCESS.match(line)):
            d = m.groupdict(); status = int(d['status']); entries.append(Entry(timestamp(d['ts']), 'ERROR' if status>=500 else 'WARN' if status>=400 else 'INFO','nginx',f"{d['msg']} status={status}{d['tail']}"))
        elif entries and (line.startswith((' ', '\t','Traceback','During handling','The above exception')) or (entries[-1].trace and re.match(r'^[\w.]+(?:Error|Exception):',line))):
            entries[-1].trace.append(line); entries[-1].lines += 1
        else:
            m = re.match(STAMP,line); entries.append(Entry(timestamp(m.group()) if m else None, 'ERROR' if re.search(r'\b(error|fatal|exception)\b',line,re.I) else 'WARN' if re.search(r'\bwarn(?:ing)?\b',line,re.I) else 'INFO','unknown',line))
    return entries
