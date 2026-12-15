import pytest

from donner_dexed_router.ports import (
    PortCandidate,
    parse_aconnect_output,
    select_input_port,
    select_output_port,
)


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


def test_dexed_announcements_port_is_skipped_when_a_data_port_exists():
    # A captured aconnect -l showed Dexed's client exposing an "announcements"
    # port (every ALSA client gets one) alongside its real MIDI-in port.
    candidates = [
        candidate("Dexed", "announcements   "),
        candidate("Dexed", "DONNER DMK25Pro MIDI 1"),
    ]
    assert select_output_port(candidates) == candidates[1]


def test_dexed_announcements_only_port_is_used_if_nothing_else_matches():
    candidates = [candidate("Dexed", "announcements   ")]
    assert select_output_port(candidates) == candidates[0]


ACONNECT_L_OUTPUT = """\
client 0: 'System' [type=kernel]
    0 'Timer           '
    1 'Announce        '
client 14: 'Midi Through' [type=kernel]
    0 'Midi Through Port-0'
client 20: 'DONNER DMK25Pro' [type=kernel,card=1]
    0 'DONNER DMK25Pro MIDI 1'
    Connecting To: 129:1
    1 'DONNER DMK25Pro MIDIIN'
client 129: 'Dexed' [type=user,pid=856102]
    0 'announcements   '
    Connected From: 0:1
    1 'DONNER DMK25Pro MIDI 1'
    Connected From: 20:0
client 130: 'donner-cc-router' [type=user,pid=1]
    0 'router'
"""


def test_parse_aconnect_output_extracts_all_ports_with_their_client():
    candidates = parse_aconnect_output(ACONNECT_L_OUTPUT)
    assert candidates == [
        candidate("System", "Timer", client_id=0, port_id=0),
        candidate("System", "Announce", client_id=0, port_id=1),
        candidate("Midi Through", "Midi Through Port-0", client_id=14, port_id=0),
        candidate("DONNER DMK25Pro", "DONNER DMK25Pro MIDI 1", client_id=20, port_id=0),
        candidate("DONNER DMK25Pro", "DONNER DMK25Pro MIDIIN", client_id=20, port_id=1),
        candidate("Dexed", "announcements", client_id=129, port_id=0),
        candidate("Dexed", "DONNER DMK25Pro MIDI 1", client_id=129, port_id=1),
        candidate("donner-cc-router", "router", client_id=130, port_id=0),
    ]


def test_parse_aconnect_output_ignores_connection_detail_lines():
    candidates = parse_aconnect_output(ACONNECT_L_OUTPUT)
    assert not any("Connect" in c.port_name for c in candidates)


def test_select_output_port_on_parsed_aconnect_output_finds_dexed():
    dexed = select_output_port(parse_aconnect_output(ACONNECT_L_OUTPUT))
    assert dexed.client_name == "Dexed"
    assert dexed.client_id == 129
    assert dexed.port_id == 1
