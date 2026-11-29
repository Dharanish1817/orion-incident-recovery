from app import permitted
def test_allowed():
    assert permitted("demo-worker","simulate_restart","simulate_restart")
def test_denied():
    assert not permitted("production","simulate_restart","simulate_restart")
    assert not permitted("demo-worker","simulate_restart",None)

def test_no_action_or_wrong_runbook():
    assert not permitted("demo-worker","none","none")
    assert not permitted("demo-worker","simulate_restart","none")
    assert not permitted("DEMO-WORKER","simulate_restart","simulate_restart")
