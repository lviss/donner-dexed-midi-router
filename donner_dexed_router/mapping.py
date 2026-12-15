"""Pure CC-to-output-action mapping, decoupled from any MIDI I/O.

This module has no ALSA/rtmidi dependency beyond the lightweight
``mido.Message`` data objects, so it can be unit tested without any MIDI
hardware or a running Dexed instance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Union

CC_CARTRIDGE = 30
CC_VOICE = 31
MAPPED_VALUE_MAX = 31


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


def route_message(message, cartridge_count: int) -> RouteAction:
    """Decide what, if anything, to send to Dexed for an incoming message.

    ``cartridge_count`` is the number of cartridges actually found on disk;
    a CC30 index beyond it is dropped rather than acted on.
    """
    if message.type != "control_change":
        return ForwardUnchanged()

    if message.control == CC_CARTRIDGE:
        if message.value > MAPPED_VALUE_MAX or message.value >= cartridge_count:
            return Drop()
        return SelectCartridge(index=message.value)

    if message.control == CC_VOICE:
        if message.value > MAPPED_VALUE_MAX:
            return Drop()
        return SelectVoice(program=message.value, channel=message.channel)

    return ForwardUnchanged()
