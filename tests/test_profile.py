from pages.profile_page import ProfilePage


def test_profile_opens_from_start_page(driver, start_page):
    profile = ProfilePage(driver)

    start_page.open_profile()

    assert profile.is_loaded(timeout=15), "Profile page did not open from dashboard"
