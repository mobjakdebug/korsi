# Packaging

Future Fedora packaging belongs here. It will need explicit runtime dependencies, upstream license notices, upgrade and removal tests, and an opt-in session entry that preserves existing desktops.

For 0.2, use the [source launcher](../README.md#start-here). `./tools/build.sh --source` packages the shell, the Niri configuration template and the windowed preview. The user opts into a nested session with `./korsi session`. The local `build/` and `target/` directories are development artifacts and are excluded from version control.
