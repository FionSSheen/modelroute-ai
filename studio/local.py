"""From the ModelRoute project root run python -m studio.local"""
import os
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from backend.main import generate, PromptRequest, lifespan, live_routing_available

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

class Query(BaseModel):
    prompt: str = Field(min_length=1, max_length=1600)

@app.get('/')
def index():
    return FileResponse(Path(__file__).parent / 'standalone' / 'index.html')

@app.get('/api/status')
def status():
    return {'live': os.getenv('STUDIO_LIVE') == '1' and live_routing_available()}

@app.post('/api/generate')
def answer(data: Query, request: Request):
    if request.headers.get('origin') != str(request.base_url).rstrip('/') or request.url.hostname not in ('localhost','127.0.0.1'):
        raise HTTPException(403)
    if not status()['live'] or not data.prompt.strip():
        return JSONResponse({'error':'Live service disabled or prompt empty.'},status_code=400)
    try:
        result = generate(PromptRequest(prompt=data.prompt, model='auto', allow_fallback=False))
        return dict(answer=result['response'], model=result['selected_model'],
                    ms=result['latency_ms'], cut=result['truncated'],
                    tokens=result['input_tokens']+result['output_tokens'])
    except Exception:
        return JSONResponse({'error':'Gateway unavailable. Check quota and configuration.'},status_code=503)

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=8787)
