import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "dags"))

from common.synth import parse_count, relay_command, stream_command  # type: ignore


def test_stream_command():
    cmd = stream_command(3, 240)
    assert cmd[1:] == ["stream", "--sink", "postgres", "--rate", "3", "--duration", "240"]
    assert stream_command(1.5, 10, seed=7)[-2:] == ["--seed", "7"]


def test_stream_command_rejects_non_positive():
    with pytest.raises(ValueError):
        stream_command(0, 10)


def test_relay_command():
    assert relay_command()[1:] == ["relay", "--once"]


def test_parse_count():
    assert parse_count("estado ok\nstream encerrado: 812 eventos\n", "stream encerrado:") == 812
    assert parse_count("relay: 37 eventos publicados", "relay:") == 37
    assert parse_count("", "relay:") == 0
