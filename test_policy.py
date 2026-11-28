from app import permitted
def test_allowed():
    assert permitted("demo-worker","simulate_restart","simulate_restart")
def test_denied():
    assert not permitted("production","simulate_restart","simulate_restart")
    assert not permitted("demo-worker","simulate_restart",None)
