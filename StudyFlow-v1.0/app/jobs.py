import threading, time
from pathlib import Path
from . import db, pdf, service


def enqueue(path, uid):
    with db.connect(path) as conn:
        cur=conn.execute("INSERT INTO report_jobs(user_id,status) VALUES (?,'pending')",(uid,))
        return {'id':cur.lastrowid,'status':'pending'}


def public(row):
    return {k:row[k] for k in ('id','status','attempts','error','created_at')}


def get(path,uid,jid):
    with db.connect(path) as conn: row=conn.execute('SELECT * FROM report_jobs WHERE id=? AND user_id=?',(jid,uid)).fetchone()
    if row is None: raise service.NotFound('Report not found.')
    return dict(row)


def list_jobs(path,uid):
    with db.connect(path) as conn: rows=conn.execute('SELECT * FROM report_jobs WHERE user_id=? ORDER BY id DESC',(uid,)).fetchall()
    return [public(dict(r)) for r in rows]


def recover(path):
    with db.connect(path) as conn: conn.execute("UPDATE report_jobs SET status='pending' WHERE status='processing'")


def claim(path):
    with db.connect(path) as conn:
        row=conn.execute("SELECT id FROM report_jobs WHERE status='pending' AND attempts<3 ORDER BY id LIMIT 1").fetchone()
        if not row: return None
        jid=row['id']
        changed=conn.execute("UPDATE report_jobs SET status='processing',attempts=attempts+1 WHERE id=? AND status='pending'",(jid,)).rowcount
        return jid if changed else None


def process_one(path,directory):
    jid=claim(path)
    if jid is None: return False
    with db.connect(path) as conn: row=conn.execute('SELECT user_id FROM report_jobs WHERE id=?',(jid,)).fetchone()
    try:
        data=service.progress(path,row['user_id'])
        directory.mkdir(parents=True,exist_ok=True)
        target=directory/f'report-{jid}.pdf'
        pdf.generate(data,target)
        with db.connect(path) as conn: conn.execute("UPDATE report_jobs SET status='completed',file_path=?,error=NULL WHERE id=?",(str(target),jid))
    except Exception as exc:
        with db.connect(path) as conn:
            conn.execute("UPDATE report_jobs SET status=?,error=? WHERE id=?",('failed' if conn.execute('SELECT attempts FROM report_jobs WHERE id=?',(jid,)).fetchone()['attempts']>=3 else 'pending',str(exc)[:500],jid))
    return True


class Worker:
    def __init__(self,path,directory):
        self.path=Path(path); self.directory=Path(directory); self.event=threading.Event(); self.thread=None
    def start(self):
        recover(self.path); self.thread=threading.Thread(target=self._run,daemon=True); self.thread.start()
    def stop(self):
        self.event.set()
        if self.thread: self.thread.join(timeout=3)
    def notify(self): self.event.set()
    def _run(self):
        while not self.event.is_set():
            while process_one(self.path,self.directory): pass
            self.event.wait(0.5); self.event.clear()
