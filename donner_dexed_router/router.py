"""ALSA sequencer glue: wires the Donner DMK25 Pro to Dexed through this tool.

The pure CC-to-action mapping lives in :mod:`donner_dexed_router.mapping` so
it can be tested without any of the I/O in this module.

This tool only creates its own stably-named ALSA sequencer port and writes
translated messages to it; it does not search for or connect to a Dexed
port at all. That is not an oversight: an external process cannot create a
new ALSA sequencer subscription into one of Dexed's existing ports - only
Dexed itself, as the owning client, can do that (confirmed on real hardware
across ``python-rtmidi``, ``alsa-midi``, and raw ``aconnect`` addressing,
all of which fail identically with a permission error). Getting this tool's
output into Dexed is therefore a one-time manual step: select this tool's
port (named ``donner-cc-router``) as Dexed's MIDI input device in Dexed's
own Audio/MIDI Settings, the same panel used to select the Donner directly
before this tool existed. See the README for the full walkthrough. The
Donner (input) side has no such restriction and is found through ordinary
ALSA sequencer port enumeration.
"""

from __future__ import annotations

import argparse
import pathlib

from alsa_midi import ControlChangeEvent, ProgramChangeEvent, SequencerClient, SysExEvent

from .cartridges import find_cartridges
from .mapping import ControlChange, Drop, ForwardUnchanged, SelectCartridge, SelectVoice, route_message
from .ports import PortCandidate, select_input_port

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
    print(f"Input:  {donner.client_name} / {donner.port_name}")
    print(f"Output: {CLIENT_NAME} / {PORT_NAME} (select this as Dexed's MIDI input device)")

    port.connect_from((donner.client_id, donner.port_id))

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
