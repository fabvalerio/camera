"""Experimental anonymous person centering using live Frigate MQTT events."""
import os, time, json, pathlib, fcntl, contextlib, logging, math
import paho.mqtt.client as mqtt
from onvif import ONVIFCamera
state=pathlib.Path('/tracking')
allowed=os.getenv('AI_AUTO_TRACKING','false').lower()=='true'
@contextlib.contextmanager
def lock():
    with (state/'ptz.lock').open('a') as file:
        fcntl.flock(file,fcntl.LOCK_EX)
        yield
def pause(seconds=30):
    (state/'pause').write_text(str(time.time()+seconds))
def paused():
    try:return float((state/'pause').read_text())>time.time()
    except FileNotFoundError:return False
def active():
    return allowed and not (state/'disabled').exists()
def enable(value):
    if value and not allowed:raise ValueError('Enable AI_AUTO_TRACKING in .env')
    if value:(state/'disabled').unlink(missing_ok=True)
    else:(state/'disabled').touch()
def move(x,y,duration=.25):
    camera=ONVIFCamera(os.environ['ONVIF_HOST'],int(os.getenv('ONVIF_PORT','80')),os.environ['ONVIF_USER'],os.environ['ONVIF_PASSWORD'])
    service=camera.create_ptz_service()
    token=camera.create_media_service().GetProfiles()[0].token
    if x==0 and y==0:
        service.Stop({'ProfileToken':token,'PanTilt':True});return
    try:
        service.ContinuousMove({'ProfileToken':token,'Velocity':{'PanTilt':{'x':x,'y':y}},'Timeout':'PT1S'})
        time.sleep(duration)
    finally:service.Stop({'ProfileToken':token,'PanTilt':True})
def correction(box,width,height,dead=.18,speed=.15):
    if len(box)!=4 or not all(math.isfinite(v) for v in box):return 0,0
    x=(box[0]+box[2])/2/width-.5
    y=.5-(box[1]+box[3])/2/height
    return (math.copysign(speed,x) if abs(x)>dead else 0,math.copysign(speed,y) if abs(y)>dead else 0)
def run():
    logging.basicConfig(level=logging.INFO)
    if not allowed:return
    width=int(os.getenv('TRACK_WIDTH','640'));height=int(os.getenv('TRACK_HEIGHT','360'))
    if width<=0 or height<=0:raise ValueError('Invalid detect dimensions')
    last=0;target=None;seen=0
    def connect(client,userdata,flags,reason_code,properties):
        if reason_code==0:client.subscribe('frigate/events')
    def message(client,userdata,msg):
        nonlocal last,target,seen
        try:
            event=json.loads(msg.payload); e=event.get('after',{});now=time.time()
            if event.get('type')=='end':
                if e.get('id')==target:target=None
                return
            if msg.retain or not active() or paused() or e.get('camera')!='camera' or e.get('label')!='person' or e.get('false_positive') or e.get('stationary'):return
            if abs(now-float(e.get('frame_time',0)))>3 or float(e.get('score',0))<.75:return
            if target and target!=e.get('id') and now-seen<5:return
            target=e.get('id');seen=now
            if now-last<2:return
            x,y=correction(e.get('box',[]),width,height)
            if not (x or y):return
            with lock():
                if not active() or paused() or time.time()-float(e['frame_time'])>3:return
                last=time.time()
                move(x,y)
        except Exception:
            logging.warning('Tracking command failed; pausing for 60 seconds')
            with lock():pause(60)
    client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect=connect;client.on_message=message
    client.connect_async('mqtt',1883,60);client.loop_forever(retry_first_connection=True)
if __name__=='__main__':run()
