import json
from functools import lru_cache
@lru_cache(maxsize=1)
def encoder():
    import tiktoken
    return tiktoken.get_encoding('cl100k_base')
def serialize(summary: dict) -> str:
    return json.dumps(summary,separators=(',',':'),ensure_ascii=False)
def measure(logs: str, summary: dict) -> dict:
    raw=len(encoder().encode_ordinary(logs)); condensed=len(encoder().encode_ordinary(serialize(summary)))
    return dict(raw_tokens=raw,condensed_tokens=condensed,reduction_pct=round(100*(raw-condensed)/raw,2) if raw else 0,patterns_kept=len(summary['patterns']))
