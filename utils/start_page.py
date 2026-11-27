import os

from appium.webdriver.common.appiumby import AppiumBy
from dotenv import load_dotenv
from selenium.common.exceptions import (
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from pages.profile_page import ProfilePage

load_dotenv()


def current_screen_name(driver):
    login = LoginPage(driver)
    if login.is_session_ended(timeout=0.5):
        return "Sesi Berakhir"
    if login.is_welcome_loaded(timeout=0.5):
        return "Welcome"
    if login.is_loaded(timeout=0.5):
        return "Login"
    if DashboardPage(driver).is_loaded(timeout=0.5):
        return "Beranda"
    if ProfilePage(driver).is_loaded(timeout=0.5):
        return "Profil"
    if any(
        element.text.strip() == "Anda Yakin Keluar?"
        for element in driver.find_elements(
            AppiumBy.ID, "com.autopedia.inspector.dev:id/common_tv_label"
        )
    ):
        return "Konfirmasi keluar"
    for locator in (
        (AppiumBy.ID, "com.autopedia.inspector.dev:id/main_tv_detail_name"),
        (AppiumBy.ID, "com.autopedia.inspector.dev:id/main_tv_label_toolbar_summary"),
        (AppiumBy.ID, "com.autopedia.inspector.dev:id/main_toolbar_label"),
        (AppiumBy.ID, "com.autopedia.inspector.dev:id/main_tv_label_summary"),
    ):
        for element in driver.find_elements(*locator):
            title = element.text.strip()
            if title:
                return title
    return "Halaman lain/tidak dikenali"


def warn_wrong_screen(actual, expected, recovery):
    print(
        'PERINGATAN: halaman saat ini "{}"; skenario mengharapkan "{}". '
        "Pemulihan: {}.".format(actual, expected, recovery),
        flush=True,
    )


def _restart_app(driver):
    package = os.getenv("APP_PACKAGE")
    if not package:
        raise RuntimeError("APP_PACKAGE is required to restart the app")
    driver.terminate_app(package)
    driver.activate_app(package)


def ensure_dashboard_start(driver):
    login = LoginPage(driver)
    dashboard = DashboardPage(driver)
    profile = ProfilePage(driver)

    actual_screen = current_screen_name(driver)
    if actual_screen != "Beranda":
        warn_wrong_screen(
            actual_screen,
            "Beranda",
            "kembali ke Beranda melalui Home, tombol Back di aplikasi, atau "
            "Android Back, lalu login jika sesi berakhir",
        )

    for _ in range(10):
        login.dismiss_autofill_overlay()
        screen_before_back = current_screen_name(driver)

        exit_title = driver.find_elements(
            AppiumBy.ID, "com.autopedia.inspector.dev:id/common_tv_label"
        )
        if any(element.text.strip() == "Anda Yakin Keluar?" for element in exit_title):
            warn_wrong_screen(
                "Konfirmasi keluar",
                "Beranda",
                "pilih Ya, Keluar untuk meninggalkan dialog dan melanjutkan pemulihan",
            )
            exit_button = (
                AppiumBy.ID,
                "com.autopedia.inspector.dev:id/common_btn_decline",
            )
            WebDriverWait(driver, 10).until(
                EC.text_to_be_present_in_element(exit_button, "Ya, Keluar")
            )
            WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable(exit_button)
            ).click()
            WebDriverWait(driver, 10).until(
                lambda current_driver: not any(
                    element.text.strip() == "Anda Yakin Keluar?"
                    for element in current_driver.find_elements(
                        AppiumBy.ID, "com.autopedia.inspector.dev:id/common_tv_label"
                    )
                )
            )
            continue

        if dashboard.is_loaded(timeout=1):
            return dashboard

        if profile.is_loaded(timeout=1):
            dashboard.open_home()
            continue

        if login.is_session_ended(timeout=1):
            login.continue_after_session_ended()
            continue

        if login.is_welcome_loaded(timeout=1):
            login.open_login_form()
            continue

        if login.is_loaded(timeout=1):
            email = os.getenv("LOGIN_EMAIL")
            password = os.getenv("LOGIN_PASSWORD")
            if not email or not password:
                raise RuntimeError(
                    "LOGIN_EMAIL and LOGIN_PASSWORD are required when the app "
                    "starts logged out"
                )
            login.login(email, password)
            login.wait_for_login_to_finish()
            continue

        back_buttons = []
        for back_id in ("main_card_back", "main_btn_back"):
            back_buttons.extend(
                driver.find_elements(
                    AppiumBy.ID, "com.autopedia.inspector.dev:id/" + back_id
                )
            )
        back_button = None
        for button in back_buttons:
            try:
                if button.is_displayed() and button.is_enabled():
                    back_button = button
                    break
            except StaleElementReferenceException:
                continue
        if back_button is not None:
            back_button.click()
        else:
            driver.back()
        try:
            WebDriverWait(driver, 2).until(
                lambda current_driver: (
                    current_screen_name(current_driver) != screen_before_back
                )
            )
        except TimeoutException:
            warn_wrong_screen(
                screen_before_back,
                "Beranda",
                "kembali tidak mengubah halaman; membuka ulang aplikasi",
            )
            _restart_app(driver)

    raise AssertionError(
        "Could not reach the dashboard start page after launching the app"
    )
