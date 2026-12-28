{ pkgs ? import <nixpkgs> {} }:

pkgs.mkShell {
  packages = [
    (pkgs.python313.withPackages (python: with python; [
      beautifulsoup4 pip setuptools six wheel
    ]))
  ];
}
