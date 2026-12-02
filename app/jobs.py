"""Durable SQLite queue, processed by a single local worker thread."""
from datetime import datetime, timezone
import logging
import threading
from . import db, service, pdf
MAX_ATTEMPTS=3
logger=logging.getLogger(__name__)
def public(row):
    return {k:row[k] for k in ('id','status','attempts','created_at','error')}
def enqueue(path,uid):
    with db.connect(path) as conn:
        cur=conn.execute("INSERT INTO report_jobs(user_id,status,created_at) VALUES (?,'pending',?)",(uid,datetime.now(timezone.utc).isoformat()))
        return public(conn.execute('SELECT * FROM report_jobs WHERE id=?',(cur.lastrowid,)).fetchone())
def get(path,uid,jid):
    with db.connect(path) as conn:
        row=conn.execute('SELECT * FROM report_jobs WHERE id=? AND user_id=?',(jid,uid)).fetchone()
        if not row: raise service.NotFound('Report job not found.')
        return dict(row)
def list_jobs(path,uid):
    with db.connect(path) as conn:
        return [public(r) for r in conn.execute('SELECT * FROM report_jobs WHERE user_id=? ORDER BY id DESC',(uid,))]
def recover(path):
    with db.connect(path) as conn:
        conn.execute("UPDATE report_jobs SET status='failed',error='Interrupted after maximum attempts.' WHERE status='processing' AND attempts>=?",(MAX_ATTEMPTS,))
        conn.execute("UPDATE report_jobs SET status='pending' WHERE status='processing' AND attempts<?",(MAX_ATTEMPTS,))
def claim(path):
    with db.connect(path) as conn:
        conn.execute('BEGIN IMMEDIATE')
        row=conn.execute("SELECT * FROM report_jobs WHERE status='pending' ORDER BY id LIMIT 1").fetchone()
        if not row: return None
        conn.execute("UPDATE report_jobs SET status='processing',attempts=attempts+1,error=NULL WHERE id=?",(row['id'],))
        return {**dict(row),'attempts':row['attempts']+1}
def process_one(path,directory):
    job=claim(path)
    if job is None: return False
    jid=job['id']; destination=directory/f'report-{jid}.pdf'; temporary=directory/f'report-{jid}.tmp'
    try:
        directory.mkdir(parents=True,exist_ok=True)
        pdf.generate(temporary,service.progress(path,job['user_id']))
        temporary.replace(destination)
        with db.connect(path) as conn:
            conn.execute("UPDATE report_jobs SET status='completed',artifact_path=?,error=NULL WHERE id=?",(destination.name,jid))
    except Exception:
        logger.warning('Report job %s failed on attempt %s',jid,job['attempts'])
        try: temporary.unlink(missing_ok=True)
        except OSError: pass
        with db.connect(path) as conn:
            status='failed' if job['attempts']>=MAX_ATTEMPTS else 'pending'
            conn.execute('UPDATE report_jobs SET status=?,error=? WHERE id=?',(status,'Report generation failed.',jid))
    return True
class Worker:
    def __init__(self,path,directory):
        self.path=path; self.directory=directory
        self.stop_event=threading.Event(); self.wake_event=threading.Event()
        self.thread=threading.Thread(target=self.run,name='studyflow-report-worker',daemon=True)
    def start(self):
        recover(self.path); self.thread.start()
    def notify(self): self.wake_event.set()
    def stop(self):
        self.stop_event.set(); self.notify(); self.thread.join()
    def run(self):
        while not self.stop_event.is_set():
            try:
                if process_one(self.path,self.directory): continue
            except Exception: logger.warning('Report worker encountered a storage error.')
            self.wake_event.wait(0.25); self.wake_event.clear()
