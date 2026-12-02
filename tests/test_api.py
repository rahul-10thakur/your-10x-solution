from fastapi.testclient import TestClient
from app.main import create_app
from app import db


def login(c,email='student@example.test'):
    body={'email':email,'password':'DemoPass123!'}
    r=c.post('/auth/register',json=body)
    assert r.status_code in (201,409)
    r=c.post('/auth/login',json=body)
    assert r.status_code==200
    return {'Authorization':'Bearer '+r.json()['access_token']}


def test_create_list_and_restart(tmp_path):
    path=tmp_path/'db.sqlite3'
    payload={'name':'Cloud Computing','exam_date':'2026-12-07'}
    with TestClient(create_app(path)) as c:
        assert c.get('/health').json()=={'status':'ok'}
        h=login(c)
        result=c.post('/subjects',json=payload,headers=h)
        assert result.status_code==201
        assert c.get('/subjects',headers=h).json()==[result.json()]
    with TestClient(create_app(path)) as c:
        assert c.get('/subjects',headers=login(c)).json()==[result.json()]


def test_invalid_and_duplicate(tmp_path):
    with TestClient(create_app(tmp_path/'db.sqlite3')) as c:
        h=login(c)
        assert c.post('/subjects',json={'name':' ','exam_date':'2026-12-07'},headers=h).status_code==422
        assert c.post('/subjects',json={'name':'Maths','exam_date':'bad'},headers=h).status_code==422
        p={'name':'Maths','exam_date':'2026-12-07'}
        assert c.post('/subjects',json=p,headers=h).status_code==201
        assert c.post('/subjects',json={**p,'name':'maths'},headers=h).status_code==409
        assert len(c.get('/subjects',headers=h).json())==1


def test_auth_and_ownership(tmp_path):
    path=tmp_path/'db.sqlite3'
    with TestClient(create_app(path)) as c:
        assert c.get('/subjects').status_code==401
        assert c.get('/subjects',headers={'Authorization':'Bearer garbage'}).status_code==401
        a=login(c); b=login(c,'other@example.test')
        assert c.post('/auth/login',json={'email':'student@example.test','password':'WrongPass123'}).status_code==401
        assert c.post('/auth/register',json={'email':'student@example.test','password':'DemoPass123!'}).status_code==409
        with db.connect(path) as conn:
            assert 'DemoPass123!' not in conn.execute('SELECT password_hash FROM users LIMIT 1').fetchone()[0]
        sid=c.post('/subjects',json={'name':'Maths','exam_date':'2026-12-07'},headers=a).json()['id']
        assert c.get('/subjects',headers=b).json()==[]
        assert c.get(f'/subjects/{sid}',headers=b).status_code==404
        assert c.patch(f'/subjects/{sid}',json={'name':'X'},headers=b).status_code==404
        assert c.delete(f'/subjects/{sid}',headers=b).status_code==404
        assert c.post(f'/subjects/{sid}/topics',json={'title':'ODE'},headers=b).status_code==404
        tid=c.post(f'/subjects/{sid}/topics',json={'title':'ODE'},headers=a).json()['id']
        assert c.patch(f'/topics/{tid}',json={'completed':True},headers=b).status_code==404
        assert c.delete(f'/topics/{tid}',headers=b).status_code==404


def test_crud_progress(tmp_path):
    with TestClient(create_app(tmp_path/'db.sqlite3')) as c:
        h=login(c)
        assert c.get('/progress',headers=h).json()['progress_percent']==0
        sid=c.post('/subjects',json={'name':'Maths','exam_date':'2026-12-07'},headers=h).json()['id']
        assert c.patch(f'/subjects/{sid}',json={'name':'Maths II'},headers=h).json()['name']=='Maths II'
        assert c.patch(f'/subjects/{sid}',json={'name':None},headers=h).status_code==422
        tid=c.post(f'/subjects/{sid}/topics',json={'title':'ODE'},headers=h).json()['id']
        assert c.post(f'/subjects/{sid}/topics',json={'title':'ode'},headers=h).status_code==409
        assert c.post(f'/subjects/{sid}/topics',json={'title':'Series'},headers=h).status_code==201
        assert c.patch(f'/topics/{tid}',json={'completed':True},headers=h).json()['completed'] is True
        assert c.get('/progress',headers=h).json()['progress_percent']==50
        assert c.delete(f'/topics/{tid}',headers=h).status_code==204
        assert c.delete(f'/subjects/{sid}',headers=h).status_code==204
        assert c.get('/progress',headers=h).json()['total_topics']==0
