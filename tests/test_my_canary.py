from lab.canary import StickyRouter


def test_ramp_keeps_open_sessions_in_original_cohort():
    router = StickyRouter()
    router.set_percent(5)
    ticket = next(f"ticket-{i}" for i in range(100) if 5 <= router.bucket(f"ticket-{i}") < 25)
    assert router.assign(ticket) == "stable"
    router.set_percent(25)
    assert router.assign(ticket) == "stable"
    router.end_session(ticket)
    assert router.assign(ticket) == "canary"


def test_abort_drains_existing_canaries_and_routes_new_sessions_to_stable():
    router = StickyRouter()
    router.set_percent(100)
    assert router.assign("z") == router.assign("a") == "canary"
    assert router.abort() == ["a", "z"]
    assert router.canary_percent == 0
    router.set_percent(100)
    assert router.assign("new") == "stable"
    assert router.assign("a") == "canary"
    router.end_session("a")
    assert router.abort() == ["z"]
