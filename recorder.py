import os, time, subprocess, pathlib, datetime, logging
import boto3
from botocore.config import Config
logging.basicConfig(level=logging.INFO)
root=pathlib.Path('/recordings')
mode=os.getenv('RECORD_MODE','continuous')
enabled=os.getenv('RECORD_ENABLED','false').lower()=='true' and mode!='disabled'
storage=os.getenv('RECORD_STORAGE','local')
limit=int(float(os.getenv('RECORD_MAX_STORAGE_GB','10'))*10**9)
days=int(os.getenv('RECORD_RETENTION_DAYS','10'))
segment=int(os.getenv('RECORD_SEGMENT_MINUTES','5'))*60
if not 0<limit<=10**10 or not 0<days<=10 or not 0<segment<=3600 or mode not in ('continuous','motion','ai','disabled') or storage not in ('local','r2'):
    raise ValueError('Invalid recording configuration')
bucket=os.getenv('R2_BUCKET','')
def client():
    return boto3.client('s3',endpoint_url='https://'+os.environ['R2_ACCOUNT_ID']+'.r2.cloudflarestorage.com',aws_access_key_id=os.environ['R2_ACCESS_KEY_ID'],aws_secret_access_key=os.environ['R2_SECRET_ACCESS_KEY'],region_name='auto',config=Config(connect_timeout=10,read_timeout=30,retries={'max_attempts':3}))
def entries():
    if storage=='r2':
        return [(o['Key'],o['Size'],o['LastModified'].timestamp()) for p in client().get_paginator('list_objects_v2').paginate(Bucket=bucket) for o in p.get('Contents',[]) if o['Key'].startswith('camera/') and o['Key'].endswith('.mp4')]
    return [(p.name,p.stat().st_size,p.stat().st_mtime) for p in root.glob('*.mp4')]
def remove(key):
    if storage=='r2': client().delete_object(Bucket=bucket,Key=key)
    else: (root/key).unlink(missing_ok=True)
def prune(incoming=0):
    if incoming>limit: raise ValueError('Segment exceeds quota')
    items=sorted(entries(),key=lambda x:x[2])
    total=sum(x[1] for x in items)
    for key,size,stamp in items:
        if stamp<time.time()-days*86400 or total+incoming>limit:
            remove(key);total-=size
def save(p):
    if p.stat().st_size==0: p.unlink();return
    if p.stat().st_mtime<time.time()-days*86400: p.unlink();return
    prune(p.stat().st_size)
    name=p.name.replace('.ready','.mp4')
    if storage=='r2':
        key='camera/'+name
        s=client()
        # Single PUT avoids abandoned multipart uploads.
        with p.open('rb') as f: s.put_object(Bucket=bucket,Key=key,Body=f,ContentType='video/mp4',ContentLength=p.stat().st_size)
        if s.head_object(Bucket=bucket,Key=key)['ContentLength']!=p.stat().st_size: raise RuntimeError('Upload size mismatch')
        p.unlink()
    else: p.rename(root/name)
def capture():
    started=time.time()
    name=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    p=root/(name+'.part')
    cmd=['ffmpeg','-nostdin','-loglevel','error','-rtsp_transport','tcp','-i','rtsp://mediamtx:8554/camera','-t',str(segment),'-map','0:v:0','-map','0:a:0?','-c:v','copy','-c:a','aac','-movflags','+faststart','-f','mp4',str(p)]
    try:
        subprocess.run(cmd,check=True,timeout=segment+45)
        if mode=='motion':
            # Scene-change heuristic; not a true object detector.
            result=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(p),'-an','-vf',"fps=2,select='gt(scene,0.015)',showinfo",'-f','null','-'],capture_output=True,text=True,timeout=segment+60)
            if result.returncode: raise RuntimeError('Motion analysis failed')
            if 'pts_time:' not in result.stderr: p.unlink();return
        if mode=='ai':
            import detector
            if os.getenv('AI_ENABLED','false').lower()!='true':
                raise RuntimeError('Enable AI_ENABLED for AI recording')
            ended=time.time()
            time.sleep(3)
            if not detector.events(started,ended):
                p.unlink();return
        p.rename(root/(name+'.ready'))
    except Exception:
        p.unlink(missing_ok=True);raise
def run():
    root.mkdir(exist_ok=True)
    for p in root.glob('*.part'): p.unlink()
    while True:
        try:
            prune()
            for p in sorted(root.glob('*.ready')):
                # save uses the final extension; ready files survive failed uploads
                save(p)
            if enabled: capture()
            else: time.sleep(60)
        except Exception:
            logging.exception('Recording cycle failed; retrying in 30 seconds')
            time.sleep(30)
if __name__=='__main__': run()
