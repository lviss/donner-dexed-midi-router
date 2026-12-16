"""Pure CC-to-output-action mapping, decoupled from any MIDI I/O.

This module has no ALSA or MIDI-library dependency at all, so it can be
unit tested without any MIDI hardware or a running Dexed instance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Union

CC_CARTRIDGE = 30
CC_VOICE = 31
MAPPED_VALUE_MAX = 31


@dataclass(frozen=True)
class ControlChange:
    """The fields of an incoming Control Change message that routing needs."""

    control: int
    value: int
    channel: int


@dataclass(frozen=True)
class ForwardUnchanged:
    """Pass the original message through to Dexed as-is."""


@dataclass(frozen=True)
class SelectCartridge:
    """Send the SysEx bulk dump of the cartridge at this index."""

    index: int


@dataclass(frozen=True)
class SelectVoice:
    """Send a Program Change selecting this voice within the current cartridge."""

    program: int
    channel: int


@dataclass(frozen=True)
class Drop:
    """Produce no output for this message."""


RouteAction = Union[ForwardUnchanged, SelectCartridge, SelectVoice, Drop]


def route_message(cc: Optional[ControlChange], cartridge_count: int) -> RouteAction:
    """Decide what, if anything, to send to Dexed for an incoming message.

    ``cc`` holds the incoming message's Control Change fields, or is
    ``None`` for any other message type (which is forwarded unchanged).
    ``cartridge_count`` is the number of cartridges actually found on disk;
    a CC30 index beyond it is dropped rather than acted on.
    """
    if cc is None:
        return ForwardUnchanged()

    if cc.control == CC_CARTRIDGE:
        if cc.value > MAPPED_VALUE_MAX or cc.value >= cartridge_count:
            return Drop()
        return SelectCartridge(index=cc.value)

    if cc.control == CC_VOICE:
        if cc.value > MAPPED_VALUE_MAX:
            return Drop()
        return SelectVoice(program=cc.value, channel=cc.channel)

    return ForwardUnchanged()
