from app import seed, service


def test_seed_idempotent(tmp_path):
    path=tmp_path/'demo.sqlite3'
    uid=seed.seed(path)
    assert seed.seed(path)==uid
    p=service.progress(path,uid)
    assert p['total_subjects']==2 and p['total_topics']==6 and p['progress_percent']==50
