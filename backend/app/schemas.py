from typing import Literal
from pydantic import BaseModel, Field, field_validator

Window = Literal['15m','1h','6h','24h','all']
class Request(BaseModel):
    logs: str
    service: str = Field('', max_length=100)
    window: Window = '1h'
    top_n: int = Field(15, ge=1, le=50)
    @field_validator('logs')
    @classmethod
    def nonempty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError('Logs must not be empty')
        return value

class Event(BaseModel):
    time: str
    severity: Literal['ERROR','WARN','INFO']
    event: str
class Cause(BaseModel):
    rank: int = Field(ge=1)
    hypothesis: str
    confidence: Literal['High','Medium','Low']
    evidence: list[str]
class Analysis(BaseModel):
    timeline: list[Event]
    root_causes: list[Cause] = Field(min_length=1)
    next_steps: list[str]
