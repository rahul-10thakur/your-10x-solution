from app.db import connect, init_db
from app.auth import hash_password

EMAIL = "demo@example.test"
PASSWORD = "StudyFlowDemo123!"

def seed():
    init_db()
    with connect() as c:
        row = c.execute("SELECT id FROM users WHERE email=?", (EMAIL,)).fetchone()
        if row: user_id = row["id"]
        else:
            cur = c.execute("INSERT INTO users(email,password_hash) VALUES (?,?)", (EMAIL,hash_password(PASSWORD)))
            user_id = cur.lastrowid
        samples = [("Neural Networks", [("Perceptron",1),("Backpropagation",1),("CNN",0)]),("Database Systems",[("SQL",1),("Normalization",0),("Transactions",0)])]
        for name, topics in samples:
            c.execute("INSERT OR IGNORE INTO subjects(user_id,name,exam_date) VALUES (?,?,?)",(user_id,name,"2027-01-15"))
            subject_id = c.execute("SELECT id FROM subjects WHERE user_id=? AND name=?",(user_id,name)).fetchone()["id"]
            for title, done in topics:
                c.execute("INSERT OR IGNORE INTO topics(subject_id,title,completed) VALUES (?,?,?)",(subject_id,title,done))
    return user_id

if __name__ == "__main__": seed()
