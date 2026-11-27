from unittest.mock import Mock

import pytest

from utils.start_page import _restart_app


def test_restart_app_uses_configured_package(monkeypatch):
    driver = Mock()
    monkeypatch.setenv("APP_PACKAGE", "com.autopedia.inspector.dev")

    _restart_app(driver)

    driver.terminate_app.assert_called_once_with("com.autopedia.inspector.dev")
    driver.activate_app.assert_called_once_with("com.autopedia.inspector.dev")


def test_restart_app_fails_explicitly_without_package(monkeypatch):
    driver = Mock()
    monkeypatch.delenv("APP_PACKAGE", raising=False)

    with pytest.raises(RuntimeError, match="APP_PACKAGE is required"):
        _restart_app(driver)

    driver.terminate_app.assert_not_called()
    driver.activate_app.assert_not_called()
