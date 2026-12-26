# Issue 25, item 4 — after-touch coverage

Experimental snapshot of the isolated ingress audit. AI-assisted work with automated tests and AI review. No independent human audit. No accepted certificate or new bound.

From this directory on Linux with Python 3.10+, xz support and GNU utilities, run

    sha256sum -c SHA256SUMS
    ./verify.sh structural

Extract the [published books](https://github.com/mikolalysenko/ratnes/releases/tag/smb-1-1-wip-2026-12-25) and point F7_BOOK at the extracted file.

    export F7_BOOK=/absolute/path/to/books/outdoors-1/first/f7-frames.rltj
    ./verify.sh coverage
    ./verify.sh liftcheck

Structural checks exit 0. Coverage should exit 1 after reporting both lanes. The liftcheck command is a blocked-status placeholder that exits 2. It never invokes a checker. These diagnostics need no cartridge. See [HANDOFF.md](HANDOFF.md) before changing the generator.
