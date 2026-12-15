import pytest

from donner_dexed_router.ports import select_input_port, select_output_port


def test_prefers_midi1_subport_over_midiin():
    names = ["DONNER DMK25Pro MIDI 1", "DONNER DMK25Pro MIDIIN", "Dexed"]
    assert select_input_port(names) == "DONNER DMK25Pro MIDI 1"


def test_single_donner_port_is_used_even_without_midi1_label():
    names = ["DONNER DMK25Pro", "Dexed"]
    assert select_input_port(names) == "DONNER DMK25Pro"


def test_no_donner_port_raises():
    with pytest.raises(LookupError):
        select_input_port(["Dexed", "Midi Through"])


def test_ambiguous_donner_ports_raise():
    with pytest.raises(LookupError):
        select_input_port(["DONNER Foo", "DONNER Bar"])


def test_single_dexed_port_is_used():
    assert select_output_port(["DONNER DMK25Pro MIDI 1", "Dexed"]) == "Dexed"


def test_no_dexed_port_raises():
    with pytest.raises(LookupError):
        select_output_port(["DONNER DMK25Pro MIDI 1"])


def test_multiple_dexed_ports_raise():
    with pytest.raises(LookupError):
        select_output_port(["Dexed 1", "Dexed 2"])
