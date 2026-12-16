import os, time, sqlite3, logging, datetime
import requests
import detector
logging.basicConfig(level=logging.INFO)
def run():
    if os.getenv('TELEGRAM_ENABLED','false').lower()!='true':
        logging.info('Telegram disabled');return
    token=os.environ['TELEGRAM_BOT_TOKEN']
    chat=os.environ['TELEGRAM_CHAT_ID']
    if not token or not chat: raise ValueError('Configure Telegram credentials')
    labels=set(os.getenv('TELEGRAM_LABELS','person,car,motorcycle').split(','))
    zones={z.strip() for z in os.getenv('TELEGRAM_ZONES','').split(',') if z.strip()}
    cooldown=max(0,int(os.getenv('TELEGRAM_COOLDOWN_SECONDS','60')))
    photo=os.getenv('TELEGRAM_SEND_PHOTO','false').lower()=='true'
    db=sqlite3.connect('/state/alerts.sqlite')
    db.execute('CREATE TABLE IF NOT EXISTS sent (id TEXT PRIMARY KEY, label TEXT, stamp REAL)')
    db.commit()
    started=time.time()
    while True:
        try:
            now=time.time()
            db.execute('DELETE FROM sent WHERE stamp < ?', (now-10*86400,));db.commit()
            for e in sorted(detector.events(max(started-60,now-300),now),key=lambda e:e['start']):
                if e['label'] not in labels or (zones and not zones.intersection(e['zones'])): continue
                if db.execute('SELECT 1 FROM sent WHERE id=?',(e['id'],)).fetchone():continue
                last=db.execute('SELECT MAX(stamp) FROM sent WHERE label=?',(e['label'],)).fetchone()[0]
                if last and now-last<cooldown:continue
                if photo and not e['snapshot']:continue
                label={'person':'Pessoa','car':'Carro','motorcycle':'Moto','dog':'Cão','cat':'Gato'}.get(e['label'],e['label'])
                stamp=datetime.datetime.fromtimestamp(e['start'],datetime.timezone.utc).strftime('%d/%m/%Y %H:%M UTC')
                msg=f'Camera Monitor — {label} detectado(a)\n{stamp}\nConfiança: {e["score"]:.0%}\nZonas: {", ".join(e["zones"]) or "Sem zona"}'
                base='https://api.telegram.org/bot'+token
                if photo:
                    import re
                    if not re.fullmatch(r'[0-9.]+-[a-zA-Z0-9]+',e['id']):continue
                    img=requests.get('http://frigate:5000/api/events/'+e['id']+'/snapshot.jpg',timeout=10)
                    if img.status_code!=200:continue
                    r=requests.post(base+'/sendPhoto',data={'chat_id':chat,'caption':msg},files={'photo':('event.jpg',img.content,'image/jpeg')},timeout=20)
                else:
                    r=requests.post(base+'/sendMessage',json={'chat_id':chat,'text':msg},timeout=20)
                if r.status_code!=200 or not r.json().get('ok'):
                    logging.warning('Telegram rejected alert: HTTP %s',r.status_code);break
                db.execute('INSERT OR IGNORE INTO sent VALUES (?,?,?)',(e['id'],e['label'],time.time()));db.commit()
        except Exception:
            # Do not log request URLs, which may contain the bot token.
            logging.warning('Alert cycle failed; retrying')
        time.sleep(15)
if __name__=='__main__':run()
