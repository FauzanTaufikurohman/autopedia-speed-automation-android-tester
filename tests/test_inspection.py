from unittest.mock import Mock, patch

import pytest
from selenium.common.exceptions import StaleElementReferenceException

from pages.book_in.form_selectors import FormSelectors
from pages.book_in.required_form import RequiredForm
from pages.book_in.vehicle_details import VehicleDetails
from pages.book_in_page import BookInPage
from utils.scenarios import run_inspection_scenario


def test_populated_dropdown_is_not_changed():
    page = RequiredForm(Mock())
    selectors = page.selectors
    field = Mock()

    with patch.object(selectors, "_date_is_open", return_value=False):
        with patch.object(selectors, "_is_open", return_value=False):
            with patch.object(page, "value", return_value=(field, "Existing")):
                selectors.select("Pilih Brand")

    field.click.assert_not_called()


def test_populated_required_text_is_not_changed():
    page = RequiredForm(Mock())
    field = Mock()

    with patch.object(page, "_scroll_to_edge"):
        with patch.object(page, "value", return_value=(field, "Existing")):
            page.fill(
                [
                    {
                        "label": "Nama Seller",
                        "hint": "Ketik Nama Seller",
                        "container_id": "name",
                    }
                ]
            )

    field.clear.assert_not_called()
    field.send_keys.assert_not_called()


def test_required_field_defaults_are_treated_as_empty():
    assert not RequiredForm.is_filled("Ketik No Polisi", "\ue004")
    assert not RequiredForm.is_filled("Ketik Kilometer", "0 KM")


def test_random_plate_input_matches_the_app_mask():
    plate = RequiredForm._random_value("No Polisi")
    odometer = int(RequiredForm._random_value("Kilometer"))
    cc = int(RequiredForm._random_value("CC"))

    assert plate.startswith("B")
    assert " " not in plate
    assert 20000 <= odometer <= 99999
    assert 1000 <= cc <= 5000


def test_server_validation_aliases_correct_filled_plate_and_odometer():
    plate = {
        "label": "No Polisi",
        "hint": "Ketik No Polisi",
    }
    odometer = {
        "label": "Kilometer",
        "hint": "Ketik Kilometer",
    }

    assert RequiredForm.has_validation_error(
        plate, ["Format Plat Number Tidak Sesuai"]
    )
    assert RequiredForm.has_validation_error(
        odometer, ["Odometer must be filled"]
    )


def test_rejected_nonempty_required_text_is_replaced():
    page = RequiredForm(Mock())
    field = Mock()
    field.clear.return_value = None

    with patch.object(page, "_scroll_to_edge"):
        with patch.object(page, "value", return_value=(field, "0 KM")):
            page.fill(
                [
                    {
                        "label": "Kilometer",
                        "hint": "Ketik Kilometer",
                        "container_id": "com.autopedia.inspector.dev:id/main_et_kilometres",
                    }
                ],
                ["Odometer must be filled"],
            )

    field.clear.assert_called_once_with()
    assert field.send_keys.call_count == 1


def test_ai_remaps_rejected_filled_field_without_sending_old_value():
    ai = Mock()
    ai.enabled = True
    ai.map_field_values.return_value = {"field_0": "25000"}
    page = RequiredForm(Mock(), ai=ai)
    field_info = {
        "label": "Kilometer",
        "hint": "Ketik Kilometer",
        "container_id": "com.autopedia.inspector.dev:id/main_et_kilometres",
        "filled": True,
        "rejected": True,
    }
    field = Mock()

    with patch.object(page, "_scroll_to_edge"):
        with patch.object(page, "value", return_value=(field, "private-old-value")):
            page.fill([field_info])

    ai.map_field_values.assert_called_once_with(
        [
            {
                "key": "field_0",
                "label": "Kilometer",
                "hint": "Ketik Kilometer",
                "rejected": True,
                "format": "Integer from 20000 through 99999",
            }
        ]
    )
    assert "private-old-value" not in repr(ai.map_field_values.call_args)
    field.clear.assert_called_once_with()
    field.send_keys.assert_called_once_with("25000")


def test_ai_leaves_a_filled_valid_required_field_untouched():
    ai = Mock()
    ai.enabled = True
    page = RequiredForm(Mock(), ai=ai)
    field = Mock()
    info = {
        "label": "Kilometer",
        "hint": "Ketik Kilometer",
        "container_id": "com.autopedia.inspector.dev:id/main_et_kilometres",
        "filled": True,
        "rejected": False,
    }

    with patch.object(page, "_scroll_to_edge"):
        with patch.object(page, "value", return_value=(field, "35000")):
            page.fill([info])

    ai.map_field_values.assert_not_called()
    field.clear.assert_not_called()
    field.send_keys.assert_not_called()


