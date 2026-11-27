from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from appium.webdriver.common.appiumby import AppiumBy

from pages.book_in.required_form import RequiredForm


class SellerInformation:
    TITLE = "Seller Information"
    NEXT_TITLE = "Unit Kendaraan"

    def __init__(self, driver, timeout=15, recover=None, ai=None):
        self.driver = driver
        self.timeout = timeout
        self.form = RequiredForm(driver, timeout, ai)
        self.recover = recover

    def _screen_title(self):
        for locator in (
            (AppiumBy.ID, RequiredForm.APP_ID + "main_tv_label_summary"),
            (
                AppiumBy.ID,
                RequiredForm.APP_ID + "main_tv_label_toolbar_summary",
            ),
        ):
            for element in self.driver.find_elements(*locator):
                if element.text.strip():
                    return element.text.strip()
        return ""

    def _recover_unexpected_screen(self):
        if self.recover:
            self.recover(
                "Complete Seller Information and continue to Unit Kendaraan"
            )
        title = self._screen_title()
        if title not in (self.TITLE, self.NEXT_TITLE):
            raise AssertionError(
                "Seller Information moved to an unknown screen: " + title
            )
        return title

    def _select_city_with_location_fallback(self):
        try:
            self.form.selectors.select(
                "Pilih Kota",
                force=True,
                container_id=RequiredForm.APP_ID + "main_et_city",
                label="Kota",
            )
        except AssertionError as error:
            if "No options available" not in str(error):
                raise
            self.form.selectors.select(
                "Pilih CP Area",
                force=True,
                preferred="CP Jabodetabek",
            )
            self.form.selectors.select(
                "Pilih Provinsi",
                force=True,
                preferred="Dki Jakarta",
            )
            self.form.selectors.select(
                "Pilih Kota",
                force=True,
                container_id=RequiredForm.APP_ID + "main_et_city",
                label="Kota",
            )

    def complete(self):
        for _ in range(4):
            self.form.fill(self.form.scan_required())
            self.form.hide_keyboard()
            self.driver.find_element(
                AppiumBy.ID, RequiredForm.APP_ID + "main_btn_next"
            ).click()
            try:
                WebDriverWait(self.driver, self.timeout).until(
                    lambda driver: self._screen_title() == self.NEXT_TITLE
                    or bool(self.form.validation_errors())
                )
            except TimeoutException:
                if self._recover_unexpected_screen() == self.NEXT_TITLE:
                    return

            if self._screen_title() == self.NEXT_TITLE:
                return

            errors = self.form.validation_errors()
            print(
                "PERINGATAN: Selanjutnya ditolak; memindai ulang field required "
                "setelah scroll.",
                flush=True,
            )
            self.form.scroll("down")
            fields = self.form.scan_required()
            corrected = self.form.fill(fields, errors)
            if any("Kota must be filled" in error for error in errors):
                self._select_city_with_location_fallback()
                corrected = True
            if not corrected:
                raise AssertionError(
                    "Seller Information validation failed: "
                    + ", ".join(errors)
                )

        raise AssertionError(
            "Seller Information remains incomplete: "
            + ", ".join(self.form.validation_errors())
        )
