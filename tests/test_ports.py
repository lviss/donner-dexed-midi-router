import pytest

from donner_dexed_router.ports import PortCandidate, select_input_port


def candidate(client_name, port_name, client_id=0, port_id=0):
    return PortCandidate(client_name=client_name, port_name=port_name, client_id=client_id, port_id=port_id)


def test_prefers_midi1_subport_over_midiin():
    candidates = [
        candidate("DONNER DMK25Pro", "DONNER DMK25Pro MIDI 1"),
        candidate("DONNER DMK25Pro", "DONNER DMK25Pro MIDIIN"),
        candidate("Dexed", "announcements"),
    ]
    assert select_input_port(candidates) == candidates[0]


def test_single_donner_port_is_used_even_without_midi1_label():
    candidates = [candidate("DONNER DMK25Pro", "DONNER DMK25Pro"), candidate("Dexed", "announcements")]
    assert select_input_port(candidates) == candidates[0]


def test_no_donner_port_raises():
    with pytest.raises(LookupError):
        select_input_port([candidate("Dexed", "announcements"), candidate("Midi Through", "Midi Through Port-0")])


def test_ambiguous_donner_ports_raise():
    with pytest.raises(LookupError):
        select_input_port([candidate("DONNER Foo", "Foo"), candidate("DONNER Bar", "Bar")])
