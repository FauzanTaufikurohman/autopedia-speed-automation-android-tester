from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.support.ui import WebDriverWait

from pages.book_in.required_form import RequiredForm


class VehicleDetails:
    TITLE = "Unit Kendaraan"

    def __init__(self, driver, timeout=15, recover=None, ai=None):
        self.driver = driver
        self.timeout = timeout
        self.form = RequiredForm(driver, timeout, ai)
        self.recover = recover

    def _title(self):
        for locator in (
            "main_tv_label_toolbar_summary",
            "main_tv_label_summary",
        ):
            elements = self.driver.find_elements(
                AppiumBy.ID, RequiredForm.APP_ID + locator
            )
            for element in elements:
                try:
                    title = element.text.strip()
                except StaleElementReferenceException:
                    continue
                if title:
                    return title
        return ""

    def _recover_unexpected_screen(self):
        if self.recover:
            self.recover(
                "Complete required vehicle details and continue to the next "
                "Book In screen"
            )
        title = self._title()
        if title == self.TITLE:
            return title
        if title:
            return title
        raise AssertionError("Vehicle details moved to a screen with no title")

    def complete(self):
        for _ in range(4):
            self.form.fill(self.form.scan_required())
            self.form.hide_keyboard()
            self.driver.find_element(
                AppiumBy.ID, RequiredForm.APP_ID + "main_btn_next"
            ).click()
            try:
                WebDriverWait(self.driver, self.timeout).until(
                    lambda driver: self._title() != self.TITLE
                    or bool(self.form.validation_errors())
                )
            except TimeoutException:
                if self._recover_unexpected_screen() != self.TITLE:
                    return

            if self.form.selectors.confirm_save_if_needed():
                WebDriverWait(self.driver, self.timeout).until(
                    lambda driver: self._title() != self.TITLE
                    or bool(self.form.validation_errors())
                )
            if self._title() != self.TITLE:
                return

            errors = self.form.validation_errors()
            print(
                "PERINGATAN: Simpan ditolak; memindai ulang field required "
                "setelah scroll.",
                flush=True,
            )
            self.form.scroll("down")
            fields = self.form.scan_required()
            rejected = [
                field["label"]
                for field in fields
                if self.form.has_validation_error(field, errors)
            ]
            if rejected:
                self.form.assist(
                    "The app rejected these required fields: {}. Find and tap "
                    "one matching input so the local tester can correct its "
                    "value. Do not submit or edit other fields.".format(
                        ", ".join(rejected)
                    ),
                    max_actions=1,
                )
            if not self.form.fill(fields, errors):
                raise AssertionError(
                    "Vehicle details remain incomplete after scrolling: "
                    + ", ".join(errors)
                )

        raise AssertionError(
            "Vehicle details remain incomplete: "
            + ", ".join(self.form.validation_errors())
        )
