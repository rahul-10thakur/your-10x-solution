import sqlite3
from . import db, auth

class Conflict(Exception): pass
class NotFound(Exception): pass


def register(path, email, password):
    hashed = auth.hash_password(password)
    with db.connect(path) as conn:
        try:
            cursor = conn.execute('INSERT INTO users(email,password_hash) VALUES (?,?)', (email, hashed))
        except sqlite3.IntegrityError as exc:
            raise Conflict('Email already registered.') from exc
        return {'id': cursor.lastrowid, 'email': email}


def authenticate(path, email, password):
    with db.connect(path) as conn:
        row = conn.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
    if row and auth.verify_password(password, row['password_hash']):
        return row['id']
    return None


def subject(conn, uid, sid):
    row = conn.execute('SELECT id,name,exam_date FROM subjects WHERE id=? AND user_id=?', (sid,uid)).fetchone()
    if row is None: raise NotFound('Subject not found.')
    return dict(row)


def create_subject(path, uid, name, exam_date):
    with db.connect(path) as conn:
        try:
            cur = conn.execute('INSERT INTO subjects(user_id,name,exam_date) VALUES (?,?,?)', (uid,name,exam_date))
        except sqlite3.IntegrityError as exc:
            raise Conflict('A subject with that name already exists.') from exc
        return subject(conn,uid,cur.lastrowid)


def list_subjects(path, uid):
    with db.connect(path) as conn:
        return [dict(r) for r in conn.execute('SELECT id,name,exam_date FROM subjects WHERE user_id=? ORDER BY exam_date,id',(uid,))]


def get_subject(path, uid, sid):
    with db.connect(path) as conn: return subject(conn,uid,sid)


def update_subject(path, uid, sid, changes):
    with db.connect(path) as conn:
        old = subject(conn,uid,sid)
        try:
            conn.execute('UPDATE subjects SET name=?,exam_date=? WHERE id=? AND user_id=?',
                         (changes.get('name',old['name']),changes.get('exam_date',old['exam_date']),sid,uid))
        except sqlite3.IntegrityError as exc:
            raise Conflict('A subject with that name already exists.') from exc
        return subject(conn,uid,sid)


def delete_subject(path, uid, sid):
    with db.connect(path) as conn:
        if not conn.execute('DELETE FROM subjects WHERE id=? AND user_id=?',(sid,uid)).rowcount:
            raise NotFound('Subject not found.')


def topic(conn, uid, tid):
    row = conn.execute('''SELECT t.id,t.subject_id,t.title,t.completed FROM topics t JOIN subjects s ON s.id=t.subject_id
                          WHERE t.id=? AND s.user_id=?''',(tid,uid)).fetchone()
    if row is None: raise NotFound('Topic not found.')
    return {**dict(row),'completed':bool(row['completed'])}


def create_topic(path, uid, sid, title, completed):
    with db.connect(path) as conn:
        subject(conn,uid,sid)
        try:
            cur = conn.execute('INSERT INTO topics(subject_id,title,completed) VALUES (?,?,?)',(sid,title,int(completed)))
        except sqlite3.IntegrityError as exc:
            raise Conflict('A topic with that title already exists in this subject.') from exc
        return topic(conn,uid,cur.lastrowid)


def list_topics(path, uid, sid):
    with db.connect(path) as conn:
        subject(conn,uid,sid)
        return [{**dict(r),'completed':bool(r['completed'])} for r in conn.execute('SELECT * FROM topics WHERE subject_id=? ORDER BY id',(sid,))]


def update_topic(path, uid, tid, changes):
    with db.connect(path) as conn:
        old = topic(conn,uid,tid)
        try:
            conn.execute('UPDATE topics SET title=?,completed=? WHERE id=? AND subject_id IN (SELECT id FROM subjects WHERE user_id=?)',
                         (changes.get('title',old['title']),int(changes.get('completed',old['completed'])),tid,uid))
        except sqlite3.IntegrityError as exc:
            raise Conflict('A topic with that title already exists in this subject.') from exc
        return topic(conn,uid,tid)


def delete_topic(path, uid, tid):
    with db.connect(path) as conn:
        if not conn.execute('DELETE FROM topics WHERE id=? AND subject_id IN (SELECT id FROM subjects WHERE user_id=?)',(tid,uid)).rowcount:
            raise NotFound('Topic not found.')


def progress(path, uid):
    with db.connect(path) as conn:
        rows = conn.execute('''SELECT s.id,s.name,s.exam_date,COUNT(t.id) total_topics,
            COALESCE(SUM(t.completed),0) completed_topics FROM subjects s
            LEFT JOIN topics t ON t.subject_id=s.id WHERE s.user_id=? GROUP BY s.id ORDER BY s.exam_date,s.id''',(uid,)).fetchall()
    subjects=[]
    for r in rows:
        total=r['total_topics']; done=r['completed_topics']
        subjects.append({'id':r['id'],'name':r['name'],'exam_date':r['exam_date'],'total_topics':total,
            'completed_topics':done,'pending_topics':total-done,'progress_percent':round(done*100/total,2) if total else 0})
    total_topics=sum(s['total_topics'] for s in subjects); completed=sum(s['completed_topics'] for s in subjects)
    return {'total_subjects':len(subjects),'total_topics':total_topics,'completed_topics':completed,
        'pending_topics':total_topics-completed,'progress_percent':round(completed*100/total_topics,2) if total_topics else 0,'subjects':subjects}
