import time
import sqlite3
import jwt
from fastapi.testclient import TestClient
from app.main import create_app
from app import db, jobs, service
from test_api import login


def test_async_report_and_isolation(tmp_path):
    path=tmp_path/'db.sqlite3'
    with TestClient(create_app(path)) as c:
        a=login(c); b=login(c,'other@example.test')
        sid=c.post('/subjects',headers=a,json={'name':'Maths & Science','exam_date':'2026-12-07'}).json()['id']
        c.post(f'/subjects/{sid}/topics',headers=a,json={'title':'ODE','completed':True})
        r=c.post('/reports',headers=a)
        assert r.status_code==202 and r.json()['status']=='pending'
        jid=r.json()['id']
        assert c.get(f'/reports/{jid}',headers=b).status_code==404
        assert c.get(f'/reports/{jid}/download',headers=b).status_code==404
        assert c.get('/reports',headers=b).json()==[]
        for _ in range(80):
            status=c.get(f'/reports/{jid}',headers=a).json()['status']
            if status=='completed': break
            time.sleep(.05)
        assert status=='completed'
        r=c.get(f'/reports/{jid}/download',headers=a)
        assert r.status_code==200 and r.content.startswith(b'%PDF-')
        assert r.headers['content-type']=='application/pdf'
    with TestClient(create_app(path)) as c:
        assert c.get(f'/reports/{jid}/download',headers=login(c)).status_code==200


def test_retry_and_recovery(tmp_path,monkeypatch):
    path=tmp_path/'db.sqlite3'; db.initialize(path)
    uid=service.register(path,'demo@example.test','DemoPass123!')['id']
    jid=jobs.enqueue(path,uid)['id']
    jobs.claim(path)
    jobs.recover(path)
    assert jobs.get(path,uid,jid)['status']=='pending'
    def fail(*args): raise RuntimeError('simulated failure')
    monkeypatch.setattr(jobs.pdf,'generate',fail)
    assert jobs.process_one(path,tmp_path/'reports')
    assert jobs.get(path,uid,jid)['status']=='pending'
    assert jobs.process_one(path,tmp_path/'reports')
    j=jobs.get(path,uid,jid)
    assert j['status']=='failed' and j['attempts']==3
    assert not jobs.process_one(path,tmp_path/'reports')


def test_pending_survives_restart(tmp_path):
    path=tmp_path/'db.sqlite3'
    with TestClient(create_app(path,start_worker=False)) as c:
        h=login(c); jid=c.post('/reports',headers=h).json()['id']
        assert c.get(f'/reports/{jid}/download',headers=h).status_code==409
    with TestClient(create_app(path)) as c:
        h=login(c)
        for _ in range(80):
            if c.get(f'/reports/{jid}',headers=h).json()['status']=='completed': break
            time.sleep(.05)
        assert c.get(f'/reports/{jid}/download',headers=h).status_code==200


def test_migrate_legacy_and_expired_token(tmp_path):
    path=tmp_path/'db.sqlite3'; key='x'*48
    with sqlite3.connect(path) as conn:
        conn.execute('CREATE TABLE subjects(id INTEGER PRIMARY KEY,name TEXT,exam_date TEXT)')
        conn.execute("INSERT INTO subjects VALUES (1,'Legacy','2026-12-07')")
    with TestClient(create_app(path,secret=key)) as c:
        h=login(c); assert c.get('/subjects',headers=h).json()==[]
        with db.connect(path) as conn:
            assert conn.execute('SELECT name FROM legacy_subjects_m2').fetchone()[0]=='Legacy'
        token=jwt.encode({'sub':'1','iat':1,'exp':2,'iss':'studyflow'},key,algorithm='HS256')
        assert c.get('/subjects',headers={'Authorization':'Bearer '+token}).status_code==401


def test_pending_restart_recovery(tmp_path):
    path=tmp_path/'db.sqlite3'
    with TestClient(create_app(path,start_worker=False)) as c:
        h=login(c); jid=c.post('/reports',headers=h).json()['id']
    with TestClient(create_app(path)) as c:
        h=login(c)
        for _ in range(80):
            if c.get(f'/reports/{jid}',headers=h).json()['status']=='completed': break
            time.sleep(.05)
        assert c.get(f'/reports/{jid}/download',headers=h).status_code==200
