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

        # alsa-midi (https://github.com/Jajcus/python-alsa-midi) is not
        # packaged in nixpkgs. It is pure Python - cffi dlopen's
        # libasound.so.2 at runtime rather than building a C extension - so
        # package the published wheel directly instead of vendoring a build.
        alsaMidi = pkgs.python3Packages.buildPythonPackage rec {
          pname = "alsa-midi";
          version = "1.0.4";
          format = "wheel";
          src = pkgs.fetchurl {
            url = "https://files.pythonhosted.org/packages/1b/4b/762472e90fc105a0897964f719d40728e6830c91a0f80e1fe90463b05c45/alsa_midi-1.0.4-py3-none-any.whl";
            sha256 = "7ac5f75e657977c2fae3fdb9fdf96dd4697c0567eccfdae9eba87581c2c0b33c";
          };
          propagatedBuildInputs = [ pkgs.python3Packages.cffi ];
          doCheck = false;
        };

        pythonEnv = pkgs.python3.withPackages (ps: [
          alsaMidi
          ps.pytest
        ]);

        # alsa-midi finds libasound.so.2 via a bare `ffi.dlopen("libasound.so.2")`
        # instead of a store-path RPATH, so the loader needs this on its search path.
        libraryPath = pkgs.lib.makeLibraryPath [ pkgs.alsa-lib ];
      in
      {
        devShells.default = pkgs.mkShell {
          packages = [ pythonEnv pkgs.alsa-utils ];
          LD_LIBRARY_PATH = libraryPath;
        };

        apps.default = {
          type = "app";
          program = toString (pkgs.writeShellScript "donner-cc-router" ''
            export PYTHONPATH="${self}:$PYTHONPATH"
            export LD_LIBRARY_PATH="${libraryPath}:$LD_LIBRARY_PATH"
            export PATH="${pkgs.alsa-utils}/bin:$PATH"
            exec ${pythonEnv}/bin/python -m donner_dexed_router "$@"
          '');
        };
      });
}
