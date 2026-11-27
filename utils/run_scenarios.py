import argparse

from utils.driver import create_driver
from utils.scenarios import (
    run_inspection_scenario,
    run_login_scenario,
    run_logout_scenario,
)


SCENARIOS = {
    "1": ("Login", run_login_scenario),
    "2": ("Logout", run_logout_scenario),
    "3": ("Book In inspection", run_inspection_scenario),
}


def parse_sequence(value):
    scenario_ids = [part.strip() for part in value.split(",")]
    if not scenario_ids or any(not item for item in scenario_ids):
        raise argparse.ArgumentTypeError(
            "Use comma-separated scenario numbers, for example 1,2"
        )
    unknown = [item for item in scenario_ids if item not in SCENARIOS]
    if unknown:
        raise argparse.ArgumentTypeError(
            "Unknown scenario number(s): {}".format(", ".join(unknown))
        )
    return scenario_ids


def main():
    parser = argparse.ArgumentParser(
        description="Run selected mobile scenarios in the given order."
    )
    parser.add_argument(
        "sequence",
        type=parse_sequence,
        help="Scenario numbers, for example 1,2 or 1,3,2",
    )
    args = parser.parse_args()

    driver = create_driver()
    try:
        for scenario_id in args.sequence:
            name, run = SCENARIOS[scenario_id]
            print("Starting scenario {}: {}".format(scenario_id, name))
            run(driver)
            print("Completed scenario {}: {}".format(scenario_id, name))
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
