from lab.canary import StickyRouter

SESSIONS = [f"ticket-{i}" for i in range(200)]


def test_open_sessions_keep_cohort_when_percent_grows():
    router = StickyRouter()
    router.set_percent(5)
    first = {s: router.assign(s) for s in SESSIONS}
    for percent in (25, 50, 100):
        router.set_percent(percent)
        assert {s: router.assign(s) for s in SESSIONS} == first
    assert router.assign("new-session") == "canary"  # tỉ lệ mới chỉ áp cho session mới


def test_abort_drains_canary_and_sends_new_sessions_to_stable():
    router = StickyRouter()
    router.set_percent(50)
    first = {s: router.assign(s) for s in SESSIONS}
    drain = router.abort()
    assert drain and drain == sorted(s for s, c in first.items() if c == "canary")
    assert router.assign(drain[0]) == "canary"
    router.set_percent(100)
    assert router.assign("after-abort") == "stable"
