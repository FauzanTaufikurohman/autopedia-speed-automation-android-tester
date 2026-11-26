from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class LoginPage:
    EMAIL_CONTAINER = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/auth_til_login_email",
    )
    PASSWORD_CONTAINER = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/auth_til_login_password",
    )
    LOGIN_BUTTON = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/auth_btn_login_action",
    )
    FORGOT_PASSWORD_BUTTON = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/auth_btn_forget_password",
    )
    SESSION_ENDED_TITLE = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/common_tv_label",
    )
    SESSION_ENDED_LOGIN_BUTTON = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/common_btn_normal_accept",
    )
    WELCOME_TITLE = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/auth_tv_login_label",
    )
    WELCOME_START_BUTTON = (
        AppiumBy.ID,
        "com.autopedia.inspector.dev:id/auth_btn_login_action",
    )
    AUTOFILL_OVERLAY = (AppiumBy.ID, "android:id/autofill_dataset_picker")
    EDIT_TEXT = (AppiumBy.CLASS_NAME, "android.widget.EditText")

    def __init__(self, driver, timeout=15):
        self.driver = driver
        self.timeout = timeout

    def is_loaded(self, timeout=3):
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(self.EMAIL_CONTAINER)
            )
            return True
        except TimeoutException:
            return False

    def is_session_ended(self, timeout=3):
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.text_to_be_present_in_element(
                    self.SESSION_ENDED_TITLE, "Sesi Berakhir"
                )
            )
            return True
        except TimeoutException:
            return False

    def is_welcome_loaded(self, timeout=3):
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.text_to_be_present_in_element(
                    self.WELCOME_TITLE, "Hallo! Selamat Datang"
                )
            )
            return True
        except TimeoutException:
            return False

    def open_login_form(self):
        WebDriverWait(self.driver, self.timeout).until(
            EC.text_to_be_present_in_element(
                self.WELCOME_START_BUTTON, "Mulai Sekarang"
            )
        )
        self.driver.find_element(*self.WELCOME_START_BUTTON).click()
        WebDriverWait(self.driver, self.timeout).until(
            EC.visibility_of_element_located(self.EMAIL_CONTAINER)
        )

    def dismiss_autofill_overlay(self):
        if self.driver.find_elements(*self.AUTOFILL_OVERLAY):
            self.driver.back()

    def continue_after_session_ended(self):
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
        if self.is_welcome_loaded(timeout=5):
            self.open_login_form()
        else:
            WebDriverWait(self.driver, self.timeout).until(
                EC.visibility_of_element_located(self.EMAIL_CONTAINER)
            )

    def _field(self, container_locator):
        self.dismiss_autofill_overlay()
        container = WebDriverWait(self.driver, self.timeout).until(
            EC.visibility_of_element_located(container_locator)
        )
        return container.find_element(*self.EDIT_TEXT)

    def login(self, email, password):
        email_field = self._field(self.EMAIL_CONTAINER)
        email_field.clear()
        email_field.send_keys(email)

        password_field = self._field(self.PASSWORD_CONTAINER)
        password_field.clear()
        password_field.send_keys(password)

        WebDriverWait(self.driver, self.timeout).until(
            EC.element_to_be_clickable(self.LOGIN_BUTTON)
        ).click()

    def wait_for_login_to_finish(self, timeout=20):
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.invisibility_of_element_located(self.EMAIL_CONTAINER)
            )
        except TimeoutException as error:
            raise AssertionError(
                "Login form remained visible after submitting credentials"
            ) from error
