"""CPU object detection via Frigate HTTP API; fail closed on unavailable inference."""
import os, time, requests
def events(start, end):
    url=os.getenv('AI_API_URL','http://frigate:5000').rstrip('/')
    labels=set(os.getenv('AI_LABELS','person,car,motorcycle,dog,cat').split(','))
    threshold=float(os.getenv('AI_CONFIDENCE','0.75'))
    response=requests.get(url+'/api/events',params={'camera':'camera','after':max(0,start-86400),'before':end,'limit':1000},timeout=15)
    response.raise_for_status()
    zones={z.strip() for z in os.getenv('AI_REQUIRED_ZONES','').split(',') if z.strip()}
    result=[]
    for e in response.json():
        if e.get('label') not in labels or (e.get('end_time') or time.time())<start or e.get('start_time',0)>end: continue
        score=(e.get('data') or {}).get('top_score',e.get('top_score',0)) or 0
        entered=e.get('zones') or []
        if score>=threshold and (not zones or zones.intersection(entered)):
            result.append(dict(id=e['id'],label=e['label'],score=score,start=e['start_time'],end=e.get('end_time'),snapshot=bool(e.get('has_snapshot')),zones=entered))
    return result
