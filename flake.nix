{
  description = "MIDI CC router between a Donner DMK25 Pro and Dexed";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = import nixpkgs { inherit system; };
        pythonEnv = pkgs.python3.withPackages (ps: with ps; [
          mido
          python-rtmidi
          pytest
        ]);
      in
      {
        devShells.default = pkgs.mkShell {
          packages = [ pythonEnv pkgs.alsa-utils ];
        };

        apps.default = {
          type = "app";
          program = toString (pkgs.writeShellScript "donner-cc-router" ''
            export PYTHONPATH="${self}:$PYTHONPATH"
            exec ${pythonEnv}/bin/python -m donner_dexed_router "$@"
          '');
        };
      });
}
