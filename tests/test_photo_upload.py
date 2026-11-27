from unittest.mock import Mock, patch

import pytest

from pages.book_in.photo_upload import PhotoUpload


def test_photo_scan_marks_only_starred_slots_as_required():
    source = """
    <hierarchy>
      <node>
        <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
              text="Foto Dashboard" />
        <node resource-id="com.autopedia.inspector.dev:id/common_tv_required"
              text="*" />
        <node resource-id="com.autopedia.inspector.dev:id/main_ic_upload"
              bounds="[10,100][100,200]" />
      </node>
      <node>
        <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
              text="Foto Tampilan Depan" />
        <node resource-id="com.autopedia.inspector.dev:id/main_ic_upload"
              bounds="[10,210][100,310]" />
      </node>
    </hierarchy>
    """
    uploader = PhotoUpload(Mock(page_source=source))

    assert {
        label: (row["required"], row["filled"])
        for label, row in uploader._visible_rows().items()
    } == {
        "Foto Dashboard": (True, False),
        "Foto Tampilan Depan": (False, False),
    }


def test_photo_scan_treats_service_upload_error_as_unfilled():
    source = """
    <hierarchy>
      <node>
        <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
              text="Foto Dashboard" />
        <node resource-id="com.autopedia.inspector.dev:id/main_tv_required"
              text="*" />
        <node resource-id="com.autopedia.inspector.dev:id/mediator_tv_filename"
              text="Belum diupload ke service - Tap untuk upload ulang" />
        <node resource-id="com.autopedia.inspector.dev:id/common_tv_error"
              text="Foto ini belum terupload ke service. Tap untuk upload ulang." />
        <node resource-id="com.autopedia.inspector.dev:id/main_ic_upload"
              bounds="[10,100][100,200]" />
      </node>
    </hierarchy>
    """
    uploader = PhotoUpload(Mock(page_source=source))

    row = uploader._visible_rows()["Foto Dashboard"]
    assert row["required"] is True
    assert row["filled"] is False
    assert row["upload_failed"] is True


def test_photo_upload_skips_optional_slots():
    uploader = PhotoUpload(Mock())
    uploader._progress = Mock(return_value=(0, 2))
    uploader._collect_rows = Mock(
        side_effect=[
            {
                "Foto Dashboard": {
                    "label": "Foto Dashboard",
                    "required": True,
                    "filled": False,
                },
                "Foto Tampilan Depan": {
                    "label": "Foto Tampilan Depan",
                    "required": False,
                    "filled": False,
                },
            },
            {
                "Foto Dashboard": {
                    "label": "Foto Dashboard",
                    "required": True,
                    "filled": True,
                },
                "Foto Tampilan Depan": {
                    "label": "Foto Tampilan Depan",
                    "required": False,
                    "filled": False,
                },
            },
        ]
    )

    with patch.object(uploader, "_push_image") as push_image:
        with patch.object(uploader, "_upload_one") as upload_one:
            uploader.complete()

    push_image.assert_called_once_with()
    upload_one.assert_called_once_with("Foto Dashboard")


def test_photo_upload_resumes_using_remaining_required_slots():
    uploader = PhotoUpload(Mock())
    uploader._progress = Mock(return_value=(15, 25))
    uploader._collect_rows = Mock(
        side_effect=[
            {
                "Foto Dashboard": {
                    "label": "Foto Dashboard",
                    "required": True,
                    "filled": False,
                },
                "Foto Tampilan Depan": {
                    "label": "Foto Tampilan Depan",
                    "required": True,
                    "filled": False,
                },
            },
            {
                "Foto Dashboard": {
                    "label": "Foto Dashboard",
                    "required": True,
                    "filled": True,
                },
                "Foto Tampilan Depan": {
                    "label": "Foto Tampilan Depan",
                    "required": True,
                    "filled": True,
                },
            },
        ]
    )

    with patch.object(uploader, "_push_image"):
        with patch.object(uploader, "_upload_one") as upload_one:
            uploader.complete()

    assert upload_one.call_args_list[0].args == ("Foto Dashboard",)
    assert upload_one.call_args_list[1].args == ("Foto Tampilan Depan",)


def test_photo_upload_skips_required_slots_that_already_have_files():
    uploader = PhotoUpload(Mock())
    uploader._progress = Mock(return_value=(15, 25))
    uploader._collect_rows = Mock(
        return_value={
            "Foto Dashboard": {
                "label": "Foto Dashboard",
                "required": True,
                "filled": True,
            },
            "Foto Tampilan Depan": {
                "label": "Foto Tampilan Depan",
                "required": True,
                "filled": True,
            },
        }
    )

    with patch.object(uploader, "_push_image") as push_image:
        with patch.object(uploader, "_upload_one") as upload_one:
            uploader.complete()

    push_image.assert_not_called()
    upload_one.assert_not_called()


