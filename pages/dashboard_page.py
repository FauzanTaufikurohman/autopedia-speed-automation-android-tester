
from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class DashboardPage:
    HOME_MARKER = (AppiumBy.ID, "com.autopedia.inspector.dev:id/main_tv_menu")
    HOME_NAV = (AppiumBy.ID, "com.autopedia.inspector.dev:id/nav_home")
    PROFILE_NAV = (AppiumBy.ID, "com.autopedia.inspector.dev:id/nav_profile")

    def __init__(self, driver, timeout=15):
        self.driver = driver
        self.timeout = timeout

    def is_loaded(self, timeout=3):
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(self.HOME_MARKER)
            )
            return True
        except TimeoutException:
            return False

    def open_profile(self):
        WebDriverWait(self.driver, self.timeout).until(
            EC.element_to_be_clickable(self.PROFILE_NAV)
        ).click()

    def open_home(self):
        WebDriverWait(self.driver, self.timeout).until(
            EC.element_to_be_clickable(self.HOME_NAV)
        ).click()