def test_ai_value_that_fails_local_format_check_is_not_entered():
    ai = Mock()
    ai.enabled = True
    ai.map_field_values.return_value = {"field_0": "not-a-number"}
    page = RequiredForm(Mock(), ai=ai)
    field = Mock()
    info = {
        "label": "Kilometer",
        "hint": "Ketik Kilometer",
        "container_id": "com.autopedia.inspector.dev:id/main_et_kilometres",
        "filled": False,
        "rejected": False,
    }

    with patch.object(page, "_scroll_to_edge"):
        with patch.object(page, "value", return_value=(field, "")):
            with pytest.raises(RuntimeError, match="invalid test value"):
                page.fill([info])

    field.send_keys.assert_not_called()


def test_required_field_scan_ignores_optional_fields_and_keeps_filled_state():
    source = """
    <hierarchy>
      <node resource-id="com.autopedia.inspector.dev:id/main_et_stnk_validity">
        <node resource-id="com.autopedia.inspector.dev:id/common_tv_label"
              text="Masa Berlaku STNK" />
        <node resource-id="com.autopedia.inspector.dev:id/common_tv_required"
              text="*" />
        <node class="android.widget.EditText"
              hint="Pilih Masa Berlaku STNK"
              text="Pilih Masa Berlaku STNK" />
      </node>
      <node resource-id="com.autopedia.inspector.dev:id/main_et_chassis_number">
        <node resource-id="com.autopedia.inspector.dev:id/common_tv_label"
              text="No Rangka" />
        <node class="android.widget.EditText"
              hint="Ketik No Rangka"
              text="ABC123" />
      </node>
      <node resource-id="com.autopedia.inspector.dev:id/main_et_address">
        <node resource-id="com.autopedia.inspector.dev:id/common_tv_label"
              text="Alamat" />
        <node resource-id="com.autopedia.inspector.dev:id/main_tv_required"
              text="*" />
        <node class="android.widget.EditText"
              hint="Ketik Alamat"
              text="Ketik Alamat" />
          <node resource-id="com.autopedia.inspector.dev:id/common_tv_error"
                text="Invalid address text" />
      </node>
    </hierarchy>
    """
    page = RequiredForm(Mock(page_source=source))
    with patch.object(page, "_scroll_to_edge"):
        with patch.object(page, "scroll", return_value=False):
            fields = page.scan_required()

    assert fields == [
        {
            "container_id": "com.autopedia.inspector.dev:id/main_et_stnk_validity",
            "label": "Masa Berlaku STNK",
            "hint": "Pilih Masa Berlaku STNK",
            "filled": False,
            "rejected": False,
        },
        {
            "container_id": "com.autopedia.inspector.dev:id/main_et_address",
            "label": "Alamat",
            "hint": "Ketik Alamat",
            "filled": False,
            "rejected": True,
        },
    ]


def test_required_scanner_maps_repeated_edit_ids_by_their_row_label():
    source = """
    <hierarchy>
      <node class="android.widget.ScrollView"
            resource-id="com.autopedia.inspector.dev:id/main_cl_container"
            scrollable="true">
        <node class="android.view.ViewGroup">
          <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
                text="Biaya Faktor Plat" />
          <node resource-id="com.autopedia.inspector.dev:id/main_tv_required"
                text="*" />
          <node resource-id="com.autopedia.inspector.dev:id/main_card_et">
            <node class="android.widget.EditText"
                  resource-id="com.autopedia.inspector.dev:id/main_et"
                  hint="0" text="0" />
          </node>
        </node>
        <node class="android.view.ViewGroup">
          <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
                text="Biaya Faktor Kilometer" />
          <node resource-id="com.autopedia.inspector.dev:id/main_tv_required"
                text="*" />
          <node resource-id="com.autopedia.inspector.dev:id/main_card_et">
            <node class="android.widget.EditText"
                  resource-id="com.autopedia.inspector.dev:id/main_et"
                  hint="0" text="120000" />
          </node>
        </node>
      </node>
    </hierarchy>
    """
    page = RequiredForm(Mock(page_source=source))

    with patch.object(page, "_scroll_to_edge"):
        with patch.object(page, "scroll", return_value=False):
            fields = page.scan_required()

    assert fields == [
        {
            "container_id": "label:Biaya Faktor Plat",
            "label": "Biaya Faktor Plat",
            "hint": "0",
            "filled": False,
            "rejected": False,
        },
        {
            "container_id": "label:Biaya Faktor Kilometer",
            "label": "Biaya Faktor Kilometer",
            "hint": "0",
            "filled": True,
            "rejected": False,
        },
    ]


