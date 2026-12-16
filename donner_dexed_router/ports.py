"""ALSA sequencer port selection by client/port name substring.

Port and client numbers shift between sessions, so the Donner's input port
is matched by name substring instead. ``PortCandidate`` is a minimal,
library-agnostic stand-in for a discovered ALSA sequencer port, so the
matching logic below is unit-testable without any ALSA hardware or MIDI
library.

There is deliberately no equivalent Dexed-side/output discovery here: an
external process cannot create a new ALSA sequencer subscription into one
of Dexed's existing ports (only Dexed, as the owning client, can do that -
see :mod:`donner_dexed_router.router`). This tool only creates its own
output port and leaves connecting it to Dexed as a manual step performed
inside Dexed's own MIDI settings.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

INPUT_CLIENT_SUBSTRING = "DONNER"
INPUT_PORT_PREFERRED_SUBSTRING = "MIDI 1"
INPUT_PORT_AVOID_SUBSTRING = "MIDIIN"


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
