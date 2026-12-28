with import <nixpkgs> {};

let
  python = pkgs.python3.withPackages (ps: with ps; [
    beautifulsoup4
    pytest
    six
    tomli
  ]);
in
pkgs.mkShell {
  packages = [ python ];
}
