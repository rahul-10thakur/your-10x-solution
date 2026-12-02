"""Idempotent demo data. Use only on a local demonstration database."""
import os
from pathlib import Path
from . import db, service
EMAIL='demo@example.test'
PASSWORD='StudyFlowDemo123!'
def seed(path):
    db.initialize(path)
    try: user=service.register(path,EMAIL,PASSWORD)
    except service.Conflict:
        uid=service.authenticate(path,EMAIL,PASSWORD)
        if uid is None: raise RuntimeError('Demo email exists with a different password; use a fresh demo database.')
    else: uid=user['id']
    samples=[('Cloud Computing','2026-12-07',[('Cloud service models',True),('IAM',True),('Cloud data security',False)]),('Information Retrieval','2026-12-10',[('Web crawlers',True),('Index compression',False),('Ranking models',False)])]
    for name,exam_date,topics in samples:
        try: s=service.create_subject(path,uid,name,exam_date)
        except service.Conflict: s=next(s for s in service.list_subjects(path,uid) if s['name'].lower()==name.lower())
        for title,completed in topics:
            try: service.create_topic(path,uid,s['id'],title,completed)
            except service.Conflict: pass
    return uid
if __name__=='__main__':
    seed(Path(os.environ.get('STUDYFLOW_DB','data/studyflow.sqlite3')))
    print(f'Demo account: {EMAIL} / {PASSWORD} (public sample only). Dates are illustrative.')
