from appium import webdriver

from config.capabilities import get_android_options, get_appium_server


def create_driver():
    driver = webdriver.Remote(
        command_executor=get_appium_server(),
        options=get_android_options(),
    )
    driver.implicitly_wait(0)
    return driver