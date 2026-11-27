import json
import random
import re
import string
import unicodedata
import xml.etree.ElementTree as ET

from appium.webdriver.common.appiumby import AppiumBy

from pages.book_in.form_selectors import FormSelectors


class RequiredForm:
    APP_ID = "com.autopedia.inspector.dev:id/"
    FORM_CONTAINER = (AppiumBy.ID, APP_ID + "main_detail_container")
    OUTER_SCROLL = (AppiumBy.ID, APP_ID + "main_cl_container")
    NEXT_BUTTON = (AppiumBy.ID, APP_ID + "main_btn_next")

    def __init__(self, driver, timeout=15, ai=None):
        self.driver = driver
        self.timeout = timeout
        self.ai = ai
        self.selectors = FormSelectors(self, timeout)

    def assist(self, goal, max_actions=3):
        if not self.ai:
            return None
        decision = self.ai.assist(self.driver, goal, max_actions=max_actions)
        if decision:
            print(
                "AI UI action: {} / {}".format(
                    decision["screen"], decision["action"]
                ),
                flush=True,
            )
        return decision

    @staticmethod
    def _xpath_for_hint(hint):
        return AppiumBy.XPATH, "//android.widget.EditText[@hint={}]".format(
            json.dumps(hint)
        )

    @classmethod
    def _xpath_for_label(cls, label):
        return (
            AppiumBy.XPATH,
            "//*[@text={} and (@resource-id={} or @resource-id={})]"
            "/..//android.widget.EditText".format(
                json.dumps(label),
                json.dumps(cls.APP_ID + "main_tv_label"),
                json.dumps(cls.APP_ID + "common_tv_label"),
            ),
        )

    def hide_keyboard(self):
        if self.driver.is_keyboard_shown():
            self.driver.hide_keyboard()

    def scroll(self, direction):
        containers = self.driver.find_elements(*self.FORM_CONTAINER)
        if containers and self.driver.execute_script(
            "mobile: scrollGesture",
            {
                "elementId": containers[0].id,
                "direction": direction,
                "percent": 0.65,
            },
        ):
            return True
        outer = self.driver.find_elements(*self.OUTER_SCROLL)
        return bool(
            outer
            and self.driver.execute_script(
                "mobile: scrollGesture",
                {
                    "elementId": outer[0].id,
                    "direction": direction,
                    "percent": 0.65,
                },
            )
        )

    def _signature(self):
        root = ET.fromstring(self.driver.page_source)
        return tuple(
            (node.attrib.get("resource-id", ""), node.attrib.get("bounds", ""))
            for node in root.iter()
            if "EditText" in node.attrib.get("class", "")
        )

    def _scroll_to_edge(self, direction):
        for _ in range(12):
            before = self._signature()
            if not self.scroll(direction) and before == self._signature():
                break

    def _field(self, hint, container_id=None):
        for _ in range(8):
            if container_id and container_id.startswith("label:"):
                fields = self.driver.find_elements(
                    *self._xpath_for_label(container_id[len("label:"):])
                )
            elif container_id:
                containers = self.driver.find_elements(AppiumBy.ID, container_id)
                fields = [
                    field
                    for container in containers
                    for field in container.find_elements(
                        AppiumBy.XPATH, ".//android.widget.EditText"
                    )
                ]
            else:
                fields = self.driver.find_elements(*self._xpath_for_hint(hint))
            if fields and fields[0].is_displayed():
                return fields[0]
            if not self.scroll("down") and not fields:
                break
        return None

    def value(self, hint, container_id=None):
        field = self._field(hint, container_id)
        return field, (field.get_attribute("text") or "").strip() if field else ""

    def scan_required(self):
        self._scroll_to_edge("up")
        found = {}
        for _ in range(12):
            root = ET.fromstring(self.driver.page_source)
            parents = {child: parent for parent in root.iter() for child in parent}
            for node in root.iter():
                container_id = node.attrib.get("resource-id", "")
                if not container_id.startswith(self.APP_ID + "main_et_"):
                    continue
                label, hint, value = "", "", ""
                required = rejected = False
                for child in node.iter():
                    attrs = child.attrib
                    text = attrs.get("text", "").strip()
                    resource_id = attrs.get("resource-id", "")
                    if resource_id.endswith("common_tv_label") and text:
                        label = text
                    if resource_id.endswith(
                        ("common_tv_required", "main_tv_required")
                    ) and text == "*":
                        required = True
                    if "EditText" in attrs.get("class", ""):
                        hint, value = attrs.get("hint", "").strip(), text
                    if resource_id.endswith("common_tv_error") and text:
                        rejected = True
                if required and hint:
                    found.setdefault(
                        container_id,
                        {
                            "container_id": container_id,
                            "label": label,
                            "hint": hint,
                            "filled": self.is_filled(hint, value),
                            "rejected": rejected,
                        },
                    )
            for node in root.iter():
                if "EditText" not in node.attrib.get("class", ""):
                    continue
                ancestor = parents.get(node)
                inside_standard_form = False
                label, required, rejected = "", False, False
                while ancestor is not None:
                    resource_id = ancestor.attrib.get("resource-id", "")
                    if resource_id.startswith(self.APP_ID + "main_et_"):
                        inside_standard_form = True
                        break
                    row_label, row_required, row_rejected = "", False, False
                    for child in ancestor.iter():
                        child_id = child.attrib.get("resource-id", "")
                        text = child.attrib.get("text", "").strip()
                        if child_id.endswith(
                            ("main_tv_label", "common_tv_label")
                        ) and text:
                            row_label = text
                        if child_id.endswith(
                            ("common_tv_required", "main_tv_required")
                        ) and text == "*":
                            row_required = True
                        if child_id.endswith("common_tv_error") and text:
                            row_rejected = True
                    if row_label:
                        label = row_label
                        required = row_required
                        rejected = row_rejected
                        break
                    ancestor = parents.get(ancestor)
                if inside_standard_form or not required or not label:
                    continue
                hint = node.attrib.get("hint", "").strip()
                if not hint:
                    continue
                container_id = "label:" + label
                found.setdefault(
                    container_id,
                    {
                        "container_id": container_id,
                        "label": label,
                        "hint": hint,
                        "filled": self.is_filled(
                            hint, node.attrib.get("text", "").strip()
                        ),
                        "rejected": rejected,
                    },
                )
            before = self._signature()
            if not self.scroll("down") and before == self._signature():
                break
        return list(found.values())

    @staticmethod
    def is_filled(hint, value):
        if not value or value == hint:
            return False
        if hint == "Ketik Kilometer" and value.lower() in ("0", "0 km"):
            return False
        return any(
            not char.isspace() and unicodedata.category(char) != "Co"
            for char in value
        )

    def _scroll_above_footer(self, hint, container_id, field):
        buttons = [
            item
            for item in self.driver.find_elements(*self.NEXT_BUTTON)
            if item.is_displayed()
        ]
        if not buttons:
            return field
        footer_top = buttons[0].rect["y"] - 8
        for _ in range(8):
            if field.rect["y"] + field.rect["height"] <= footer_top:
                return field
            before = field.rect
            self.scroll("down")
            field, _ = self.value(hint, container_id)
            if field is None:
                raise AssertionError(
                    "Required field disappeared while scrolling: " + hint
                )
            if field.rect == before:
                break
        if field.rect["y"] + field.rect["height"] > footer_top:
            raise AssertionError("Required field is covered by the form footer")
        return field

    @staticmethod
    def _random_value(label):
        name = label.lower()
        if "handphone" in name or "telepon" in name:
            return "08" + "".join(random.choices(string.digits, k=10))
        if "alamat" in name:
            return "Jl. Anggrek No. {}".format(random.randint(10, 999))
        if "polisi" in name:
            return "B{}{}".format(
                random.randint(1000, 9999),
                "".join(random.choices(string.ascii_uppercase, k=3)),
            )
        if "kilometer" in name:
            return str(random.randint(20000, 99999))
        if any(term in name for term in ("biaya", "harga", "plafon")):
            return str(random.randint(100000, 5000000))
        if name == "cc":
            return str(random.randint(1000, 5000))
        if "nama" in name:
            return "Automation Seller {}".format(random.randint(1000, 9999))
        if "rangka" in name or "mesin" in name:
            return "".join(random.choices(string.ascii_uppercase + string.digits, k=12))
        return "Test {}".format(random.randint(1000, 9999))

    @staticmethod
    def _value_format(label):
        name = label.lower()
        if "handphone" in name or "telepon" in name:
            return "Indonesian mobile number, digits only, starts with 08"
        if "alamat" in name:
            return "Synthetic Indonesian street address beginning with Jl."
        if "polisi" in name:
            return "Indonesian plate: 1-2 letters, 1-4 digits, 1-3 letters, no spaces"
        if "kilometer" in name:
            return "Integer from 20000 through 99999"
        if any(term in name for term in ("biaya", "harga", "plafon")):
            return "Positive integer test amount in Indonesian rupiah"
        if "rangka" in name:
            return "17 uppercase letters or digits, no spaces"
        if "mesin" in name:
            return "12 uppercase letters or digits, no spaces"
        if "nama" in name:
            return "Synthetic test name starting with Automation Seller"
        return "Short synthetic test text, no real personal data"

    @staticmethod
    def _validate_synthetic_value(label, value):
        name = label.lower()
        if "handphone" in name or "telepon" in name:
            valid = re.fullmatch(r"08\d{8,11}", value) is not None
        elif "alamat" in name:
            valid = value.startswith("Jl.") and len(value) <= 80
        elif "polisi" in name:
            valid = re.fullmatch(r"[A-Z]{1,2}\d{1,4}[A-Z]{1,3}", value) is not None
        elif "kilometer" in name:
            valid = (
                value.isdigit()
                and 20000 <= int(value) <= 99999
            )
        elif any(term in name for term in ("biaya", "harga", "plafon")):
            valid = value.isdigit() and 10000 <= int(value) <= 10000000
        elif "rangka" in name:
            valid = re.fullmatch(r"[A-Z0-9]{17}", value) is not None
        elif "mesin" in name:
            valid = re.fullmatch(r"[A-Z0-9]{12}", value) is not None
        elif "nama" in name:
            valid = value.startswith("Automation Seller ")
        else:
            valid = bool(value.strip())
        if not valid:
            raise RuntimeError(
                "OpenAI generated an invalid test value for {}".format(label)
            )

    @staticmethod
    def has_validation_error(field, errors):
        if field.get("rejected"):
            return True
        label = field["label"].lower()
        hint = field["hint"].lower().replace("pilih ", "").replace("ketik ", "")
        terms = [term for term in (label, hint) if term]
        if "polisi" in label or "polisi" in hint:
            terms.extend(("plat number", "plate number", "nomor polisi"))
        if "kilometer" in label or "kilometer" in hint:
            terms.append("odometer")
        return any(
            term in error.lower()
            for term in terms
            for error in errors
        )

    def fill(self, fields, errors=()):
        self._scroll_to_edge("up")
        changed = False
        if self.ai and self.ai.enabled:
            requests = []
            for index, info in enumerate(fields):
                rejected = self.has_validation_error(info, errors)
                if (
                    not info["hint"].startswith("Pilih ")
                    and (not info.get("filled", False) or rejected)
                ):
                    key = "field_{}".format(index)
                    requests.append(
                        {
                            "key": key,
                            "label": info["label"],
                            "hint": info["hint"],
                            "rejected": rejected,
                            "format": self._value_format(info["label"]),
                        }
                    )
            suggestions = self.ai.map_field_values(requests) if requests else {}
        else:
            suggestions = {}

        for index, info in enumerate(fields):
            hint = info["hint"]
            field, value = self.value(hint, info["container_id"])
            if field is None:
                continue
            invalid = self.has_validation_error(info, errors)
            if self.is_filled(hint, value) and not invalid:
                continue
            if hint.startswith("Pilih "):
                self.selectors.select(
                    hint,
                    force=invalid,
                    container_id=info["container_id"],
                    label=info["label"],
                )
            else:
                if value and value != hint:
                    field.clear()
                replacement = suggestions.get("field_{}".format(index))
                if replacement is None:
                    replacement = self._random_value(info["label"])
                if (
                    self.ai
                    and self.ai.enabled
                    and "field_{}".format(index) in suggestions
                ):
                    self._validate_synthetic_value(info["label"], replacement)
                field.send_keys(replacement)
                self.hide_keyboard()
            changed = True
        return changed

    def validation_errors(self):
        return [
            item.text.strip()
            for item in self.driver.find_elements(
                AppiumBy.ID, self.APP_ID + "common_tv_error"
            )
            if item.text.strip()
        ]
