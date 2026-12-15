"""ALSA sequencer glue: wires the Donner DMK25 Pro to Dexed through this tool.

The pure CC-to-action mapping lives in :mod:`donner_dexed_router.mapping` so
it can be tested without any of the I/O in this module.

Dexed's JUCE-created MIDI-in port is marked with the ALSA ``NO_EXPORT`` port
capability. That is respected by every Python MIDI library's normal
port-*enumeration* call tried so far - ``python-rtmidi`` (via ``mido``)
skips it, and so, it turns out, does ``alsa_midi.SequencerClient.list_ports()``
despite including ``NO_EXPORT`` ports in its own documented behaviour - even
though the port is fully connectable and ``aconnect`` sees and uses it
without issue. So Dexed's address is never looked up through any library's
port-listing call here: :func:`discover_dexed_port` instead runs
``aconnect -l`` and parses its plain-text output (via
:func:`~donner_dexed_router.ports.parse_aconnect_output`) for the numeric
client:port of whichever client is named "Dexed", and that numeric address
is connected to directly with :meth:`alsa_midi.Port.connect_to`, which wraps
``snd_seq_connect_to`` and does not consult any enumerated/by-name port
lookup. The Donner (input) side has no such problem and still uses ordinary
enumeration via ``list_ports(input=True)``.
"""

from __future__ import annotations

import argparse
import pathlib
import subprocess

from alsa_midi import ControlChangeEvent, ProgramChangeEvent, SequencerClient, SysExEvent

from .cartridges import find_cartridges
from .mapping import ControlChange, Drop, ForwardUnchanged, SelectCartridge, SelectVoice, route_message
from .ports import PortCandidate, parse_aconnect_output, select_input_port, select_output_port

DEFAULT_CARTRIDGE_DIR = pathlib.Path.home() / ".local/share/DigitalSuburban/Dexed/Cartridges"
CLIENT_NAME = "donner-cc-router"
PORT_NAME = "router"


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cartridge-dir",
        type=pathlib.Path,
        default=DEFAULT_CARTRIDGE_DIR,
        help=f"Directory containing Dexed .syx cartridge files (default: {DEFAULT_CARTRIDGE_DIR})",
    )
    return parser.parse_args(argv)


def _as_candidates(port_infos) -> list[PortCandidate]:
    return [
        PortCandidate(
            client_name=info.client_name,
            port_name=info.name,
            client_id=info.client_id,
            port_id=info.port_id,
        )
        for info in port_infos
    ]


def discover_dexed_port() -> PortCandidate:
    """Find Dexed's ALSA sequencer port by shelling out to ``aconnect -l``.

    See the module docstring: no Python MIDI library's port-enumeration
    call can find this port, so this bypasses enumeration entirely and
    parses ``aconnect -l``'s plain-text output instead.
    """
    result = subprocess.run(["aconnect", "-l"], capture_output=True, text=True, check=True)
    return select_output_port(parse_aconnect_output(result.stdout))


def handle_action(action, event, client, port, cartridges) -> None:
    """Carry out a routing decision: forward, select, or drop."""
    if isinstance(action, ForwardUnchanged):
        # Clear the addressing the event picked up on receipt so it is
        # re-sent from our port to whatever we're subscribed to (Dexed),
        # instead of back to the address it just arrived on.
        event.source = None
        event.dest = None
        client.event_output(event, port=port)
    elif isinstance(action, SelectCartridge):
        path = cartridges[action.index]
        client.event_output(SysExEvent(path.read_bytes()), port=port)
        print(f"Cartridge {action.index}: {path}")
    elif isinstance(action, SelectVoice):
        client.event_output(ProgramChangeEvent(channel=action.channel, value=action.program), port=port)
        print(f"Voice {action.program} (channel {action.channel + 1})")
    elif isinstance(action, Drop):
        pass
    else:
        raise AssertionError(f"unhandled routing action: {action!r}")
    client.drain_output()


def main(argv=None) -> None:
    args = parse_args(argv)

    cartridges = find_cartridges(args.cartridge_dir)
    print(f"Found {len(cartridges)} cartridge(s) in {args.cartridge_dir}")

    client = SequencerClient(CLIENT_NAME)
    port = client.create_port(PORT_NAME)

    donner = select_input_port(_as_candidates(client.list_ports(input=True)))
    dexed = discover_dexed_port()
    print(f"Input:  {donner.client_name} / {donner.port_name}")
    print(f"Output: {dexed.client_name} / {dexed.port_name}")

    port.connect_from((donner.client_id, donner.port_id))
    port.connect_to((dexed.client_id, dexed.port_id))

    print("Routing CC30/CC31 to cartridge/voice selection. Press Ctrl+C to stop.")
    try:
        while True:
            event = client.event_input()
            if isinstance(event, ControlChangeEvent):
                cc = ControlChange(control=event.param, value=event.value, channel=event.channel)
            else:
                cc = None
            action = route_message(cc, len(cartridges))
            handle_action(action, event, client, port, cartridges)
    except KeyboardInterrupt:
        print("Stopped.")
