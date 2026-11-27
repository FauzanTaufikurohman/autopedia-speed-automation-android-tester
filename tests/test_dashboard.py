def test_dashboard_is_start_page(start_page):
    assert start_page.is_loaded(timeout=5), "Dashboard start page did not load"

    start_page.open_home()

    assert start_page.is_loaded(timeout=5), "Home navigation did not show dashboard"