from contextlib import asynccontextmanager
from pathlib import Path
import os
import secrets
import jwt
from fastapi import FastAPI, HTTPException, Depends, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse, FileResponse
from . import db, service, auth, jobs
from .schemas import Credentials, SubjectCreate, SubjectPatch, TopicCreate, TopicPatch


def create_app(db_path: Path | None = None, secret: str | None = None, start_worker: bool = True):
    path = Path(db_path or os.environ.get('STUDYFLOW_DB','data/studyflow.sqlite3'))
    key = secret or os.environ.get('STUDYFLOW_JWT_SECRET') or secrets.token_urlsafe(48)
    if len(key.encode()) < 32: raise ValueError('STUDYFLOW_JWT_SECRET must be at least 32 bytes.')
    directory = path.parent / (path.stem + '-reports')
    worker = jobs.Worker(path,directory)
    @asynccontextmanager
    async def lifespan(app):
        db.initialize(path)
        if start_worker: worker.start()
        try: yield
        finally:
            if start_worker: worker.stop()
    app = FastAPI(title='StudyFlow — Study & Exam Management',version='1.0.0',lifespan=lifespan)
    bearer = HTTPBearer(auto_error=False)
    def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        denied = HTTPException(401,'Invalid or expired authentication token.',headers={'WWW-Authenticate':'Bearer'})
        if not credentials: raise denied
        try: uid = auth.read_token(credentials.credentials,key)
        except (jwt.PyJWTError,ValueError,TypeError): raise denied
        with db.connect(path) as conn:
            if not conn.execute('SELECT id FROM users WHERE id=?',(uid,)).fetchone(): raise denied
        return uid

    @app.exception_handler(service.NotFound)
    async def not_found(request,exc): return JSONResponse(status_code=404,content={'detail':str(exc)})
    @app.exception_handler(service.Conflict)
    async def conflict(request,exc): return JSONResponse(status_code=409,content={'detail':str(exc)})

    @app.get('/health')
    def health(): return {'status':'ok'}
    @app.post('/auth/register',status_code=201,tags=['Authentication'])
    def register(body: Credentials): return service.register(path,body.email,body.password)
    @app.post('/auth/login',tags=['Authentication'])
    def login(body: Credentials):
        uid = service.authenticate(path,body.email,body.password)
        if uid is None: raise HTTPException(401,'Invalid email or password.',headers={'WWW-Authenticate':'Bearer'})
        return {'access_token':auth.issue_token(uid,key),'token_type':'bearer','expires_in':3600}
    @app.post('/subjects',status_code=201,tags=['Subjects'])
    def create_subject(body: SubjectCreate,uid: int=Depends(current_user)):
        return service.create_subject(path,uid,body.name,body.exam_date.isoformat())
    @app.get('/subjects',tags=['Subjects'])
    def list_subjects(uid: int=Depends(current_user)): return service.list_subjects(path,uid)
    @app.get('/subjects/{sid}',tags=['Subjects'])
    def get_subject(sid: int,uid: int=Depends(current_user)): return service.get_subject(path,uid,sid)
    @app.patch('/subjects/{sid}',tags=['Subjects'])
    def patch_subject(sid: int,body: SubjectPatch,uid: int=Depends(current_user)):
        return service.update_subject(path,uid,sid,body.model_dump(mode='json',exclude_unset=True))
    @app.delete('/subjects/{sid}',status_code=204,tags=['Subjects'])
    def delete_subject(sid: int,uid: int=Depends(current_user)):
        service.delete_subject(path,uid,sid); return Response(status_code=204)
    @app.post('/subjects/{sid}/topics',status_code=201,tags=['Topics'])
    def create_topic(sid: int,body: TopicCreate,uid: int=Depends(current_user)):
        return service.create_topic(path,uid,sid,body.title,body.completed)
    @app.get('/subjects/{sid}/topics',tags=['Topics'])
    def list_topics(sid: int,uid: int=Depends(current_user)): return service.list_topics(path,uid,sid)
    @app.patch('/topics/{tid}',tags=['Topics'])
    def patch_topic(tid: int,body: TopicPatch,uid: int=Depends(current_user)):
        return service.update_topic(path,uid,tid,body.model_dump(exclude_unset=True))
    @app.delete('/topics/{tid}',status_code=204,tags=['Topics'])
    def delete_topic(tid: int,uid: int=Depends(current_user)):
        service.delete_topic(path,uid,tid); return Response(status_code=204)
    @app.get('/progress',tags=['Progress'])
    def progress(uid: int=Depends(current_user)): return service.progress(path,uid)
    @app.post('/reports',status_code=202,tags=['Reports'])
    def request_report(uid: int=Depends(current_user)):
        job=jobs.enqueue(path,uid); worker.notify(); return job
    @app.get('/reports',tags=['Reports'])
    def reports(uid: int=Depends(current_user)): return jobs.list_jobs(path,uid)
    @app.get('/reports/{jid}',tags=['Reports'])
    def report_status(jid: int,uid: int=Depends(current_user)): return jobs.public(jobs.get(path,uid,jid))
    @app.get('/reports/{jid}/download',tags=['Reports'],response_class=FileResponse)
    def report_download(jid: int,uid: int=Depends(current_user)):
        job=jobs.get(path,uid,jid)
        if job['status']!='completed': raise HTTPException(409,'Report is not ready.')
        artifact=directory/f'report-{jid}.pdf'
        if not artifact.is_file(): raise HTTPException(404,'Report file not found; request a new report.')
        return FileResponse(artifact,media_type='application/pdf',filename=f'studyflow-report-{jid}.pdf')
    return app

app = create_app()