def test_photo_progress_uses_the_photo_step_counter():
    source = """
    <hierarchy>
      <node resource-id="com.autopedia.inspector.dev:id/main_tv_progress"
            text="0 dari 68" />
      <node resource-id="com.autopedia.inspector.dev:id/main_tv_step"
            text="15 dari 25" />
    </hierarchy>
    """
    uploader = PhotoUpload(Mock(page_source=source))

    assert uploader._progress() == (15, 25)


def test_photo_scanner_uses_outer_scroll_container_for_nested_rows():
    source = """
    <hierarchy>
      <node class="android.widget.ScrollView"
            resource-id="com.autopedia.inspector.dev:id/main_cl_container"
            scrollable="true">
        <node class="androidx.viewpager.widget.ViewPager"
              resource-id="com.autopedia.inspector.dev:id/main_vp"
              scrollable="true">
          <node class="androidx.recyclerview.widget.RecyclerView"
                resource-id="com.autopedia.inspector.dev:id/main_rv_section_checklist_items"
                scrollable="true">
            <node>
              <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
                    text="Foto Dashboard" />
              <node resource-id="com.autopedia.inspector.dev:id/main_ic_upload" />
            </node>
          </node>
        </node>
      </node>
    </hierarchy>
    """
    uploader = PhotoUpload(Mock(page_source=source))

    assert uploader._scroll_locator() == (
        "id",
        "com.autopedia.inspector.dev:id/main_cl_container",
    )


def test_photo_scan_collects_descriptive_rows_when_fewer_than_total_are_open():
    source = """
    <hierarchy>
      <node>
        <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
              text="Foto Dashboard" />
        <node resource-id="com.autopedia.inspector.dev:id/common_tv_required"
              text="*" />
        <node resource-id="com.autopedia.inspector.dev:id/main_ic_upload"
              bounds="[10,100][100,200]" />
      </node>
      <node>
        <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
              text="Foto Tampilan Depan" />
        <node resource-id="com.autopedia.inspector.dev:id/main_ic_upload"
              bounds="[10,210][100,310]" />
      </node>
    </hierarchy>
    """
    uploader = PhotoUpload(Mock(page_source=source))

    with patch.object(uploader, "_scroll_to_edge"):
        with patch.object(uploader, "_scroll", return_value=False):
            rows = uploader._collect_rows(25)

    assert list(rows) == ["Foto Dashboard", "Foto Tampilan Depan"]


def test_photo_scan_keeps_scanning_when_scroll_returns_false_but_moves():
    uploader = PhotoUpload(Mock())
    uploader._progress = Mock(return_value=(14, 25))
    rows_by_position = [
        {
            "Foto 1": {
                "label": "Foto 1",
                "required": True,
                "filled": True,
                "upload_failed": False,
                "bounds": "[0,0][100,100]",
            }
        },
        {
            "Foto 2": {
                "label": "Foto 2",
                "required": True,
                "filled": True,
                "upload_failed": False,
                "bounds": "[0,0][100,100]",
            }
        },
        {
            "Foto 3": {
                "label": "Foto 3",
                "required": True,
                "filled": True,
                "upload_failed": False,
                "bounds": "[0,0][100,100]",
            }
        },
        {
            "Foto 3": {
                "label": "Foto 3",
                "required": True,
                "filled": True,
                "upload_failed": False,
                "bounds": "[0,0][100,100]",
            }
        },
    ]

    with patch.object(uploader, "_scroll_to_edge"):
        with patch.object(
            uploader, "_visible_rows", side_effect=rows_by_position
        ):
            with patch.object(uploader, "_scroll", return_value=False):
                rows = uploader._collect_rows(25)

    assert list(rows) == ["Foto 1", "Foto 2", "Foto 3"]


def test_photo_upload_stops_with_clear_error_when_service_rejects_file():
    uploader = PhotoUpload(Mock())
    uploader._bring_into_view = Mock(return_value=Mock())
    uploader._select_image = Mock()
    uploader._upload_state = Mock(return_value="failed")

    with patch("pages.book_in.photo_upload.WebDriverWait") as wait:
        wait.return_value.until.side_effect = [True, "failed"]
        with pytest.raises(
            AssertionError,
            match="Gagal mengirim upload foto ke service",
        ):
            uploader._upload_one("Foto Dashboard")


def test_photo_gallery_targets_the_generated_filename_node():
    source = """
    <hierarchy>
      <node class="android.widget.TextView" text="book_in_inspection.jpg"
            bounds="[132,652][324,695]" clickable="false" />
    </hierarchy>
    """
    target = Mock()
    target.rect = {"x": 132, "y": 652, "width": 192, "height": 43}
    driver = Mock(page_source=source)
    driver.find_elements.return_value = [target]
    uploader = PhotoUpload(driver)

    assert uploader._gallery_tile() is target
    driver.find_elements.assert_called_with(
        "xpath", "//*[@text=\"book_in_inspection.jpg\"]"
    )

