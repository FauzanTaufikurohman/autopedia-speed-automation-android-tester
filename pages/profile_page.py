from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class ProfilePage:
    LOGOUT_BUTTON = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/main_btn_logout",
    )
    LOGOUT_CONFIRM_TITLE = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/common_tv_label",
    )
    LOGOUT_CONFIRM_BUTTON = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/common_btn_decline",
    )
    SESSION_ENDED_TITLE = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/common_tv_label",
    )
    SESSION_ENDED_LOGIN_BUTTON = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/common_btn_normal_accept",
    )

    def __init__(self, driver, timeout=15):
        self.driver = driver
        self.timeout = timeout

    def is_loaded(self, timeout=3):
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(self.LOGOUT_BUTTON)
            )
            return True
        except TimeoutException:
            return False

    def logout(self):
        WebDriverWait(self.driver, self.timeout).until(
            EC.element_to_be_clickable(self.LOGOUT_BUTTON)
        ).click()
        WebDriverWait(self.driver, self.timeout).until(
            EC.text_to_be_present_in_element(
                self.LOGOUT_CONFIRM_TITLE, "Anda Yakin Keluar?"
            )
        )
        WebDriverWait(self.driver, self.timeout).until(
            EC.text_to_be_present_in_element(
                self.LOGOUT_CONFIRM_BUTTON, "Ya, Keluar"
            )
        )
        self.driver.find_element(*self.LOGOUT_CONFIRM_BUTTON).click()
        WebDriverWait(self.driver, self.timeout).until(
            EC.text_to_be_present_in_element(
                self.SESSION_ENDED_TITLE, "Sesi Berakhir"
            )
        )
        WebDriverWait(self.driver, self.timeout).until(
            EC.text_to_be_present_in_element(
                self.SESSION_ENDED_LOGIN_BUTTON, "Masuk"
            )
        )
        self.driver.find_element(*self.SESSION_ENDED_LOGIN_BUTTON).click()

