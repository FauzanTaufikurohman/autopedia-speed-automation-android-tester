import pytest

from utils.driver import create_driver


@pytest.fixture(scope="function")
def driver():
    mobile_driver = create_driver()
    try:
        yield mobile_driver
    finally:
        mobile_driver.quit()