
from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class DashboardPage:
    HOME_MARKER = (AppiumBy.ID, "com.autopedia.inspector.dev:id/main_tv_menu")
    HOME_NAV = (AppiumBy.ID, "com.autopedia.inspector.dev:id/nav_home")
    PROFILE_NAV = (AppiumBy.ID, "com.autopedia.inspector.dev:id/nav_profile")
    PROFILE_MARKER = (AppiumBy.ID, "com.autopedia.inspector.dev:id/main_btn_logout")

    def __init__(self, driver, timeout=15):
        self.driver = driver
        self.timeout = timeout

    def is_loaded(self, timeout=3):
        def dashboard_visible(driver):
            home_markers = driver.find_elements(*self.HOME_MARKER)
            if any(element.is_displayed() for element in home_markers):
                return True

            home_navigation = driver.find_elements(*self.HOME_NAV)
            profile_markers = driver.find_elements(*self.PROFILE_MARKER)
            return any(
                element.is_displayed() for element in home_navigation
            ) and not any(element.is_displayed() for element in profile_markers)

        try:
            WebDriverWait(self.driver, timeout).until(dashboard_visible)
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

