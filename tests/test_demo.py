import time
from fastapi.testclient import TestClient
from app.main import create_app
from app.seed import seed, EMAIL, PASSWORD


def test_readme_demo(tmp_path):
    path = tmp_path / "demo.sqlite3"
    seed(path)
    with TestClient(create_app(path)) as client:
        assert client.get("/docs").status_code == 200
        response = client.post("/auth/login", json={"email": EMAIL, "password": PASSWORD})
        assert response.status_code == 200
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
        subjects = client.get("/subjects", headers=headers).json()
        assert len(subjects) == 2
        before = client.get("/progress", headers=headers).json()["progress_percent"]
        topics = client.get(f"/subjects/{subjects[0]['id']}/topics", headers=headers).json()
        topic = next(item for item in topics if not item["completed"])
        assert client.patch(f"/topics/{topic['id']}", headers=headers, json={"completed": True}).status_code == 200
        assert client.get("/progress", headers=headers).json()["progress_percent"] > before
        response = client.post("/reports", headers=headers)
        assert response.status_code == 202
        job_id = response.json()["id"]
        for _ in range(100):
            status = client.get(f"/reports/{job_id}", headers=headers).json()["status"]
            if status in ("completed", "failed"):
                break
            time.sleep(0.1)
        assert status == "completed"
        response = client.get(f"/reports/{job_id}/download", headers=headers)
        assert response.status_code == 200
        assert response.content.startswith(b"%PDF-")
