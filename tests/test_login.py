from utils.scenarios import run_login_scenario


def test_login_from_session_ended(driver):
    run_login_scenario(driver)
