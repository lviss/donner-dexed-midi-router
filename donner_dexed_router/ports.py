"""ALSA sequencer port selection by client/port name substring.

Port and client numbers shift between sessions, so ports are matched by
name substring instead. ``PortCandidate`` is a minimal, library-agnostic
stand-in for a discovered ALSA sequencer port, so the matching logic below
is unit-testable without any ALSA hardware or MIDI library.

:func:`parse_aconnect_output` parses the plain-text output of ``aconnect
-l`` into the same ``PortCandidate`` shape. This is needed because Dexed's
MIDI-in port never shows up in any Python MIDI library's normal
port-enumeration call (see :mod:`donner_dexed_router.router`), while
``aconnect -l`` lists it reliably - so Dexed's numeric address is found by
parsing that command's output directly rather than through any library's
``list_ports``/``get_output_names``-style convenience call.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

INPUT_CLIENT_SUBSTRING = "DONNER"
INPUT_PORT_PREFERRED_SUBSTRING = "MIDI 1"
INPUT_PORT_AVOID_SUBSTRING = "MIDIIN"
OUTPUT_CLIENT_SUBSTRING = "Dexed"
OUTPUT_PORT_AVOID_SUBSTRING = "announcements"

_ACONNECT_CLIENT_RE = re.compile(r"^client\s+(\d+):\s*'(.*?)'")
_ACONNECT_PORT_RE = re.compile(r"^\s+(\d+)\s+'(.*?)'\s*$")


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
    "Dexed". A captured ``aconnect -l`` also showed Dexed's client exposing
    a second, unrelated "announcements" port (every ALSA client gets one),
    so that one is skipped when another candidate is available.
    """
    matches = [c for c in candidates if OUTPUT_CLIENT_SUBSTRING in c.client_name]
    if not matches:
        raise LookupError(
            f"No ALSA MIDI output port from a client containing {OUTPUT_CLIENT_SUBSTRING!r} "
            f"found. Available outputs: {list(candidates)}"
        )

    data_ports = [c for c in matches if OUTPUT_PORT_AVOID_SUBSTRING not in c.port_name]
    if len(data_ports) == 1:
        return data_ports[0]

    if len(matches) == 1:
        return matches[0]

    raise LookupError(
        f"Multiple ALSA MIDI output ports come from a client containing "
        f"{OUTPUT_CLIENT_SUBSTRING!r} and none is clearly the data port (expected one "
        f"whose port name does not contain {OUTPUT_PORT_AVOID_SUBSTRING!r}): {matches}"
    )


def parse_aconnect_output(text: str) -> list[PortCandidate]:
    """Parse ``aconnect -l`` plain-text output into ``PortCandidate``s.

    Client header lines look like ``client 129: 'Dexed' [type=user,pid=...]``
    and each following indented line like ``    1 'DONNER DMK25Pro MIDI 1'``
    is a port of that client, until the next client header line. Lines like
    ``    Connected From: 20:0`` are connection details, not ports - they
    don't start with a port number, so they don't match the port pattern and
    are skipped.
    """
    candidates: list[PortCandidate] = []
    client_id = None
    client_name = None
    for line in text.splitlines():
        client_match = _ACONNECT_CLIENT_RE.match(line)
        if client_match:
            client_id = int(client_match.group(1))
            client_name = client_match.group(2)
            continue

        port_match = _ACONNECT_PORT_RE.match(line)
        if port_match and client_id is not None:
            candidates.append(
                PortCandidate(
                    client_name=client_name,
                    port_name=port_match.group(2).rstrip(),
                    client_id=client_id,
                    port_id=int(port_match.group(1)),
                )
            )
    return candidates
