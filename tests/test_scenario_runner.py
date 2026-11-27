import argparse

import pytest

from utils.run_scenarios import parse_sequence
from utils.start_page import warn_wrong_screen


def test_parse_sequence_preserves_requested_order():
    assert parse_sequence("3,2,1") == ["3", "2", "1"]


@pytest.mark.parametrize("value", ["", "1,,2", "1,4"])
def test_parse_sequence_rejects_invalid_values(value):
    with pytest.raises(argparse.ArgumentTypeError):
        parse_sequence(value)


def test_wrong_screen_warning_shows_recovery(capsys):
    warn_wrong_screen("Beranda", "Sesi Berakhir", "logout melalui Profil")

    output = capsys.readouterr().out
    assert "PERINGATAN" in output
    assert "Beranda" in output
    assert "Sesi Berakhir" in output
    assert "logout melalui Profil" in output
