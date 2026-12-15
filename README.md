# donner-dexed-midi-router

A manually-launched MIDI router that sits between a Donner DMK25 Pro
keyboard controller and [Dexed](https://asb2m10.github.io/dexed/) and turns
the DMK25 Pro's two control knobs into cartridge and voice selection.

- Knob 1 sends MIDI **CC30**. Values 0-31 select the Nth cartridge (`.syx`
  file) found on disk, by sending that cartridge's raw SysEx bulk-dump bytes
  to Dexed, replacing its currently loaded bank. Values 32-127 are ignored.
- Knob 2 sends MIDI **CC31**. Values 0-31 send an ordinary Program Change
  with that value, selecting a voice within whichever cartridge is
  currently loaded. Values 32-127 are ignored.
- Every other incoming message (notes, pitch bend, other CCs, etc.) is
  forwarded to Dexed unchanged.

This exists because desktop Dexed has no MIDI bank-select mechanism for
switching cartridges; the only way to do it live is to replay a cartridge's
full SysEx bulk dump at it.

## Why this is a script, not a service

It only needs to run while you're actually using Dexed with the DMK25 Pro,
so it is a plain foreground script you start and stop by hand rather than a
background daemon that would otherwise sit around consuming resources.

## Requirements

- NixOS (or any Nix with flakes enabled). `nix develop`/`nix run` also put
  `aconnect` (from `alsa-utils`) on `PATH`, which this tool shells out to in
  order to find Dexed's port (see below).
- The Donner DMK25 Pro connected and visible to ALSA.
- Dexed running, with its ALSA MIDI input port visible.
- A folder of Dexed cartridge `.syx` files. The tool scans this folder at
  startup (not hardcoded to any particular count) and indexes whatever it
  finds, sorted by full path, so cartridges may be nested in
  subdirectories (e.g. `SynprezFM/SynprezFM_01.syx`).
  Default: `~/.local/share/DigitalSuburban/Dexed/Cartridges/`.

## Before you start: disconnect any existing direct wiring

This tool inserts itself between the Donner and Dexed. If they're already
wired together directly (check with `aconnect -l`), disconnect that first
or the Donner's CC30/CC31 will *also* reach Dexed directly as raw CC
messages, defeating the whole point.

```console
$ aconnect -l
# look for a line under the DONNER client's output port that names
# Dexed's input port/client, e.g.:
#   client 20: 'DONNER DMK25Pro' [...]
#     0 'DONNER DMK25Pro MIDI 1'
#         Connecting To: 129:0
$ aconnect -d <donner_client>:<donner_port> <dexed_client>:<dexed_port>
```

Client and port numbers vary between sessions, so read them from your own
`aconnect -l` output rather than copying the example numbers above.

## Running

```console
$ nix develop
$ python -m donner_dexed_router
```

or, without entering a dev shell:

```console
$ nix run .
```

Both locate the Donner and Dexed ALSA sequencer ports by matching
client-name substrings ("DONNER" and "Dexed") rather than hardcoded
client/port numbers, since those numbers shift between sessions. The tool
creates its own ALSA sequencer client (named `donner-cc-router`) and
connects it to both.

The Donner exposes two sub-ports, `DONNER DMK25Pro MIDI 1` and
`DONNER DMK25Pro MIDIIN`. A captured `aconnect -l` from the target machine
showed the `MIDI 1` sub-port already wired directly to Dexed, so that is
the one this tool reads from when both are present; if that assumption is
wrong for your setup, the tool will still run but notes/CCs may not route
as expected, and you can adjust `INPUT_PORT_PREFERRED_SUBSTRING` in
`donner_dexed_router/ports.py` to match your hardware instead.

Port discovery uses the [`alsa-midi`](https://github.com/Jajcus/python-alsa-midi)
library rather than `mido`/`python-rtmidi`. Dexed's MIDI-in port is an ALSA
sequencer port created by JUCE with the `NO_EXPORT` capability set, and that
turns out to be respected by every Python MIDI library's normal
port-*enumeration* call, not just one library's quirk: both
`mido.get_output_names()` (via `python-rtmidi`) and `alsa_midi.SequencerClient.list_ports()`
silently skip it, even though the port is fully connectable and `aconnect`
sees and uses it without issue. So this tool never looks Dexed up through
any library's port-listing call at all - it shells out to `aconnect -l`,
parses its plain-text output for the client named "Dexed" and its numeric
client:port, and connects to that exact address directly via `alsa-midi`'s
lower-level `Port.connect_to()` (which wraps `snd_seq_connect_to` and
doesn't consult any name-based/enumerated lookup). The Donner (input) side
has no such problem and is still found through ordinary enumeration.

To use a different cartridge folder:

```console
$ python -m donner_dexed_router --cartridge-dir /path/to/cartridges
```

While running, the tool prints a line every time it sends a cartridge or
voice selection, e.g.:

```
Found 32 cartridge(s) in /home/you/.local/share/DigitalSuburban/Dexed/Cartridges
Input:  DONNER DMK25Pro / DONNER DMK25Pro MIDI 1
Output: Dexed / DONNER DMK25Pro MIDI 1
Routing CC30/CC31 to cartridge/voice selection. Press Ctrl+C to stop.
Cartridge 3: /home/you/.local/share/DigitalSuburban/Dexed/Cartridges/SynprezFM/SynprezFM_01.syx
Voice 12 (channel 1)
```

Stop it with Ctrl+C.

## Known limitation: cartridge-load/voice-select race

Sending a cartridge's SysEx bulk dump and then immediately sending a
Program Change (e.g. turning both knobs in quick succession) can race
against however long Dexed actually takes to finish loading the dump. If
the Program Change arrives before Dexed has finished applying the bulk
dump, the voice selection may land on the wrong (previous or
partially-loaded) bank.

This tool does not add an artificial delay between the two, because no
real Dexed instance or physical controller was available to measure that
timing, and an unverified guessed delay would be worse than no delay at
all. If you hit this in practice, turn the cartridge knob and wait for its
`Cartridge N: ...` log line before turning the voice knob.

## Testing

The CC-to-output-message mapping is a pure function
(`donner_dexed_router/mapping.py`) decoupled from all ALSA I/O, so it is
unit-tested without any MIDI hardware or a running Dexed:

```console
$ nix develop
$ pytest
```
