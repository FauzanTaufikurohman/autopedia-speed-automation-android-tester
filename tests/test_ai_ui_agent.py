import json
from unittest.mock import Mock

import pytest

from utils.ai_ui_agent import OpenAIUIAgent


def responses_result(content):
    return json.dumps(
        {
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "content": [
                        {
                            "type": "output_text",
                            "text": json.dumps(content),
                        }
                    ],
                }
            ],
        }
    ).encode("utf-8")


def test_ai_recovery_requires_explicit_opt_in(monkeypatch):
    monkeypatch.setattr("utils.ai_ui_agent.load_dotenv", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.delenv("AI_UI_ENABLED", raising=False)
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    monkeypatch.delenv("OPENAI_REASONING_EFFORT", raising=False)

    agent = OpenAIUIAgent()

    assert agent.enabled is False
    assert agent.model == "gpt-6.1-terra"
    assert agent.reasoning_effort == "low"


def test_observation_redacts_input_values_and_card_text():
    page_source = """
    <hierarchy>
      <node class="android.view.ViewGroup"
            resource-id="com.autopedia.inspector.dev:id/main_card_item">
        <node class="android.widget.TextView"
              resource-id="com.autopedia.inspector.dev:id/common_tv_label"
              text="Private Seller Name" />
      </node>
      <node class="android.view.ViewGroup"
            resource-id="com.autopedia.inspector.dev:id/main_et_address">
        <node class="android.widget.TextView"
              resource-id="com.autopedia.inspector.dev:id/common_tv_label"
              text="Alamat" />
        <node class="android.widget.EditText"
              hint="Ketik Alamat"
              text="Jl. Private No. 123" />
        <node class="android.widget.TextView"
              resource-id="com.autopedia.inspector.dev:id/common_tv_error"
              text="Phone 08123456789 is invalid" />
      </node>
    </hierarchy>
    """
    agent = OpenAIUIAgent(api_key="test-key", enabled=True)

    observation, _ = agent._observe(page_source)
    serialized = json.dumps(observation)

    assert "Private Seller Name" not in serialized
    assert "Jl. Private No. 123" not in serialized
    assert "08123456789" not in serialized
    assert '"label": "Alamat"' in serialized
    assert '"hint": "Ketik Alamat"' in serialized


def test_idless_edit_text_is_an_allowed_candidate_without_exposing_its_value():
    page_source = """
    <hierarchy>
      <node class="android.view.ViewGroup"
            resource-id="com.autopedia.inspector.dev:id/main_et_kilometres">
        <node class="android.widget.EditText"
              hint="Ketik Kilometer"
              text="45678"
              clickable="true"
              enabled="true"
              bounds="[100,200][700,300]" />
      </node>
    </hierarchy>
    """
    agent = OpenAIUIAgent(api_key="test-key", enabled=True)

    observation, candidates = agent._observe(page_source)
    serialized = json.dumps({"observation": observation, "candidates": candidates})

    assert len(candidates) == 1
    candidate = next(iter(candidates.values()))
    assert candidate["id"] == (
        "com.autopedia.inspector.dev:id/main_et_kilometres"
    )
    assert candidate["target_type"] == "edit_text"
    assert candidate["hint"] == "Ketik Kilometer"
    assert "45678" not in serialized

    container = Mock()
    field = Mock()
    field.is_displayed.return_value = True
    field.rect = {"x": 100, "y": 200, "width": 600, "height": 100}
    container.find_elements.return_value = [field]
    driver = Mock()
    driver.find_elements.return_value = [container]

    assert agent._find_candidate(driver, candidate) is field


def test_openai_request_uses_sanitized_ui_and_validates_action(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return responses_result(
                {
                    "screen": "seller_information",
                    "action": "scroll",
                    "target": "n1",
                    "direction": "down",
                    "reason": "Reveal required field",
                }
            )

    def fake_urlopen(request, timeout):
        body = json.loads(request.data.decode("utf-8"))
        assert body["model"] == "gpt-6.1-terra"
        assert body["reasoning"]["effort"] == "low"
        assert body["store"] is False
        assert body["text"]["format"]["type"] == "json_schema"
        assert "Private Seller Name" not in body["input"]
        assert "Jl. Private No. 123" not in body["input"]
        assert timeout == 20
        return FakeResponse()

    monkeypatch.setattr("utils.ai_ui_agent.urlopen", fake_urlopen)
    agent = OpenAIUIAgent(api_key="test-key", enabled=True)
    candidate = {
        "n1": {
            "id": "com.autopedia.inspector.dev:id/main_detail_container",
            "scrollable": True,
            "bounds": "[0,0][720,1600]",
        }
    }

    decision = agent._request_decision(
        "Complete required fields",
        {"nodes": [{"label": "Alamat"}]},
        candidate,
    )

    assert decision["action"] == "scroll"
    assert decision["target"] == "n1"
    assert decision["direction"] == "down"


def test_openai_request_rejects_targets_outside_the_allowlist(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return responses_result(
                {
                    "screen": "other",
                    "action": "tap",
                    "target": "not-visible",
                    "direction": "",
                    "reason": "",
                }
            )

    monkeypatch.setattr("utils.ai_ui_agent.urlopen", lambda *_args, **_kwargs: FakeResponse())
    agent = OpenAIUIAgent(api_key="test-key", enabled=True)

    with pytest.raises(RuntimeError, match="outside the visible allowlist"):
        agent._request_decision("Recover", {"nodes": []}, {})


def test_ai_maps_rejected_field_to_synthetic_value_without_old_input(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return responses_result({"values": {"field_0": "25000"}})

    def fake_urlopen(request, timeout):
        body = json.loads(request.data.decode("utf-8"))
        user_content = body["input"]
        assert "private-old-value" not in user_content
        assert "private-old-value" not in request.data.decode("utf-8")
        assert timeout == 20
        return FakeResponse()

    monkeypatch.setattr("utils.ai_ui_agent.urlopen", fake_urlopen)
    agent = OpenAIUIAgent(api_key="test-key", enabled=True)
    values = agent.map_field_values(
        [
            {
                "key": "field_0",
                "label": "Kilometer",
                "hint": "Ketik Kilometer",
                "rejected": True,
                "format": "Integer from 20000 through 99999",
                "current_value": "private-old-value",
            }
        ]
    )

    assert values == {"field_0": "25000"}


def test_ai_can_only_choose_a_visible_dropdown_option(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return responses_result({"option": "Sedan"})

    monkeypatch.setattr(
        "utils.ai_ui_agent.urlopen",
        lambda *_args, **_kwargs: FakeResponse(),
    )
    agent = OpenAIUIAgent(api_key="test-key", enabled=True)

    assert agent.choose_option("Tipe", "Pilih Tipe", ["Sedan", "SUV"]) == "Sedan"

    with pytest.raises(RuntimeError, match="not present in the visible list"):
        agent.choose_option("Tipe", "Pilih Tipe", ["SUV"])


def test_ai_maps_checklist_items_only_to_visible_conditions(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return responses_result(
                {"choices": {"item_1": "Bagus", "item_2": "NA"}}
            )

    def fake_urlopen(request, timeout):
        body = json.loads(request.data.decode("utf-8"))
        assert body["text"]["format"]["name"] == "checklist_conditions"
        assert "Central Lock" in body["input"]
        assert "Radio Tape" in body["input"]
        assert timeout == 20
        return FakeResponse()

    monkeypatch.setattr("utils.ai_ui_agent.urlopen", fake_urlopen)
    agent = OpenAIUIAgent(api_key="test-key", enabled=True)
    items = [
        {"key": "item_1", "label": "Central Lock"},
        {"key": "item_2", "label": "Radio Tape"},
    ]

    assert agent.map_checklist_conditions(
        items, ["Bagus", "Rusak Ringan", "NA"]
    ) == {"item_1": "Bagus", "item_2": "NA"}


def test_ai_rejects_incomplete_checklist_mapping(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return responses_result({"choices": {"item_1": "Bagus"}})

    monkeypatch.setattr(
        "utils.ai_ui_agent.urlopen",
        lambda *_args, **_kwargs: FakeResponse(),
    )
    agent = OpenAIUIAgent(api_key="test-key", enabled=True)

    with pytest.raises(RuntimeError, match="incomplete checklist map"):
        agent.map_checklist_conditions(
            [
                {"key": "item_1", "label": "Central Lock"},
                {"key": "item_2", "label": "Radio Tape"},
            ],
            ["Bagus", "NA"],
        )
