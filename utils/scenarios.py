import os

from dotenv import load_dotenv

from pages.book_in_page import BookInPage
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from pages.profile_page import ProfilePage
from utils.start_page import (
    current_screen_name,
    ensure_dashboard_start,
    warn_wrong_screen,
)

load_dotenv()


def run_login_scenario(driver):
    login = LoginPage(driver)
    actual_screen = current_screen_name(driver)
    if actual_screen != "Sesi Berakhir":
        if actual_screen in ("Welcome", "Login"):
            recovery = "lanjutkan ke form login dan autentikasi"
        else:
            recovery = (
                "buka Profil, logout sampai Sesi Berakhir, lalu lanjutkan login"
            )
        warn_wrong_screen(actual_screen, "Sesi Berakhir", recovery)

    if not (
        login.is_session_ended(timeout=1)
        or login.is_welcome_loaded(timeout=1)
        or login.is_loaded(timeout=1)
    ):
        dashboard = ensure_dashboard_start(driver)
        dashboard.open_profile()
        ProfilePage(driver).logout()

    if login.is_session_ended(timeout=5):
        login.continue_after_session_ended()

    if login.is_welcome_loaded(timeout=5):
        login.open_login_form()

    assert login.is_loaded(timeout=15), "Login form did not appear"

    email = os.getenv("LOGIN_EMAIL")
    password = os.getenv("LOGIN_PASSWORD")
    if not email or not password:
        raise RuntimeError("LOGIN_EMAIL and LOGIN_PASSWORD must be configured")

    login.login(email, password)
    login.wait_for_login_to_finish()
    assert DashboardPage(driver).is_loaded(timeout=15), (
        "Login did not return to the dashboard"
    )


def run_logout_scenario(driver):
    dashboard = ensure_dashboard_start(driver)
    profile = ProfilePage(driver)

    dashboard.open_profile()
    assert profile.is_loaded(timeout=15), "Profile page did not open from dashboard"
    profile.logout()

    assert LoginPage(driver).is_session_ended(timeout=5), (
        "Logout should stop at the session-ended screen"
    )


def run_inspection_scenario(driver):
    ensure_dashboard_start(driver)
    BookInPage(driver).run_inspection()
