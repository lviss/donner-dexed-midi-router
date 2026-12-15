import mido

from donner_dexed_router.mapping import Drop, ForwardUnchanged, SelectCartridge, SelectVoice, route_message


def cc(control, value, channel=0):
    return mido.Message("control_change", control=control, value=value, channel=channel)


def test_non_cc_messages_are_forwarded_unchanged():
    msg = mido.Message("note_on", note=60, velocity=100, channel=3)
    assert route_message(msg, cartridge_count=32) == ForwardUnchanged()


def test_other_cc_numbers_are_forwarded_unchanged():
    assert route_message(cc(control=7, value=100), cartridge_count=32) == ForwardUnchanged()


def test_cc30_in_range_selects_cartridge_by_index():
    assert route_message(cc(30, 0), cartridge_count=32) == SelectCartridge(0)
    assert route_message(cc(30, 31), cartridge_count=32) == SelectCartridge(31)


def test_cc30_out_of_mapped_range_is_dropped():
    assert route_message(cc(30, 32), cartridge_count=32) == Drop()
    assert route_message(cc(30, 127), cartridge_count=32) == Drop()


def test_cc30_beyond_available_cartridges_is_dropped():
    assert route_message(cc(30, 5), cartridge_count=5) == Drop()
    assert route_message(cc(30, 0), cartridge_count=0) == Drop()


def test_cc31_in_range_selects_voice_on_incoming_channel():
    assert route_message(cc(31, 10, channel=4), cartridge_count=32) == SelectVoice(program=10, channel=4)


def test_cc31_out_of_mapped_range_is_dropped():
    assert route_message(cc(31, 32), cartridge_count=32) == Drop()
    assert route_message(cc(31, 127), cartridge_count=32) == Drop()


def test_cc31_is_not_limited_by_cartridge_count():
    assert route_message(cc(31, 31), cartridge_count=0) == SelectVoice(program=31, channel=0)
