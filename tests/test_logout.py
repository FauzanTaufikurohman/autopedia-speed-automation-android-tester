from utils.scenarios import run_logout_scenario


def test_logout_stops_at_session_ended(driver):
    run_logout_scenario(driver)
