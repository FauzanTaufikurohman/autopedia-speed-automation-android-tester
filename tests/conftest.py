import pytest

from utils.start_page import ensure_dashboard_start
from utils.driver import create_driver


@pytest.fixture(scope="function")
def driver():
    mobile_driver = create_driver()
    try:
        yield mobile_driver
    finally:
        mobile_driver.quit()


@pytest.fixture(scope="function")
def start_page(driver):
    return ensure_dashboard_start(driver)