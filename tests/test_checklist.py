from unittest.mock import Mock, patch

from pages.book_in.checklist import InspectionChecklist


def test_checklist_reads_progress_and_numbered_items():
    source = """
    <hierarchy>
      <node resource-id="com.autopedia.inspector.dev:id/main_tv_progress"
            text="1 dari 150" />
      <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
            text="2. Radio Tape" />
      <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
            text="1. Central Lock" />
      <node resource-id="com.autopedia.inspector.dev:id/main_tv_label"
            text="Checklist Inspeksi" />
    </hierarchy>
    """
    page = InspectionChecklist(Mock(page_source=source))

    assert page._progress() == (1, 150)
    assert page._visible_items() == {1: "Central Lock", 2: "Radio Tape"}


def test_checklist_finds_scrollable_that_contains_checklist_cards():
    source = """
    <hierarchy>
      <node class="android.widget.ScrollView"
            resource-id="com.autopedia.inspector.dev:id/outer_scroll"
            scrollable="true" bounds="[0,100][720,1400]">
        <node class="androidx.viewpager.widget.ViewPager"
              resource-id="com.autopedia.inspector.dev:id/inner_scroll"
              scrollable="true" bounds="[0,200][720,1400]">
          <node resource-id="com.autopedia.inspector.dev:id/common_card_checklist" />
        </node>
      </node>
      <node class="android.widget.ScrollView"
            resource-id="com.autopedia.inspector.dev:id/other_scroll"
            scrollable="true" bounds="[0,0][720,1600]" />
    </hierarchy>
    """
    page = InspectionChecklist(Mock(page_source=source))

    assert page._scroll_locator() == (
        "id",
        "com.autopedia.inspector.dev:id/outer_scroll",
    )


def test_checklist_reads_only_visible_condition_options_in_recycler():
    source = """
    <hierarchy>
      <node class="androidx.recyclerview.widget.RecyclerView"
            resource-id="com.autopedia.inspector.dev:id/common_rv">
        <node resource-id="com.autopedia.inspector.dev:id/common_tv_label"
              text="Bagus" />
        <node resource-id="com.autopedia.inspector.dev:id/common_tv_label"
              text="Rusak Ringan" />
        <node resource-id="com.autopedia.inspector.dev:id/common_tv_label"
              text="Kondisi Tambahan" />
      </node>
      <node resource-id="com.autopedia.inspector.dev:id/common_tv_label"
            text="NA" />
    </hierarchy>
    """
    page = InspectionChecklist(Mock(page_source=source))

    assert page._condition_options() == [
        "Bagus",
        "Rusak Ringan",
        "Kondisi Tambahan",
    ]


def test_checklist_collects_only_requested_items_when_more_are_visible():
    page = InspectionChecklist(Mock())
    page._visible_items = Mock(
        return_value={number: "Item {}".format(number) for number in range(1, 12)}
    )

    with patch.object(page, "_scroll_to_edge"):
        items = page._collect_items(5)

    assert list(items) == [1, 2, 3, 4, 5]


def test_checklist_scan_continues_when_scroll_moves_but_returns_false():
    page = InspectionChecklist(Mock())
    page._visible_items = Mock(
        side_effect=[
            {1: "One", 2: "Two"},
            {1: "One", 2: "Two"},
            {3: "Three", 4: "Four"},
            {3: "Three", 4: "Four"},
            {5: "Five"},
        ]
    )

    with patch.object(page, "_scroll_to_edge"):
        with patch.object(page, "_scroll", return_value=False):
            items = page._collect_items(5)

    assert list(items) == [1, 2, 3, 4, 5]


def test_checklist_discovers_items_when_current_tab_has_zero_progress_total():
    page = InspectionChecklist(Mock())
    page._visible_items = Mock(
        side_effect=[
            {1: "Manual Book", 2: "Service Book"},
            {1: "Manual Book", 2: "Service Book"},
            {3: "Toolkit", 4: "Spare Keys"},
            {3: "Toolkit", 4: "Spare Keys"},
            {3: "Toolkit", 4: "Spare Keys"},
        ]
    )

    with patch.object(page, "_scroll_to_edge"):
        with patch.object(page, "_scroll", return_value=False):
            items = page._collect_items()

    assert items == {
        1: "Manual Book",
        2: "Service Book",
        3: "Toolkit",
        4: "Spare Keys",
    }
