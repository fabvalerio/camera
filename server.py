import os, secrets, time
from flask import Flask, request, Response, send_file, jsonify
import requests
from onvif import ONVIFCamera
import tracking
app = Flask(__name__)
user = os.environ['PANEL_USER']
password = os.environ['PANEL_PASSWORD']
if len(password) < 12:
    raise RuntimeError('PANEL_PASSWORD must have at least 12 characters')
@app.before_request
def auth():
    a = request.authorization
    if not a or not secrets.compare_digest(a.username or '', user) or not secrets.compare_digest(a.password or '', password):
        return Response('Autenticação necessária', 401, {'WWW-Authenticate':'Basic realm="Camera Monitor"'})
@app.after_request
def headers(r):
    r.headers['Cache-Control'] = 'no-store'
    r.headers['X-Content-Type-Options'] = 'nosniff'
    r.headers['X-Frame-Options'] = 'SAMEORIGIN'
    return r
@app.get('/')
def home():
    return send_file('/app/index.html')
@app.get('/api/status')
def status():
    return jsonify(recording_enabled=os.getenv('RECORD_ENABLED','false').lower()=='true')
@app.get('/stream/<path:path>')
def stream(path):
    if not path.startswith('camera/') or '..' in path.split('/'):
        return '',404
    try:
        upstream = requests.get('http://mediamtx:8888/'+path, params=request.args, stream=True, timeout=(5,30))
        def chunks():
            try:
                yield from upstream.iter_content(65536)
            finally:
                upstream.close()
        return Response(chunks(), status=upstream.status_code, content_type=upstream.headers.get('Content-Type','application/octet-stream'))
    except requests.RequestException:
        return 'Stream indisponível',502
@app.post('/api/ptz')
def ptz():
    if request.headers.get('X-Camera-Control') != '1' or not request.is_json:
        return '',403
    direction = (request.get_json(silent=True) or {}).get('direction')
    moves = {'left':(-.4,0),'right':(.4,0),'up':(0,.4),'down':(0,-.4),'stop':(0,0)}
    if direction not in moves:
        return jsonify(error='Comando inválido'),400
    try:
        with tracking.lock():
            tracking.pause()
            if direction=='stop':tracking.enable(False)
            tracking.move(*moves[direction],duration=.5)
        return jsonify(ok=True)
    except Exception:
        return jsonify(error='PTZ indisponível. Verifique ONVIF, porta e suporte da câmera.'),502

import recorder
from flask import redirect
@app.get('/api/recordings')
def recordings():
    try:
        items=sorted(recorder.entries(),key=lambda x:x[2],reverse=True)
        return jsonify(storage=recorder.storage,mode=recorder.mode,enabled=recorder.enabled,used=sum(x[1] for x in items),limit=recorder.limit,days=recorder.days,files=[dict(key=k,size=s,time=t) for k,s,t in items])
    except Exception:
        return jsonify(error='Armazenamento indisponível'),502
@app.get('/api/video/<path:key>')
def video(key):
    if recorder.storage=='r2':
        if not key.startswith('camera/') or '/' in key[7:] or not key.endswith('.mp4'):
            return '',404
        try:
            params={'Bucket':recorder.bucket,'Key':key}
            if request.args.get('download')=='1': params['ResponseContentDisposition']='attachment'
            return redirect(recorder.client().generate_presigned_url('get_object',Params=params,ExpiresIn=300))
        except Exception:
            return '',502
    if '/' in key or not key.endswith('.mp4'): return '',404
    p=recorder.root/key
    if not p.is_file(): return '',404
    return send_file(p,conditional=True,as_attachment=request.args.get('download')=='1')

import detector
@app.get('/api/events')
def ai_events():
    if os.getenv('AI_ENABLED','false').lower()!='true':
        return jsonify(enabled=False,events=[])
    try:
        return jsonify(enabled=True,events=detector.events(time.time()-86400,time.time()))
    except Exception:
        return jsonify(error='IA indisponível'),502
@app.get('/api/events/<event_id>/snapshot')
def snapshot(event_id):
    import re
    if os.getenv('AI_ENABLED','false').lower()!='true' or not re.fullmatch(r'[0-9.]+-[a-zA-Z0-9]+',event_id): return '',404
    try:
        r=requests.get('http://frigate:5000/api/events/'+event_id+'/snapshot.jpg',timeout=10)
        if r.status_code!=200:return '',404
        return Response(r.content,content_type='image/jpeg')
    except requests.RequestException:return '',502

@app.route('/api/tracking',methods=['GET','POST'])
def tracking_control():
    if request.method=='POST':
        if request.headers.get('X-Camera-Control')!='1' or not request.is_json:return '',403
        value=(request.get_json(silent=True) or {}).get('enabled')
        if not isinstance(value,bool):return '',400
        try:
            with tracking.lock():tracking.enable(value)
        except ValueError:return jsonify(error='Habilite AI_AUTO_TRACKING no .env'),409
    return jsonify(available=tracking.allowed,enabled=tracking.active(),paused=tracking.paused())
