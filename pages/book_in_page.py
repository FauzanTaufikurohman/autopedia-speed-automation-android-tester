import xml.etree.ElementTree as ET

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from pages.book_in.required_form import RequiredForm
from pages.book_in.checklist import InspectionChecklist
from pages.book_in.seller_information import SellerInformation
from pages.book_in.vehicle_details import VehicleDetails
from utils.ai_ui_agent import OpenAIUIAgent


class BookInPage:
    APP_ID = RequiredForm.APP_ID
    BOOK_IN_MENU = (AppiumBy.XPATH, "//*[@text='Book In']")
    BOOK_IN_SEE = (AppiumBy.ID, APP_ID + "mediator_tv_item_mediator_title_see")
    LEAD_CARD = (AppiumBy.ID, APP_ID + "main_card_item")
    START_INSPECTION = (AppiumBy.ID, APP_ID + "main_card_action_swipe")
    START_TRANSITION_TIMEOUT = 10
    STATUS_IDS = {
        APP_ID + "main_tv_detail_status",
    }

    def __init__(self, driver, timeout=15):
        self.driver = driver
        self.timeout = timeout
        self.ai = OpenAIUIAgent()

    def _title(self):
        for resource_id in (
            "main_tv_detail_name",
            "main_tv_label_toolbar_summary",
            "main_tv_label_summary",
        ):
            for element in self.driver.find_elements(
                AppiumBy.ID, self.APP_ID + resource_id
            ):
                try:
                    title = element.text.strip()
                except StaleElementReferenceException:
                    continue
                if title:
                    return title
        return ""

    def _recover(self, goal):
        decision = self.ai.assist(self.driver, goal)
        if decision:
            print(
                "AI UI recovery: {} / {}".format(
                    decision["screen"], decision["action"]
                ),
                flush=True,
            )
        return decision

    def _recover_inspection_flow(self):
        decision = self._recover(
            "Within the Book In inspection flow, resolve the visible data "
            "decision and continue until Inspection Checklist is shown. Stay "
            "inside Book In. Do not submit. If a photo upload service failure "
            "is visible, stop."
        )
        return bool(decision and decision["action"] != "done")

    def open_first_lead(self):
        self.driver.find_element(*self.BOOK_IN_MENU).click()
        wait = WebDriverWait(
            self.driver,
            self.timeout,
            ignored_exceptions=(StaleElementReferenceException,),
        )
        wait.until(
            lambda driver: any(
                item.is_displayed()
                for item in driver.find_elements(*self.BOOK_IN_SEE)
            )
            or any(
                item.is_displayed()
                for item in driver.find_elements(*self.LEAD_CARD)
            )
        )
        see = next(
            (
                item
                for item in self.driver.find_elements(*self.BOOK_IN_SEE)
                if item.is_displayed() and item.is_enabled()
            ),
            None,
        )
        if see:
            see.click()
        leads = wait.until(
            lambda driver: [
                item
                for item in driver.find_elements(*self.LEAD_CARD)
                if item.is_displayed() and item.is_enabled()
            ]
            or False
        )
        for index in range(len(leads)):
            current_leads = [
                item
                for item in self.driver.find_elements(*self.LEAD_CARD)
                if item.is_displayed() and item.is_enabled()
            ]
            if index >= len(current_leads):
                break
            current_leads[index].click()
            self._wait_for_title("Detail Leads")
            status = self._lead_status()
            self._start_inspection()
            try:
                WebDriverWait(self.driver, self.START_TRANSITION_TIMEOUT).until(
                    lambda _: self._inspection_start_detected(status)
                )
                return status
            except TimeoutException:
                print(
                    "PERINGATAN: lead ke-{} tidak merespons swipe; "
                    "mencoba lead berikutnya.".format(index + 1),
                    flush=True,
                )
                self.driver.back()
                wait.until(
                    lambda driver: any(
                        item.is_displayed()
                        for item in driver.find_elements(*self.LEAD_CARD)
                    )
                )

        raise AssertionError(
            "No visible Book In lead accepted the inspection swipe"
        )

    def _wait_for_title(self, title):
        WebDriverWait(self.driver, self.timeout).until(
            lambda _: self._title() == title
        )

    def _lead_status(self):
        root = ET.fromstring(self.driver.page_source)
        values = [
            node.attrib.get("text", "").strip()
            for node in root.iter()
            if node.attrib.get("resource-id", "") in self.STATUS_IDS
            and node.attrib.get("text", "").strip()
        ]
        return tuple(values) or None

    def _inspection_start_detected(self, initial_status):
        title = self._title()
        if title in (
            InspectionChecklist.TITLE,
            "Seller Information",
            "Unit Kendaraan",
        ):
            return True
        if self._missing_data_prompt_visible():
            return True
        if title == "Detail Leads":
            return False
        status = self._lead_status()
        return status is not None and status != initial_status

    def _missing_data_prompt_visible(self):
        labels = self.driver.find_elements(
            AppiumBy.ID, self.APP_ID + "common_tv_label"
        )
        buttons = self.driver.find_elements(
            AppiumBy.ID, self.APP_ID + "common_btn_normal_accept"
        )
        return any(
            element.text.strip() == "Data Belum Lengkap"
            for element in labels
        ) or any(element.text.strip() == "Edit Data" for element in buttons)

    def _start_inspection(self):
        handle = WebDriverWait(self.driver, self.timeout).until(
            EC.visibility_of_element_located(self.START_INSPECTION)
        )
        track = self.driver.find_element(
            AppiumBy.ID, self.APP_ID + "main_card_action_swipe_container"
        )
        start = handle.rect
        bounds = track.rect
        self.driver.execute_script(
            "mobile: dragGesture",
            {
                "startX": start["x"] + start["width"] // 2,
                "startY": start["y"] + start["height"] // 2,
                "endX": bounds["x"] + bounds["width"] - 8,
                "endY": start["y"] + start["height"] // 2,
            },
        )

    def _complete_missing_data(self):
        title = self._title()
        if title in ("Seller Information", "Unit Kendaraan"):
            self._complete_seller_and_vehicle(title)
            return True

        try:
            WebDriverWait(self.driver, 3).until(
                lambda _: self._missing_data_prompt_visible()
            )
        except TimeoutException:
            return False

        self.driver.find_element(
            AppiumBy.XPATH, "//*[@text='Edit Data']"
        ).click()
        self._wait_for_title("Seller Information")
        self._complete_seller_and_vehicle("Seller Information")
        return True

    def _complete_seller_and_vehicle(self, title):
        if title == "Seller Information":
            SellerInformation(
                self.driver, self.timeout, self._recover, self.ai
            ).complete()
            title = self._title()
        if title == "Unit Kendaraan":
            VehicleDetails(
                self.driver, self.timeout, self._recover, self.ai
            ).complete()
        self._wait_for_title("Detail Leads")

    def run_inspection(self):
        initial_status = self.open_first_lead()
        for _ in range(8):
            title = self._title()
            if title == InspectionChecklist.TITLE:
                break

            if title == "Detail Leads":
                self._start_inspection()
                try:
                    WebDriverWait(self.driver, self.timeout).until(
                        lambda _: self._inspection_start_detected(
                            initial_status
                        )
                    )
                except TimeoutException:
                    if self._recover_inspection_flow():
                        continue
                    raise AssertionError(
                        "Inspection did not open after the swipe; current "
                        "title={!r}, lead status={!r}".format(
                            self._title(), self._lead_status()
                        )
                    )
                continue

            if (
                title in ("Seller Information", "Unit Kendaraan")
                or self._missing_data_prompt_visible()
            ):
                if not self._complete_missing_data():
                    if self._recover_inspection_flow():
                        continue
                    raise AssertionError(
                        "Book In decision screen was visible but not handled"
                    )
                if self._title() == "Detail Leads":
                    decision_status = self._lead_status()
                    if decision_status is not None:
                        initial_status = decision_status
                continue

            if self._recover_inspection_flow():
                continue
            raise AssertionError(
                "Unexpected Book In screen before inspection: {!r}".format(
                    title
                )
            )
        else:
            raise AssertionError(
                "Book In decision flow did not reach the inspection checklist"
            )

        InspectionChecklist(self.driver, self.timeout, self.ai).complete()
        WebDriverWait(self.driver, self.timeout).until(
            lambda _: self._lead_status() not in (None, initial_status)
        )
        final_status = self._lead_status()
        if final_status is None or final_status == initial_status:
            raise AssertionError("The lead status did not change")
