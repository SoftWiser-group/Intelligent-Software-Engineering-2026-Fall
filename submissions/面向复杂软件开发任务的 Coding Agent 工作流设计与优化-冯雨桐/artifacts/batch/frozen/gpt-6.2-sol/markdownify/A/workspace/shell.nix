{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
  packages = [
    (pkgs.python313.withPackages (ps: [
      ps.beautifulsoup4
      ps.pytest
      ps.setuptools
      ps.six
      ps.wheel
    ]))
  ];
}
