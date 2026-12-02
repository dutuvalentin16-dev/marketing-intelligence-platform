"""Read-only API exposing canonical synthetic aggregates, never visitor records."""
from functools import lru_cache
from typing import Optional
from fastapi import FastAPI, Query
from .pipeline import build,validate

app=FastAPI(title='Marketing Intelligence Platform',version='1.0.0',description='Synthetic campaign and experiment aggregates only')
@lru_cache(maxsize=1)
def snapshot():
    data=build();validate(data);return data
@app.get('/health')
def health():return {'status':'ok','mode':'synthetic demo'}
@app.get('/v1/summary')
def summary():
    d=snapshot();return {'meta':d['meta'],'baseline':d['baseline']}
@app.get('/v1/campaigns')
def campaigns(channel:Optional[str]=None,month:Optional[str]=Query(None,pattern=r'^2026-0[1-3]$'),offset:int=Query(0,ge=0),limit:int=Query(50,ge=1,le=200)):
    rows=[r for r in snapshot()['daily'] if (not channel or r['channel']==channel) and (not month or r['day'].startswith(month))]
    return {'total':len(rows),'items':rows[offset:offset+limit]}
@app.get('/v1/cohorts')
def cohorts():return snapshot()['cohorts']
@app.get('/v1/experiment')
def experiment():return snapshot()['experiment']
