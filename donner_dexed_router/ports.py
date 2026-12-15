"""ALSA sequencer port selection by client/port name substring.

Port and client numbers shift between sessions, so ports are matched by
name substring instead. These functions operate on plain lists of port
name strings, so they are unit-testable without any ALSA hardware.
"""

from __future__ import annotations

from typing import Sequence

INPUT_SUBSTRING = "DONNER"
INPUT_PREFERRED_SUBSTRING = "MIDI 1"
INPUT_AVOID_SUBSTRING = "MIDIIN"
OUTPUT_SUBSTRING = "Dexed"


def select_input_port(names: Sequence[str]) -> str:
    """Pick the Donner sub-port that carries note/CC data.

    The Donner exposes two sub-ports; a captured ``aconnect -l`` showed the
    one containing "MIDI 1" (not "MIDIIN") already wired to Dexed, so that
    one is preferred when both are present. If only one DONNER port is
    found at all, it is used regardless of its exact label.
    """
    candidates = [name for name in names if INPUT_SUBSTRING in name]
    if not candidates:
        raise LookupError(
            f"No ALSA MIDI input port containing {INPUT_SUBSTRING!r} found. "
            f"Available inputs: {list(names)}"
        )

    preferred = [
        name
        for name in candidates
        if INPUT_PREFERRED_SUBSTRING in name and INPUT_AVOID_SUBSTRING not in name
    ]
    if preferred:
        return preferred[0]

    if len(candidates) == 1:
        return candidates[0]

    raise LookupError(
        f"Multiple ALSA MIDI input ports contain {INPUT_SUBSTRING!r} and none is "
        f"clearly the data port (expected one containing {INPUT_PREFERRED_SUBSTRING!r}): "
        f"{candidates}"
    )


def select_output_port(names: Sequence[str]) -> str:
    """Pick the Dexed ALSA sequencer port by name substring."""
    candidates = [name for name in names if OUTPUT_SUBSTRING in name]
    if not candidates:
        raise LookupError(
            f"No ALSA MIDI output port containing {OUTPUT_SUBSTRING!r} found. "
            f"Available outputs: {list(names)}"
        )
    if len(candidates) > 1:
        raise LookupError(
            f"Multiple ALSA MIDI output ports contain {OUTPUT_SUBSTRING!r}, expected "
            f"exactly one: {candidates}"
        )
    return candidates[0]
