import base64
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support.ui import WebDriverWait

from pages.book_in.required_form import RequiredForm


class PhotoUpload:
    PHOTO_LABEL = "main_tv_label"
    UPLOAD_CARD = "main_ic_upload"
    SELECT_BUTTON = "mediator_card_select"
    GALLERY_BUTTON = "mediator_card_galery"
    UPLOAD_FAILURE_TEXT = "belum diupload ke service"
    REMOTE_IMAGE = "/sdcard/Pictures/book_in_inspection.jpg"
    IMAGE_NAME = "book_in_inspection.jpg"

    def __init__(self, driver, timeout=15, image_path=None):
        self.driver = driver
        self.timeout = timeout
        self.app_id = RequiredForm.APP_ID
        self.image_path = image_path or (
            Path(__file__).resolve().parents[2]
            / "tests"
            / "assets"
            / self.IMAGE_NAME
        )

    def _root(self):
        return ET.fromstring(self.driver.page_source)

    def _progress(self):
        for node in self._root().iter():
            if not node.attrib.get("resource-id", "").endswith("main_tv_step"):
                continue
            match = re.fullmatch(
                r"\s*(\d+)\s+dari\s+(\d+)\s*",
                node.attrib.get("text", ""),
                flags=re.IGNORECASE,
            )
            if match:
                return int(match.group(1)), int(match.group(2))
        raise AssertionError("Photo upload progress is not visible")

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

    def _visible_rows(self):
        root = self._root()
        parents = {child: parent for parent in root.iter() for child in parent}
        rows = {}
        for label in root.iter():
            if not label.attrib.get("resource-id", "").endswith(self.PHOTO_LABEL):
                continue
            text = label.attrib.get("text", "").strip()
            if not re.fullmatch(r"Foto\s+.+", text, flags=re.IGNORECASE):
                continue
            ancestor = parents.get(label)
            row = None
            while ancestor is not None:
                uploads = [
                    node
                    for node in ancestor.iter()
                    if node.attrib.get("resource-id", "").endswith(
                        self.UPLOAD_CARD
                    )
                ]
                if len(uploads) == 1:
                    row = ancestor
                    upload = uploads[0]
                    break
                if len(uploads) > 1:
                    break
                ancestor = parents.get(ancestor)
            if row is None:
                continue
            required = any(
                node.attrib.get("resource-id", "").endswith(
                    ("common_tv_required", "main_tv_required")
                )
                and node.attrib.get("text", "").strip() == "*"
                for node in row.iter()
            )
            filenames = [
                node.attrib.get("text", "").strip()
                for node in row.iter()
                if node.attrib.get("resource-id", "").endswith(
                    "mediator_tv_filename"
                )
                and node.attrib.get("text", "").strip()
            ]
            upload_failed = any(
                self.UPLOAD_FAILURE_TEXT in filename.casefold()
                for filename in filenames
            )
            result = {
                "label": text,
                "required": required,
                "filled": bool(filenames) and not upload_failed,
                "upload_failed": upload_failed,
                "bounds": upload.attrib.get("bounds", ""),
            }
            if text in rows and rows[text] != result:
                raise AssertionError(
                    "Photo slot has conflicting UI rows: {}".format(text)
                )
            rows[text] = result
        return rows

    def _scroll_locator(self):
        root = self._root()
        parents = {child: parent for parent in root.iter() for child in parent}
        candidates = []
        for node in root.iter():
            if node.attrib.get("scrollable") != "true":
                continue
            descendants = list(node.iter())
            has_photo_label = any(
                child.attrib.get("resource-id", "").endswith(self.PHOTO_LABEL)
                and re.fullmatch(
                    r"Foto\s+.+",
                    child.attrib.get("text", "").strip(),
                    flags=re.IGNORECASE,
                )
                for child in descendants
            )
            has_upload_control = any(
                child.attrib.get("resource-id", "").endswith(self.UPLOAD_CARD)
                for child in descendants
            )
            if not has_photo_label or not has_upload_control:
                continue
            depth = 0
            ancestor = parents.get(node)
            while ancestor is not None:
                depth += 1
                ancestor = parents.get(ancestor)
            candidates.append((depth, node))

        if not candidates:
            raise AssertionError("Scrollable photo list was not found")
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
            raise AssertionError("Photo list scroll container is not visible")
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

    @staticmethod
    def _rows_signature(rows):
        return tuple(
            sorted(
                (
                    label,
                    row["bounds"],
                    row["filled"],
                    row.get("upload_failed", False),
                )
                for label, row in rows.items()
            )
        )

    def _scroll_to_edge(self, direction):
        for _ in range(30):
            before = self._rows_signature(self._visible_rows())
            self._scroll(direction)
            after = self._rows_signature(self._visible_rows())
            if before == after:
                return
        raise AssertionError(
            "Could not reach the {} of the photo list".format(direction)
        )

    def _collect_rows(self, total):
        self._scroll_to_edge("up")
        rows = {}

        for _ in range(30):
            before = self._visible_rows()
            rows.update(before)
            self._scroll("down")
            after = self._visible_rows()
            rows.update(after)
            if self._rows_signature(before) == self._rows_signature(after):
                break
        else:
            raise AssertionError("Could not finish scanning the photo list")

        if not rows:
            raise AssertionError(
                "No photo upload slots were found while scanning the Photo tab"
            )
        if len(rows) > total:
            raise AssertionError("Photo slots exceed the progress total")

        self._scroll_to_edge("up")
        return rows

    def _upload_control(self, label):
        row = self._visible_rows().get(label)
        if row is None:
            return None
        target = self._bounds_tuple(row["bounds"])
        if target is None:
            raise AssertionError(
                "Photo upload control has no usable bounds: {}".format(label)
            )
        for element in self.driver.find_elements(
            AppiumBy.ID, self.app_id + self.UPLOAD_CARD
        ):
            if self._element_bounds(element) == target:
                return element
        return None

    def _bring_into_view(self, label):
        for _ in range(30):
            control = self._upload_control(label)
            if control is not None and control.is_displayed():
                return control
            before = self._rows_signature(self._visible_rows())
            self._scroll("down")
            after = self._rows_signature(self._visible_rows())
            if before == after:
                break
        raise AssertionError("Photo slot is not visible: {}".format(label))

    def _push_image(self):
        if not self.image_path.is_file():
            raise FileNotFoundError(
                "Generated inspection image is missing: {}".format(
                    self.image_path
                )
            )
        image = self.image_path.read_bytes()
        self.driver.push_file(
            self.REMOTE_IMAGE,
            base64.b64encode(image).decode("ascii"),
        )

    def _picker_is_open(self):
        source = self.driver.page_source
        return "Baru-baru ini" in source or "Recent" in source

    def _gallery_tile(self):
        root = self._root()
        parents = {child: parent for parent in root.iter() for child in parent}
        filename_nodes = [
            node
            for node in root.iter()
            if self.IMAGE_NAME.lower()
            in " ".join(
                (
                    node.attrib.get("text", ""),
                    node.attrib.get("content-desc", ""),
                    node.attrib.get("resource-id", ""),
                )
            ).lower()
        ]
        clickable_nodes = []
        for node in filename_nodes:
            candidate = node
            while candidate is not None:
                if candidate.attrib.get("clickable") == "true":
                    clickable_nodes.append(candidate)
                    break
                candidate = parents.get(candidate)
            if candidate is None:
                clickable_nodes.append(node)
        if not clickable_nodes:
            image_nodes = [
                node
                for node in root.iter()
                if "ImageView" in node.attrib.get("class", "")
                and node.attrib.get("bounds")
            ]
            for node in image_nodes:
                candidate = node
                while candidate is not None:
                    if candidate.attrib.get("clickable") == "true":
                        clickable_nodes.append(candidate)
                        break
                    candidate = parents.get(candidate)
            unique_bounds = {
                node.attrib.get("bounds"): node for node in clickable_nodes
            }
            if len(unique_bounds) != 1:
                raise AssertionError(
                    "Generated image cannot be identified uniquely in gallery"
                )
            clickable_nodes = list(unique_bounds.values())

        target = self._bounds_tuple(clickable_nodes[0].attrib.get("bounds", ""))
        target_text = clickable_nodes[0].attrib.get("text", "")
        if target_text == self.IMAGE_NAME:
            for element in self.driver.find_elements(
                AppiumBy.XPATH,
                "//*[@text={}]".format(json.dumps(self.IMAGE_NAME)),
            ):
                if self._element_bounds(element) == target:
                    return element
        for element in self.driver.find_elements(
            AppiumBy.XPATH, "//*[@clickable='true']"
        ):
            if self._element_bounds(element) == target:
                return element
        raise AssertionError("Generated image tile is no longer visible")

    def _select_image(self):
        gallery = self.driver.find_elements(
            AppiumBy.ID, self.app_id + self.GALLERY_BUTTON
        )
        if not gallery:
            raise AssertionError("Photo gallery action is not available")
        gallery[0].click()
        WebDriverWait(self.driver, self.timeout).until(
            lambda _: self._picker_is_open()
        )
        self._gallery_tile().click()
        WebDriverWait(self.driver, self.timeout).until(
            lambda _: not self._picker_is_open()
        )
        select_buttons = self.driver.find_elements(
            AppiumBy.ID, self.app_id + self.SELECT_BUTTON
        )
        if select_buttons and select_buttons[0].is_displayed():
            select_buttons[0].click()

    def _upload_one(self, label):
        control = self._bring_into_view(label)
        control.click()
        WebDriverWait(self.driver, self.timeout).until(
            lambda _: any(
                item.is_displayed()
                for item in self.driver.find_elements(
                    AppiumBy.ID, self.app_id + self.GALLERY_BUTTON
                )
            )
        )
        self._select_image()
        state = WebDriverWait(self.driver, self.timeout).until(
            lambda _: self._upload_state(label)
        )
        if state == "failed":
            raise AssertionError(
                "Gagal mengirim upload foto ke service untuk slot {}".format(
                    label
                )
            )

    def _upload_state(self, label):
        row = self._visible_rows().get(label, {})
        if row.get("upload_failed"):
            return "failed"
        if row.get("filled"):
            return "uploaded"
        return False

    def complete(self):
        progress, total = self._progress()
        if total < 1 or progress < 0 or progress > total:
            raise AssertionError("Photo upload progress is invalid")
        rows = self._collect_rows(total)
        required_rows = [
            row
            for row in rows.values()
            if row["required"] and not row["filled"]
        ]
        if len(required_rows) > total:
            raise AssertionError(
                "Required photo slots exceed the progress total"
            )
        if not required_rows:
            return

        self._push_image()
        for row in required_rows:
            self._upload_one(row["label"])

        remaining_required = [
            row["label"]
            for row in self._collect_rows(total).values()
            if row["required"] and not row["filled"]
        ]
        if remaining_required:
            raise AssertionError("Not every required photo was uploaded")
