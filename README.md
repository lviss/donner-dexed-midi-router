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

- NixOS (or any Nix with flakes enabled). `nix develop` also puts `aconnect`
  (from `alsa-utils`) on `PATH` for the manual steps below; this tool itself
  no longer shells out to it.
- The Donner DMK25 Pro connected and visible to ALSA.
- Dexed running.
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

Both locate the Donner's ALSA sequencer port by matching a client-name
substring ("DONNER") rather than a hardcoded client/port number, since
that number shifts between sessions. The tool creates its own ALSA
sequencer client (named `donner-cc-router`, with a port named `router`)
and connects its input from the Donner.

The Donner exposes two sub-ports, `DONNER DMK25Pro MIDI 1` and
`DONNER DMK25Pro MIDIIN`. A captured `aconnect -l` from the target machine
showed the `MIDI 1` sub-port already wired directly to Dexed, so that is
the one this tool reads from when both are present; if that assumption is
wrong for your setup, the tool will still run but notes/CCs may not route
as expected, and you can adjust `INPUT_PORT_PREFERRED_SUBSTRING` in
`donner_dexed_router/ports.py` to match your hardware instead.

**This tool does not connect itself to Dexed.** ALSA does not allow an
external process to create a new subscription into one of Dexed's
*existing* ports - only Dexed itself, as the owning client, can do that.
This was confirmed on real hardware: `python-rtmidi`, `alsa-midi`, and even
raw `aconnect` addressing all fail identically with a permission error when
trying to connect into Dexed's port from the outside, while manually
selecting a device in Dexed's own Audio/MIDI Settings works immediately
because Dexed creates and subscribes its own new port in that case.

So instead, after launching this tool, select **its** port as Dexed's MIDI
input device, the same way you'd select any other MIDI input:

1. Open Dexed's Audio/MIDI Settings.
2. In the MIDI input device list, select `donner-cc-router` (this tool's
   ALSA client/port name) in place of the Donner.
3. Dexed will now receive the translated/forwarded messages this tool
   sends.

**Troubleshooting:** this tool's ALSA client is re-created each time it's
launched. If Dexed was already running when the tool (re)starts, Dexed may
not notice the new port until you re-open its Audio/MIDI Settings and
re-select it - if nothing seems to be getting through, that's the first
thing to check.

To use a different cartridge folder:

```console
$ python -m donner_dexed_router --cartridge-dir /path/to/cartridges
```

While running, the tool prints a line every time it sends a cartridge or
voice selection, e.g.:

```
Found 32 cartridge(s) in /home/you/.local/share/DigitalSuburban/Dexed/Cartridges
Input:  DONNER DMK25Pro / DONNER DMK25Pro MIDI 1
Output: donner-cc-router / router (select this as Dexed's MIDI input device)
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
