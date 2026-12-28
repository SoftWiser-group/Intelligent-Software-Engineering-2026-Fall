"""Allow ``python -m markdownify`` to run the command line interface."""

from .main import main

if __name__ == "__main__":
    raise SystemExit(main())
