import json
import random
import time
import xml.etree.ElementTree as ET

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class FormSelectors:
    DROPDOWN_CONTAINERS = {
        "Pilih CP Area": "main_et_cp_area",
        "Pilih Provinsi": "main_et_province",
        "Pilih Kota": "main_et_city",
        "Pilih Brand": "main_et_brand",
        "Pilih Model": "main_et_model",
        "Pilih Tipe": "main_et_type",
        "Pilih Kategori": "main_et_category",
        "Pilih CC": "main_et_cc",
        "Pilih Kursi": "main_et_seat",
        "Pilih Transmisi": "main_et_transmission",
        "Pilih Status Kepemilikan": "main_et_seller_type",
        "Pilih Masa Berlaku STNK": "main_et_stnk_validity",
    }
    LABEL = "common_tv_label"
    SAVE = "common_btn_submit"
    DATE_PICKER = "common_date_picker"
    DATE_MONTH = "common_month_year"
    DATE_NEXT_MONTH = "common_card_next"
    DATE_DAY = "exFourDayText"
    SAVE_CONFIRMATION = "Opss, Anda Yakin!"

    def __init__(self, form, timeout=15):
        self.form = form
        self.driver = form.driver
        self.timeout = timeout
        self.app_id = form.APP_ID

    def _locator(self, resource_id):
        return AppiumBy.ID, self.app_id + resource_id

    def _is_open(self, titles):
        return bool(self.driver.find_elements(*self._locator(self.SAVE))) and any(
            item.text.strip() in titles
            for item in self.driver.find_elements(*self._locator(self.LABEL))
        )

    def _date_is_open(self):
        return any(
            item.is_displayed()
            for item in self.driver.find_elements(*self._locator(self.DATE_PICKER))
        )

    def _options(self):
        root = ET.fromstring(self.driver.page_source)
        parents = {child: parent for parent in root.iter() for child in parent}
        options = []
        for node in root.iter():
            if not node.attrib.get("resource-id", "").endswith(self.LABEL):
                continue
            text = node.attrib.get("text", "").strip()
            if not text:
                continue
            ancestor = parents.get(node)
            while ancestor is not None:
                if ancestor.attrib.get("resource-id", "").endswith("common_rv"):
                    options.append(text)
                    break
                ancestor = parents.get(ancestor)
        return options

    def _field_text(self, hint, container_id=None):
        if container_id and container_id.startswith("label:"):
            return self.form.value(hint, container_id)[1]
        if container_id:
            containers = self.driver.find_elements(AppiumBy.ID, container_id)
            fields = [
                field
                for container in containers
                for field in container.find_elements(
                    AppiumBy.XPATH, ".//android.widget.EditText"
                )
            ]
        else:
            fields = self.driver.find_elements(
                *self.form._xpath_for_hint(hint)
            )
        return (fields[0].get_attribute("text") or "").strip() if fields else ""

    def _select_date(self, hint, container_id):
        month = WebDriverWait(self.driver, self.timeout).until(
            EC.visibility_of_element_located(self._locator(self.DATE_MONTH))
        ).text.strip()
        self.driver.find_element(*self._locator(self.DATE_NEXT_MONTH)).click()
        WebDriverWait(self.driver, self.timeout).until(
            lambda driver: driver.find_element(
                *self._locator(self.DATE_MONTH)
            ).text.strip()
            != month
        )
        day = random.randint(10, 28)
        self.driver.find_element(
            AppiumBy.XPATH,
            "//*[@resource-id={} and @text={}]/..".format(
                json.dumps(self.app_id + self.DATE_DAY), json.dumps(str(day))
            ),
        ).click()
        self.driver.find_element(*self._locator(self.SAVE)).click()
        WebDriverWait(self.driver, self.timeout).until(
            lambda driver: not self._date_is_open()
            and self.form.is_filled(hint, self._field_text(hint, container_id))
        )

    def select(self, hint, force=False, preferred=None, container_id=None, label=""):
        if self._date_is_open():
            return self._select_date(hint, container_id)

        titles = {hint, hint.replace("Pilih ", ""), label} - {""}
        value = ""
        if not self._is_open(titles):
            field, value = self.form.value(hint, container_id)
            if field is None:
                self.form.assist(
                    "Find the required field {} and bring it into view".format(
                        label or hint
                    )
                )
                field, value = self.form.value(hint, container_id)
            if field is None:
                raise AssertionError("Required field is missing: {}".format(hint))
            if self.form.is_filled(hint, value) and not force:
                return

            target_id = container_id or (
                self.app_id + self.DROPDOWN_CONTAINERS[hint]
            )
            field = self.form._scroll_above_footer(hint, target_id, field)
            label_locator = target_id.startswith("label:")
            containers = (
                []
                if label_locator
                else self.driver.find_elements(AppiumBy.ID, target_id)
            )
            if not containers and not label_locator:
                self.form.assist(
                    "Locate and open the {} required selector".format(
                        label or hint
                    )
                )
                if self._is_open(titles) or self._date_is_open():
                    containers = []
                else:
                    containers = self.driver.find_elements(AppiumBy.ID, target_id)
            if (
                not containers
                and not label_locator
                and not self._is_open(titles)
                and not self._date_is_open()
            ):
                raise AssertionError(
                    "Required selector is not visible: {}".format(hint)
                )
            if containers:
                container = containers[0]
            else:
                container = None
            try:
                if container is not None:
                    container.find_element(
                        AppiumBy.ID, self.app_id + "common_iv_label"
                    ).click()
                elif not self._is_open(titles) and not self._date_is_open():
                    self.form.value(hint, target_id)[0].click()
            except NoSuchElementException:
                self.form.value(hint, target_id)[0].click()

        if self._date_is_open():
            return self._select_date(hint, container_id)

        deadline = time.time() + max(self.timeout, 30)
        options = []
        while time.time() < deadline:
            if self._is_open(titles):
                options = self._options()
            if options:
                break
            time.sleep(0.5)
        if not options:
            self.form.assist(
                "Inspect the open {} selector, choose one visible option, "
                "and save it".format(label or hint)
            )
            if self._date_is_open():
                return self._select_date(hint, container_id)
            value = self._field_text(hint, container_id)
            if self.form.is_filled(hint, value):
                return
            if self._is_open(titles):
                options = self._options()
        if not options:
            raise AssertionError("No options available for required field: " + hint)

        eligible_options = options
        if force and value in options:
            eligible_options = [option for option in options if option != value]
        if not eligible_options:
            raise AssertionError(
                "No alternative options available for required field: " + hint
            )
        if preferred in eligible_options:
            selected = preferred
        elif self.form.ai and self.form.ai.enabled:
            selected = self.form.ai.choose_option(
                label or hint, hint, eligible_options
            )
        else:
            selected = random.choice(eligible_options)
        self.driver.find_element(
            AppiumBy.XPATH,
            "//*[@resource-id='{}{}' and @text={}]".format(
                self.app_id, self.LABEL, json.dumps(selected)
            ),
        ).click()
        buttons = self.driver.find_elements(*self._locator(self.SAVE))
        if buttons:
            buttons[0].click()
        WebDriverWait(self.driver, self.timeout).until(
            lambda driver: self.form.is_filled(
                hint, self._field_text(hint, container_id)
            )
        )

    def confirm_save_if_needed(self):
        if not any(
            item.text.strip() == self.SAVE_CONFIRMATION
            for item in self.driver.find_elements(*self._locator(self.LABEL))
        ):
            return False
        button = WebDriverWait(self.driver, self.timeout).until(
            EC.element_to_be_clickable((AppiumBy.XPATH, "//*[@text='Ya, Simpan']"))
        )
        button.click()
        time.sleep(5)
        return True