def test_amount_labels_use_positive_synthetic_values_and_validation():
    value = RequiredForm._random_value("Biaya Faktor Plat")

    assert value.isdigit()
    assert 100000 <= int(value) <= 5000000
    RequiredForm._validate_synthetic_value("Harga Mediator", "1500000")
    with pytest.raises(RuntimeError, match="invalid test value"):
        RequiredForm._validate_synthetic_value("Harga Mediator", "TBD")


def test_dropdown_scrolls_above_sticky_next_button():
    page = RequiredForm(Mock())
    button = Mock()
    button.is_displayed.return_value = True
    button.rect = {"y": 1456}
    covered = Mock()
    covered.rect = {"y": 1423, "height": 98}
    visible = Mock()
    visible.rect = {"y": 1119, "height": 98}
    page.driver.find_elements.return_value = [button]

    with patch.object(page, "scroll") as scroll:
        with patch.object(page, "value", return_value=(visible, "Pilih Kota")):
            result = page._scroll_above_footer(
                "Pilih Kota", "city", covered
            )

    scroll.assert_called_once_with("down")
    assert result is visible


def test_dropdown_positioning_does_not_require_container_element_lookup():
    page = RequiredForm(Mock())
    button = Mock()
    button.is_displayed.return_value = True
    button.rect = {"y": 1456}
    visible = Mock()
    visible.rect = {"y": 1119, "height": 98}
    page.driver.find_elements.return_value = [button]

    field = page._scroll_above_footer("Pilih Kursi", "missing-container", visible)

    assert field is visible
    page.driver.find_element.assert_not_called()


def test_scroll_form_uses_parent_when_form_scroll_view_is_at_edge():
    page = RequiredForm(Mock())
    inner = Mock()
    inner.id = "inner-scroll"
    parent = Mock()
    parent.id = "parent-scroll"
    page.driver.find_elements.side_effect = [[inner], [parent]]
    page.driver.execute_script.side_effect = [False, True]

    assert page.scroll("down") is True
    assert page.driver.execute_script.call_args_list[1].args[1]["elementId"] == (
        "parent-scroll"
    )


def test_vehicle_details_uses_ai_to_locate_rejected_required_field():
    page = VehicleDetails(Mock(), ai=Mock())
    field = {
        "label": "Kilometer",
        "hint": "Ketik Kilometer",
        "container_id": "com.autopedia.inspector.dev:id/main_et_kilometres",
    }
    page.form.scan_required = Mock(side_effect=[[], [field], [field]])
    page.form.fill = Mock(side_effect=[False, True, True])
    page.form.validation_errors = Mock(return_value=["Odometer must be filled"])
    page.form.selectors.confirm_save_if_needed = Mock(return_value=False)
    page.form.ai.assist.return_value = None
    page._title = Mock(side_effect=["Unit Kendaraan", "Checklist Inspeksi"])

    with patch.object(page.form, "scroll", return_value=True):
        with patch("pages.book_in.vehicle_details.WebDriverWait") as wait:
            wait.return_value.until.return_value = True
            page.complete()

    page.form.ai.assist.assert_called_once()
    assert page.form.ai.assist.call_args.kwargs["max_actions"] == 1
    assert "Kilometer" in page.form.ai.assist.call_args.args[1]
    assert "Odometer must be filled" not in page.form.ai.assist.call_args.args[1]
    assert page.driver.find_element.return_value.click.call_count == 2


def test_vehicle_title_reader_skips_elements_staled_by_screen_transition():
    page = VehicleDetails(Mock())

    class StaleTitle:
        @property
        def text(self):
            raise StaleElementReferenceException()

    current_title = Mock()
    current_title.text = "Unit Kendaraan"
    page.driver.find_elements.return_value = [StaleTitle(), current_title]

    assert page._title() == "Unit Kendaraan"


def test_stnk_date_picker_uses_calendar_selection():
    page = RequiredForm(Mock())
    selectors = page.selectors
    with patch.object(selectors, "_date_is_open", return_value=True):
        with patch.object(selectors, "_select_date") as select:
            selectors.select(
                "Pilih Masa Berlaku STNK",
                container_id="com.autopedia.inspector.dev:id/main_et_stnk_validity",
            )

    select.assert_called_once_with(
        "Pilih Masa Berlaku STNK",
        "com.autopedia.inspector.dev:id/main_et_stnk_validity",
    )


