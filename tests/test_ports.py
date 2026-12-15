import pytest

from donner_dexed_router.ports import PortCandidate, select_input_port, select_output_port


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


def test_single_dexed_port_is_used():
    candidates = [
        candidate("DONNER DMK25Pro", "DONNER DMK25Pro MIDI 1"),
        candidate("Dexed", "DONNER DMK25Pro MIDI 1"),
    ]
    assert select_output_port(candidates) == candidates[1]


def test_dexed_port_matched_by_client_name_not_port_name():
    # A captured aconnect -l showed Dexed's writable port named after the
    # external device feeding it, not after Dexed itself.
    candidates = [candidate("Dexed", "DONNER DMK25Pro MIDI 1")]
    assert select_output_port(candidates) == candidates[0]


def test_no_dexed_port_raises():
    with pytest.raises(LookupError):
        select_output_port([candidate("DONNER DMK25Pro", "DONNER DMK25Pro MIDI 1")])


def test_multiple_dexed_ports_raise():
    with pytest.raises(LookupError):
        select_output_port([candidate("Dexed", "port 1"), candidate("Dexed", "port 2")])
