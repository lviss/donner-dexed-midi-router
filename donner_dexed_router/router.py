"""ALSA sequencer glue: wires the Donner DMK25 Pro to Dexed through this tool.

The pure CC-to-action mapping lives in :mod:`donner_dexed_router.mapping` so
it can be tested without any of the I/O in this module.
"""

from __future__ import annotations

import argparse
import pathlib

import mido

from .cartridges import find_cartridges
from .mapping import Drop, ForwardUnchanged, SelectCartridge, SelectVoice, route_message
from .ports import select_input_port, select_output_port

DEFAULT_CARTRIDGE_DIR = pathlib.Path.home() / ".local/share/DigitalSuburban/Dexed/Cartridges"
CLIENT_NAME = "donner-cc-router"


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cartridge-dir",
        type=pathlib.Path,
        default=DEFAULT_CARTRIDGE_DIR,
        help=f"Directory containing Dexed .syx cartridge files (default: {DEFAULT_CARTRIDGE_DIR})",
    )
    return parser.parse_args(argv)


def handle_action(action, message, outport, cartridges) -> None:
    """Carry out a routing decision: forward, select, or drop."""
    if isinstance(action, ForwardUnchanged):
        outport.send(message)
    elif isinstance(action, SelectCartridge):
        path = cartridges[action.index]
        outport.send(mido.Message.from_bytes(path.read_bytes()))
        print(f"Cartridge {action.index}: {path}")
    elif isinstance(action, SelectVoice):
        outport.send(mido.Message("program_change", channel=action.channel, program=action.program))
        print(f"Voice {action.program} (channel {action.channel + 1})")
    elif isinstance(action, Drop):
        pass
    else:
        raise AssertionError(f"unhandled routing action: {action!r}")


def main(argv=None) -> None:
    args = parse_args(argv)
    mido.set_backend("mido.backends.rtmidi")

    cartridges = find_cartridges(args.cartridge_dir)
    print(f"Found {len(cartridges)} cartridge(s) in {args.cartridge_dir}")

    input_name = select_input_port(mido.get_input_names())
    output_name = select_output_port(mido.get_output_names())
    print(f"Input:  {input_name}")
    print(f"Output: {output_name}")

    with mido.open_input(input_name, client_name=CLIENT_NAME) as inport, mido.open_output(
        output_name, client_name=CLIENT_NAME
    ) as outport:
        print("Routing CC30/CC31 to cartridge/voice selection. Press Ctrl+C to stop.")
        try:
            for message in inport:
                action = route_message(message, len(cartridges))
                handle_action(action, message, outport, cartridges)
        except KeyboardInterrupt:
            print("Stopped.")
