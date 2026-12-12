import os,time
from collections import deque
from threading import Lock
from fastapi import FastAPI, Request as HTTPRequest, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from .schemas import Request
from .parser import parse
from .preprocess import condense
from .tokens import measure
from . import llm

app=FastAPI(title='Incident Log Analyzer')
LIMIT=int(os.getenv('MAX_INPUT_BYTES','5242880'))
RATE=int(os.getenv('RATE_LIMIT','20'))
app.add_middleware(CORSMiddleware,allow_origins=os.getenv('ALLOWED_ORIGINS','http://localhost:8001,http://127.0.0.1:8001').split(','),allow_methods=['GET','POST'],allow_headers=['Content-Type'])
hits: dict[str,deque]= {}; lock=Lock()
@app.middleware('http')
async def guard(request: HTTPRequest, call_next):
    if request.url.path=='/analyze' and request.method=='POST':
        now=time.monotonic(); ip=request.client.host if request.client else 'unknown'
        with lock:
            for k in list(hits):
                while hits[k] and hits[k][0]<=now-60: hits[k].popleft()
                if not hits[k]: del hits[k]
            q=hits.setdefault(ip,deque())
            if len(q)>=RATE: return JSONResponse({'detail':'Rate limit exceeded'},429)
            q.append(now)
        size=0; chunks=[]
        async for chunk in request.stream():
            size+=len(chunk)
            if size>LIMIT+65536: return JSONResponse({'detail':'Request exceeds size limit'},413)
            chunks.append(chunk)
        request._body=b''.join(chunks)
    return await call_next(request)
@app.get('/health')
def health(): return {'status':'ok'}

def pipeline(req: Request) -> dict:
    if len(req.logs.encode('utf-8'))>LIMIT: raise HTTPException(413,'Logs exceed size limit')
    try: summary=condense(parse(req.logs),req.service,req.window,req.top_n)
    except ValueError as e: raise HTTPException(422,str(e)) from None
    try: stats=measure(req.logs,summary)
    except (ImportError,OSError): raise HTTPException(503,"Tokenizer unavailable; install dependencies and initialize cl100k_base") from None
    try: result=llm.analyze(summary)
    except llm.LLMError as e: raise HTTPException(502,str(e)) from None
    return {**result.model_dump(),'stats':stats}
@app.post('/analyze')
async def analyze(request: HTTPRequest):
    try:
        if 'multipart/form-data' in request.headers.get('content-type',''):
            async with request.form() as form:
                file=form.get('file')
                if not isinstance(file,UploadFile) or not (file.filename or '').lower().endswith(('.log','.txt')): raise HTTPException(415,'Upload a .log or .txt file')
                data=await file.read(LIMIT+1)
                if len(data)>LIMIT: raise HTTPException(413,'Logs exceed size limit')
                req=Request(logs=data.decode('utf-8'),service=form.get('service',''),window=form.get('window','1h'),top_n=form.get('top_n',15))
        else: req=Request.model_validate(await request.json())
    except (ValidationError,ValueError,UnicodeError): raise HTTPException(422,'Invalid input: provide nonempty UTF-8 logs, valid window and top_n 1–50') from None
    return await run_in_threadpool(pipeline,req)
