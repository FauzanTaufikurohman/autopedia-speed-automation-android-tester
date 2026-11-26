import os

from dotenv import load_dotenv
import pytest

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from pages.profile_page import ProfilePage

load_dotenv()


def test_profile_logout_and_superuser_login(driver):
    login = LoginPage(driver)
    dashboard = DashboardPage(driver)
    profile = ProfilePage(driver)

    start_email = os.getenv("LOGIN_EMAIL")
    start_password = os.getenv("LOGIN_PASSWORD")
    superuser_email = os.getenv("SUPERUSER_EMAIL")
    superuser_password = os.getenv("SUPERUSER_PASSWORD")
    if not superuser_email or not superuser_password:
        pytest.fail("SUPERUSER_EMAIL and SUPERUSER_PASSWORD must be configured")

    login.dismiss_autofill_overlay()

    if login.is_session_ended(timeout=10):
        login.continue_after_session_ended()

    if login.is_welcome_loaded(timeout=5):
        login.open_login_form()

    if login.is_loaded(timeout=5):
        if not start_email or not start_password:
            pytest.fail(
                "LOGIN_EMAIL and LOGIN_PASSWORD are required to start from login"
            )
        login.login(start_email, start_password)
        login.wait_for_login_to_finish()

    if profile.is_loaded(timeout=5):
        dashboard.open_home()

    assert dashboard.is_loaded(timeout=15), (
        "Expected an authenticated dashboard before opening profile"
    )
    dashboard.open_profile()
    assert profile.is_loaded(timeout=15), "Profile page did not open from bottom nav"

    profile.logout()
    if login.is_welcome_loaded(timeout=5):
        login.open_login_form()
    assert login.is_loaded(timeout=15), "Login form did not appear after logout"

    login.login(superuser_email, superuser_password)
    login.wait_for_login_to_finish()
    assert dashboard.is_loaded(timeout=15), (
        "Superuser login did not reach the dashboard"
    )