def test_selector_scanner_reads_options_from_recycler_view_rows():
    source = """
    <hierarchy>
      <node resource-id="com.autopedia.inspector.dev:id/common_tv_label"
            text="Pilih Warna" />
      <node class="androidx.recyclerview.widget.RecyclerView"
            resource-id="com.autopedia.inspector.dev:id/common_rv">
        <node class="android.view.ViewGroup"
              resource-id="com.autopedia.inspector.dev:id/common_cl">
          <node resource-id="com.autopedia.inspector.dev:id/common_tv_label"
                text="Violet" />
        </node>
      </node>
    </hierarchy>
    """
    page = FormSelectors(RequiredForm(Mock(page_source=source)))

    assert page._options() == ["Violet"]


def test_required_dropdown_uses_ai_to_choose_a_visible_option():
    ai = Mock()
    ai.enabled = True
    ai.choose_option.return_value = "SUV"
    page = RequiredForm(Mock(), ai=ai)
    selectors = page.selectors
    field = Mock()
    container = Mock()
    save_button = Mock()
    page.driver.find_elements.side_effect = [[container], [save_button]]

    with patch.object(selectors, "_date_is_open", return_value=False):
        with patch.object(selectors, "_is_open", side_effect=[False, True]):
            with patch.object(selectors, "_options", return_value=["Sedan", "SUV"]):
                with patch.object(page, "value", return_value=(field, "")):
                    with patch.object(
                        page, "_scroll_above_footer", return_value=field
                    ):
                        with patch(
                            "pages.book_in.form_selectors.WebDriverWait"
                        ) as wait:
                            wait.return_value.until.return_value = True
                            selectors.select("Pilih Tipe", label="Tipe")

    ai.choose_option.assert_called_once_with(
        "Tipe", "Pilih Tipe", ["Sedan", "SUV"]
    )
    page.driver.find_element.return_value.click.assert_called_once_with()
    save_button.click.assert_called_once_with()


def test_vehicle_save_confirmation_uses_yes_save():
    page = FormSelectors(RequiredForm(Mock()))
    button = Mock()
    label = Mock()
    label.text = page.SAVE_CONFIRMATION
    page.driver.find_elements.return_value = [label]

    with patch("pages.book_in.form_selectors.WebDriverWait") as wait:
        with patch("pages.book_in.form_selectors.time.sleep") as sleep:
            wait.return_value.until.return_value = button
            assert page.confirm_save_if_needed() is True

    button.click.assert_called_once_with()
    sleep.assert_called_once_with(5)


def test_lead_status_ignores_local_sync_status():
    source = """
    <hierarchy>
      <node resource-id="com.autopedia.inspector.dev:id/main_tv_sync_status"
            text="Tersimpan lokal" />
    </hierarchy>
    """
    page = BookInPage(Mock(page_source=source))

    assert page._lead_status() is None


def test_lead_status_reads_only_detail_status_fields():
    source = """
    <hierarchy>
      <node resource-id="com.autopedia.inspector.dev:id/main_tv_detail_label_status"
            text="Status" />
      <node resource-id="com.autopedia.inspector.dev:id/main_tv_detail_status"
            text="New" />
      <node resource-id="com.autopedia.inspector.dev:id/main_tv_sync_status"
            text="Tersimpan lokal" />
    </hierarchy>
    """
    page = BookInPage(Mock(page_source=source))

    assert page._lead_status() == ("New",)


def test_inspection_start_detects_the_incomplete_data_decision():
    page = BookInPage(Mock())
    page._title = Mock(return_value="Detail Leads")
    page._lead_status = Mock(return_value=None)
    prompt = Mock()
    prompt.text = "Data Belum Lengkap"
    page.driver.find_elements.return_value = [prompt]

    assert page._inspection_start_detected(None) is True


def test_inspection_start_detects_the_edit_data_action():
    page = BookInPage(Mock())
    page._title = Mock(return_value="")
    page._lead_status = Mock(return_value=None)
    prompt_action = Mock()
    prompt_action.text = "Edit Data"
    page.driver.find_elements.side_effect = [[], [prompt_action]]

    assert page._inspection_start_detected(None) is True


