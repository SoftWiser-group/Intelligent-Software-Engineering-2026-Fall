{ pkgs ? import <nixpkgs> {} }:
pkgs.mkShell {
  packages = [ (pkgs.python313.withPackages (ps: [
    ps.beautifulsoup4 ps.six ps.pip ps.setuptools ps.wheel
  ])) ];
}
