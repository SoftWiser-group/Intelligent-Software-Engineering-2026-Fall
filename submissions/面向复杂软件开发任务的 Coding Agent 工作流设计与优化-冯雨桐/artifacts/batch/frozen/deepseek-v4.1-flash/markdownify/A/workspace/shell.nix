with import <nixpkgs> {};

mkShell {
  buildInputs = [
    python3
    python3Packages.beautifulsoup4
    python3Packages.six
    python3Packages.pytest
  ];
}
