"""Test riêng cho StickyRouter (B1): canary giữ nguyên bundle theo session."""

from lab.canary import StickyRouter

SIDS = [f"ticket-{i}" for i in range(300)]


def test_ramp_keeps_existing_sessions():
    r = StickyRouter()
    r.set_percent(5)
    first = {s: r.assign(s) for s in SIDS}
    # Phải có session nằm trong vùng 5..49: nếu assign bốc thăm lại theo tỉ lệ mới, chúng sẽ nhảy sang canary.
    movable = [s for s in SIDS if 5 <= r.bucket(s) < 50]
    assert movable
    for pct in (25, 50):
        r.set_percent(pct)
        for _ in range(3):  # nhiều lượt hội thoại
            assert {s: r.assign(s) for s in SIDS} == first
    new = [f"new-{i}" for i in range(300)]
    for s in new:
        assert r.assign(s) == ("canary" if r.bucket(s) < 50 else "stable")


def test_abort_drains_and_routes_new_to_stable():
    r = StickyRouter()
    r.set_percent(50)
    cohorts = {s: r.assign(s) for s in SIDS}
    canary = sorted(s for s, c in cohorts.items() if c == "canary")
    assert canary
    drain = r.abort()
    assert drain == canary
    assert r.aborted and r.canary_percent == 0
    newcomers = [f"after-{i}" for i in range(200) if StickyRouter().bucket(f"after-{i}") < 50]
    assert newcomers and all(r.assign(s) == "stable" for s in newcomers)
    assert all(r.assign(s) == "canary" for s in canary)  # session cũ không đổi giữa chừng


def test_end_session_releases_assignment():
    r = StickyRouter()
    r.set_percent(100)
    assert r.assign("a") == "canary"
    r.end_session("a")
    assert "a" not in r.assignments
    r.set_percent(0)
    assert r.assign("a") == "stable"
