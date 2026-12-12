import os,re
from pydantic import ValidationError
from .schemas import Analysis
from .prompt import SYSTEM
from .tokens import serialize

class LLMError(Exception): pass

def analyze(summary: dict) -> Analysis:
    key=os.getenv('ANTHROPIC_API_KEY'); model=os.getenv('MODEL_NAME')
    if not key or not model: raise LLMError('Configure ANTHROPIC_API_KEY and MODEL_NAME on the backend')
    import anthropic
    client=anthropic.Anthropic(api_key=key,timeout=30,max_retries=0)
    for attempt in range(2):
        try:
            response=client.messages.create(model=model,max_tokens=2500,system=SYSTEM,messages=[{'role':'user','content':serialize(summary)+ ('\nReturn valid JSON only.' if attempt else '')}])
            raw=''.join(b.text for b in response.content if b.type=='text').strip()
            result=Analysis.model_validate_json(re.sub(r'^```(?:json)?\s*|\s*```$','',raw))
            result.root_causes.sort(key=lambda c:c.rank)
            return result
        except ValidationError:
            if attempt: raise LLMError('LLM returned invalid structured output twice') from None
        except anthropic.APITimeoutError: raise LLMError('LLM request timed out') from None
        except anthropic.APIError: raise LLMError('LLM API request failed; check backend configuration') from None
    raise LLMError('Invalid LLM response')
