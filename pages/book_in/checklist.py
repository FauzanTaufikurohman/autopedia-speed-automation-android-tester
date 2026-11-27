import json
import re
import time
import xml.etree.ElementTree as ET

from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait

from pages.book_in.photo_upload import PhotoUpload
from pages.book_in.required_form import RequiredForm


class InspectionChecklist:
    TITLE = "Inspection Checklist"
    ITEM_LABEL = "main_tv_label"
    ITEM_CARD = "common_card_checklist"
    CONDITION_LABEL = "common_tv_label"
    CONDITION_RADIO = "common_rb"
    NEXT_BUTTON = "main_btn_next"

    def __init__(self, driver, timeout=15, ai=None):
        self.driver = driver
        self.timeout = timeout
        self.ai = ai
        self.app_id = RequiredForm.APP_ID

    def _root(self):
        return ET.fromstring(self.driver.page_source)

    def _progress(self):
        for node in self._root().iter():
            match = re.fullmatch(
                r"\s*(\d+)\s+dari\s+(\d+)\s*",
                node.attrib.get("text", ""),
                flags=re.IGNORECASE,
            )
            if match:
                return int(match.group(1)), int(match.group(2))
        raise AssertionError("Inspection checklist progress is not visible")

    def _visible_items(self):
        items = {}
        for node in self._root().iter():
            if not node.attrib.get("resource-id", "").endswith(self.ITEM_LABEL):
                continue
            match = re.fullmatch(
                r"\s*(\d+)\.\s*(.+?)\s*",
                node.attrib.get("text", ""),
            )
            if match:
                number = int(match.group(1))
                label = match.group(2).strip()
                if number in items and items[number] != label:
                    raise AssertionError(
                        "Checklist item number has conflicting labels: {}".format(
                            number
                        )
                    )
                items[number] = label
        return items

    def _scroll_locator(self):
        root = self._root()
        parents = {child: parent for parent in root.iter() for child in parent}
        candidates = []
        for node in root.iter():
            if node.attrib.get("scrollable") != "true":
                continue
            if not any(
                child.attrib.get("resource-id", "").endswith(self.ITEM_CARD)
                for child in node.iter()
            ):
                continue
            depth = 0
            ancestor = parents.get(node)
            while ancestor is not None:
                depth += 1
                ancestor = parents.get(ancestor)
            candidates.append((depth, node))

        if not candidates:
            raise AssertionError("Scrollable inspection checklist was not found")
        node = min(candidates, key=lambda item: item[0])[1]
        resource_id = node.attrib.get("resource-id", "")
        if resource_id:
            return AppiumBy.ID, resource_id
        return (
            AppiumBy.XPATH,
            "//*[@scrollable='true' and @bounds={} and @class={}]".format(
                json.dumps(node.attrib.get("bounds", "")),
                json.dumps(node.attrib.get("class", "")),
            ),
        )

    def _scroll(self, direction):
        elements = self.driver.find_elements(*self._scroll_locator())
        if not elements:
            raise AssertionError("Checklist scroll container is no longer visible")
        return bool(
            self.driver.execute_script(
                "mobile: scrollGesture",
                {
                    "elementId": elements[0].id,
                    "direction": direction,
                    "percent": 0.65,
                },
            )
        )

    def _scroll_to_edge(self, direction):
        for _ in range(70):
            before = self._visible_items()
            self._scroll(direction)
            after = self._visible_items()
            if before == after:
                return
        raise AssertionError(
            "Could not reach the {} of the inspection checklist".format(
                direction
            )
        )

    def _collect_items(self, total=None):
        items = {}
        self._scroll_to_edge("up")
        if 1 not in self._visible_items():
            raise AssertionError("Could not return to the first checklist item")

        expected = set(range(1, total + 1)) if total else None
        scan_limit = total + 2 if total else 70
        for _ in range(scan_limit):
            before = self._visible_items()
            items.update(before)
            if expected is not None and expected.issubset(items):
                break
            self._scroll("down")
            after = self._visible_items()
            items.update(after)
            if expected is not None and expected.issubset(items):
                break
            if before == after:
                break
        else:
            raise AssertionError("Could not finish scanning checklist items")

        if expected is None:
            if not items:
                raise AssertionError("No numbered checklist items were found")
            expected = set(range(1, max(items) + 1))

        missing = sorted(expected - set(items))
        if missing:
            raise AssertionError(
                "Could not scan every checklist item; missing: {}".format(
                    ", ".join(map(str, missing[:10]))
                )
            )

        self._scroll_to_edge("up")
        return {number: items[number] for number in sorted(expected)}

    @staticmethod
    def _bounds_tuple(bounds):
        match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds or "")
        return tuple(map(int, match.groups())) if match else None

    @staticmethod
    def _element_bounds(element):
        rect = element.rect
        return (
            rect["x"],
            rect["y"],
            rect["x"] + rect["width"],
            rect["y"] + rect["height"],
        )

    def _row_control(self, parents, label_node, control_id):
        ancestor = parents.get(label_node)
        while ancestor is not None:
            controls = [
                node
                for node in ancestor.iter()
                if node.attrib.get("resource-id", "").endswith(control_id)
            ]
            if len(controls) == 1:
                target = self._bounds_tuple(controls[0].attrib.get("bounds", ""))
                if target is None:
                    return None
                for element in self.driver.find_elements(
                    AppiumBy.ID, self.app_id + control_id
                ):
                    if self._element_bounds(element) == target:
                        return element
                return None
            if len(controls) > 1:
                return None
            ancestor = parents.get(ancestor)
        return None

    def _item_card(self, number):
        root = self._root()
        parents = {child: parent for parent in root.iter() for child in parent}
        for node in root.iter():
            if not node.attrib.get("resource-id", "").endswith(self.ITEM_LABEL):
                continue
            match = re.fullmatch(
                r"\s*(\d+)\.\s*(.+?)\s*", node.attrib.get("text", "")
            )
            if match and int(match.group(1)) == number:
                return self._row_control(parents, node, self.ITEM_CARD)
        return None

    def _bring_item_into_view(self, number):
        for _ in range(12):
            card = self._item_card(number)
            if card is not None and card.is_displayed():
                return card
            before = self._visible_items()
            self._scroll("down")
            after = self._visible_items()
            if before == after:
                break
        raise AssertionError(
            "Checklist item {} is not visible".format(number)
        )

    def _condition_options(self):
        root = self._root()
        parents = {
            child: parent for parent in root.iter() for child in parent
        }
        options = []
        for node in root.iter():
            if not node.attrib.get("resource-id", "").endswith(
                self.CONDITION_LABEL
            ):
                continue
            text = node.attrib.get("text", "").strip()
            ancestor = parents.get(node)
            in_recycler = False
            while ancestor is not None:
                if ancestor.attrib.get("resource-id", "").endswith("common_rv"):
                    in_recycler = True
                    break
                ancestor = parents.get(ancestor)
            if in_recycler and text and text not in options:
                options.append(text)
        return options

    def _choose_condition(self, label, options):
        if self.ai and self.ai.enabled:
            choice = self.ai.choose_option(
                label,
                "Pilih Kondisi",
                options,
            )
            if choice not in options:
                raise RuntimeError("AI returned a condition not shown in the UI")
            return choice
        if "Bagus" in options:
            return "Bagus"
        raise AssertionError("No safe default condition is available")

    def _option_radio(self, option):
        root = self._root()
        parents = {child: parent for parent in root.iter() for child in parent}
        for node in root.iter():
            if (
                node.attrib.get("resource-id", "").endswith(self.CONDITION_LABEL)
                and node.attrib.get("text", "").strip() == option
            ):
                radio = self._row_control(parents, node, self.CONDITION_RADIO)
                if radio is not None and radio.is_displayed():
                    return radio
        raise AssertionError(
            "The condition option has no unique visible control: {}".format(
                option
            )
        )

    def _select_item(self, number, label, choice, progress):
        card = self._bring_item_into_view(number)
        card.click()
        deadline = time.time() + self.timeout
        options = []
        while time.time() < deadline:
            options = self._condition_options()
            if options:
                break
            time.sleep(0.25)
        if not options:
            raise AssertionError(
                "Condition selector did not open for checklist item {}".format(
                    number
                )
            )
        if choice not in options:
            choice = self._choose_condition(label, options)

        self._option_radio(choice).click()
        WebDriverWait(self.driver, self.timeout).until(
            lambda _: (
                self._progress()[0] == progress + 1
                and not self._condition_options()
            )
        )

    def _complete_condition_rows(self, target_count):
        progress, total = self._progress()
        if total < 0 or progress > total:
            raise AssertionError("Checklist progress is invalid")
        if total == 0:
            items = self._collect_items()
            total = max(items)
            target_count = total if target_count == 0 else min(target_count, total)
        else:
            target_count = min(target_count, total)
            items = None
        if progress >= target_count:
            return

        if items is None:
            items = self._collect_items(target_count)
        first_card = self._bring_item_into_view(progress + 1)
        first_card.click()
        options = []
        for _ in range(self.timeout * 4):
            options = self._condition_options()
            if options:
                break
            time.sleep(0.25)
        if not options:
            raise AssertionError("Could not read inspection condition options")
        self.driver.back()
        WebDriverWait(self.driver, self.timeout).until(
            lambda _: not self._condition_options()
        )

        labels = [
            {"key": "item_{}".format(number), "label": items[number]}
            for number in range(progress + 1, target_count + 1)
        ]
        if self.ai and self.ai.enabled:
            choices = self.ai.map_checklist_conditions(labels, options)
        else:
            if "Bagus" not in options:
                raise AssertionError(
                    "AI is disabled and Bagus is not a visible condition"
                )
            choices = {item["key"]: "Bagus" for item in labels}

        for number in range(progress + 1, target_count + 1):
            self._select_item(
                number,
                items[number],
                choices["item_{}".format(number)],
                progress,
            )
            progress += 1

    def _ensure_tabs_visible(self):
        outer = self.driver.find_elements(
            AppiumBy.ID, self.app_id + "main_cl_container"
        )
        for _ in range(12):
            if not outer:
                break
            if not self.driver.execute_script(
                "mobile: scrollGesture",
                {
                    "elementId": outer[0].id,
                    "direction": "up",
                    "percent": 0.7,
                },
            ):
                break
        for _ in range(10):
            tabs = self.driver.find_elements(
                AppiumBy.ID, self.app_id + "main_tab"
            )
            if tabs and tabs[0].is_displayed():
                return
            outer = self.driver.find_elements(
                AppiumBy.ID, self.app_id + "main_cl_container"
            )
            if not outer:
                break
            if not self.driver.execute_script(
                "mobile: scrollGesture",
                {
                    "elementId": outer[0].id,
                    "direction": "up",
                    "percent": 0.7,
                },
            ):
                break
        raise AssertionError("Book In tabs are not visible")

    def _select_tab(self, label):
        self._ensure_tabs_visible()
        label_xpath = "//*[@text={}]".format(json.dumps(label))
        tab_parent_xpath = label_xpath + "/.."
        for _ in range(8):
            tabs = self.driver.find_elements(AppiumBy.XPATH, label_xpath)
            if tabs:
                parents = self.driver.find_elements(
                    AppiumBy.XPATH, tab_parent_xpath
                )
                if not parents:
                    raise AssertionError(
                        "Tab control is not available: {}".format(label)
                    )
                parents[0].click()
                WebDriverWait(self.driver, self.timeout).until(
                    lambda _: any(
                        tab.get_attribute("selected") == "true"
                        for tab in self.driver.find_elements(
                            AppiumBy.XPATH, label_xpath
                        )
                    )
                )
                return
            containers = self.driver.find_elements(
                AppiumBy.ID, self.app_id + "main_tab"
            )
            if not containers:
                break
            if not self.driver.execute_script(
                "mobile: scrollGesture",
                {
                    "elementId": containers[0].id,
                    "direction": "right",
                    "percent": 0.6,
                },
            ):
                break
        raise AssertionError("Book In tab is not visible: {}".format(label))

    def _complete_required_tab(self, label):
        self._select_tab(label)
        form = RequiredForm(self.driver, self.timeout, self.ai)
        fields = form.scan_required()
        if not fields:
            raise AssertionError(
                "No required form fields were found in tab {}".format(label)
            )
        form.fill(fields)
        form.hide_keyboard()

        missing = []
        for field in form.scan_required():
            _, value = form.value(field["hint"], field["container_id"])
            if not form.is_filled(field["hint"], value):
                missing.append(field["label"])
        if missing:
            raise AssertionError(
                "Required fields remain empty in {}: {}".format(
                    label, ", ".join(missing)
                )
            )

    def complete(self):
        self._complete_condition_rows(5)
        self._select_tab("Kelengkapan")
        _, equipment_total = self._progress()
        self._complete_condition_rows(equipment_total)
        self._complete_required_tab("Biaya Lain-Lain")
        self._complete_required_tab("Ringkasan")
        self._select_tab("Photo")
        PhotoUpload(self.driver, self.timeout).complete()

        button = WebDriverWait(self.driver, self.timeout).until(
            lambda driver: next(
                (
                    element
                    for element in driver.find_elements(
                        AppiumBy.ID, self.app_id + self.NEXT_BUTTON
                    )
                    if element.is_displayed() and element.is_enabled()
                ),
                False,
            )
        )
        button.click()
