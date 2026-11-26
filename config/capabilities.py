import os
from dotenv import load_dotenv
from appium.options.android import UiAutomator2Options

load_dotenv()


def get_appium_server():
    return os.getenv("APPIUM_SERVER", "http://127.0.0.1:4723")


def _required_env(name, fallback=None):
    value = os.getenv(name) or (os.getenv(fallback) if fallback else None)
    if not value:
        raise RuntimeError(
            "Required environment variable '{}' is not set".format(name)
        )
    return value


def get_android_options():
    capabilities = {
        "platformName": "Android",
        "appium:automationName": "UiAutomator2",
        "appium:deviceName": os.getenv("DEVICE_NAME", "Android"),
        "appium:udid": _required_env("DEVICE_UDID", "DEVICE_UUID"),
        "appium:appPackage": _required_env("APP_PACKAGE"),
        "appium:appActivity": _required_env("APP_ACTIVITY"),
        "appium:noReset": True,
        "appium:newCommandTimeout": 120,
        "appium:ignoreHiddenApiPolicyError": True,
    }

    return UiAutomator2Options().load_capabilities(capabilities)