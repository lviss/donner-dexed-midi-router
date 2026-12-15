"""ALSA sequencer port selection by client/port name substring.

Port and client numbers shift between sessions, so ports are matched by
name substring instead. ``PortCandidate`` is a minimal, library-agnostic
stand-in for a discovered ALSA sequencer port, so the matching logic below
is unit-testable without any ALSA hardware or MIDI library.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

INPUT_CLIENT_SUBSTRING = "DONNER"
INPUT_PORT_PREFERRED_SUBSTRING = "MIDI 1"
INPUT_PORT_AVOID_SUBSTRING = "MIDIIN"
OUTPUT_CLIENT_SUBSTRING = "Dexed"


@dataclass(frozen=True)
class PortCandidate:
    """One discovered ALSA sequencer port."""

    client_name: str
    port_name: str
    client_id: int
    port_id: int


def select_input_port(candidates: Sequence[PortCandidate]) -> PortCandidate:
    """Pick the Donner sub-port that carries note/CC data.

    The Donner exposes two sub-ports; a captured ``aconnect -l`` showed the
    one whose port name contains "MIDI 1" (not "MIDIIN") already wired to
    Dexed, so that one is preferred when both are present. If only one
    DONNER port is found at all, it is used regardless of its exact label.
    """
    matches = [c for c in candidates if INPUT_CLIENT_SUBSTRING in c.client_name]
    if not matches:
        raise LookupError(
            f"No ALSA MIDI input port from a client containing {INPUT_CLIENT_SUBSTRING!r} "
            f"found. Available inputs: {list(candidates)}"
        )

    preferred = [
        c
        for c in matches
        if INPUT_PORT_PREFERRED_SUBSTRING in c.port_name
        and INPUT_PORT_AVOID_SUBSTRING not in c.port_name
    ]
    if preferred:
        return preferred[0]

    if len(matches) == 1:
        return matches[0]

    raise LookupError(
        f"Multiple ALSA MIDI input ports come from a client containing "
        f"{INPUT_CLIENT_SUBSTRING!r} and none is clearly the data port (expected one "
        f"whose port name contains {INPUT_PORT_PREFERRED_SUBSTRING!r}): {matches}"
    )


def select_output_port(candidates: Sequence[PortCandidate]) -> PortCandidate:
    """Pick the Dexed ALSA sequencer port by client name substring.

    Matching is on the port's *client* name, not its own port name: Dexed's
    writable MIDI-in port is not necessarily named "Dexed" itself (a
    captured ``aconnect -l`` showed it labelled after the external device
    feeding it instead), but it always belongs to the ALSA client named
    "Dexed".
    """
    matches = [c for c in candidates if OUTPUT_CLIENT_SUBSTRING in c.client_name]
    if not matches:
        raise LookupError(
            f"No ALSA MIDI output port from a client containing {OUTPUT_CLIENT_SUBSTRING!r} "
            f"found. Available outputs: {list(candidates)}"
        )
    if len(matches) > 1:
        raise LookupError(
            f"Multiple ALSA MIDI output ports come from a client containing "
            f"{OUTPUT_CLIENT_SUBSTRING!r}, expected exactly one: {matches}"
        )
    return matches[0]