def test_missing_data_prompt_scans_all_visible_labels():
    page = BookInPage(Mock())
    page._title = Mock(return_value="")
    page._wait_for_title = Mock()
    page._complete_seller_and_vehicle = Mock()
    unrelated = Mock()
    unrelated.text = "Data"
    prompt = Mock()
    prompt.text = "Data Belum Lengkap"
    edit_data = Mock()
    edit_data.text = "Edit Data"
    page.driver.find_elements.side_effect = [[unrelated, prompt], [edit_data]]
    page.driver.find_element.return_value = edit_data

    def immediate_wait(wait_driver, _):
        return Mock(until=lambda condition: condition(wait_driver))

    with patch("pages.book_in_page.WebDriverWait", side_effect=immediate_wait):
        assert page._complete_missing_data() is True

    page.driver.find_element.assert_called_once_with(
        "xpath", "//*[@text='Edit Data']"
    )
    page._complete_seller_and_vehicle.assert_called_once_with(
        "Seller Information"
    )


def test_inspection_start_ignores_a_stalled_swipe_with_no_status():
    page = BookInPage(Mock())
    page._title = Mock(return_value="Detail Leads")
    page._lead_status = Mock(return_value=None)
    page.driver.find_elements.return_value = []

    assert page._inspection_start_detected(None) is False


def test_inspection_start_does_not_accept_status_change_on_detail_page():
    page = BookInPage(Mock())
    page._title = Mock(return_value="Detail Leads")
    page._lead_status = Mock(return_value=("In Progress",))
    page._missing_data_prompt_visible = Mock(return_value=False)

    assert page._inspection_start_detected(("New",)) is False


def test_title_reader_skips_elements_staled_by_screen_transition():
    page = BookInPage(Mock())

    class StaleTitle:
        @property
        def text(self):
            raise StaleElementReferenceException()

    class CurrentTitle:
        text = "Detail Leads"

    stale = StaleTitle()
    title = CurrentTitle()
    page.driver.find_elements.return_value = [stale, title]

    assert page._title() == "Detail Leads"


def test_inspection_runs_checklist_before_verifying_lead_status():
    driver = Mock()
    page = BookInPage(driver)
    page.open_first_lead = Mock(return_value=("New",))
    page._start_inspection = Mock()
    page._complete_missing_data = Mock()
    page._title = Mock(return_value="Inspection Checklist")
    page._lead_status = Mock(return_value=("In Progress",))

    def immediate_wait(wait_driver, _):
        return Mock(until=lambda condition: condition(wait_driver))

    with patch("pages.book_in_page.WebDriverWait", side_effect=immediate_wait):
        with patch("pages.book_in_page.InspectionChecklist") as checklist:
            checklist.TITLE = "Inspection Checklist"
            page.run_inspection()

    checklist.assert_called_once_with(driver, page.timeout, page.ai)
    checklist.return_value.complete.assert_called_once_with()
    page._start_inspection.assert_not_called()


def test_inspection_repeats_decision_flow_until_checklist():
    driver = Mock()
    page = BookInPage(driver)
    page.open_first_lead = Mock(return_value=("New",))
    page._title = Mock(
        side_effect=[
            "",
            "Detail Leads",
            "Detail Leads",
            "Seller Information",
            "Detail Leads",
            "Detail Leads",
            "Inspection Checklist",
        ]
    )
    page._missing_data_prompt_visible = Mock(return_value=True)
    page._complete_missing_data = Mock(return_value=True)
    page._inspection_start_detected = Mock(return_value=True)
    page._start_inspection = Mock()
    page._lead_status = Mock(
        side_effect=[
            ("In Progress",),
            ("In Progress",),
            ("Completed",),
            ("Completed",),
        ]
    )

    def immediate_wait(wait_driver, _):
        return Mock(until=lambda condition: condition(wait_driver))

    with patch("pages.book_in_page.WebDriverWait", side_effect=immediate_wait):
        with patch("pages.book_in_page.InspectionChecklist") as checklist:
            checklist.TITLE = "Inspection Checklist"
            page.run_inspection()

    assert page._complete_missing_data.call_count == 2
    assert page._start_inspection.call_count == 2
    checklist.return_value.complete.assert_called_once_with()


@pytest.mark.parametrize("title", ["Seller Information", "Unit Kendaraan"])
def test_missing_data_routes_directly_to_the_matching_decision_page(title):
    page = BookInPage(Mock())
    page._title = Mock(return_value=title)

    with patch.object(page, "_complete_seller_and_vehicle") as complete:
        assert page._complete_missing_data() is True

    complete.assert_called_once_with(title)


def test_book_in_inspection(driver):
    run_inspection_scenario(driver)
