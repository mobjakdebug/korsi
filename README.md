# Korsi Linux

Korsi (کُرسی) is an in-development Arch-based desktop: warm, visually coherent, customizable, and welcoming to Persian and international users. The long-term centerpiece is **Lahaf**, a live visual desktop studio, alongside **Sini**, a transparent multi-source software hub.

## What exists today

This repository starts with an **experimental x86_64 live ISO**, assembled from the installed Arch `releng` archiso profile. It includes a Hyprland desktop, Waybar, Wofi, Foot, Firefox, NetworkManager, PipeWire, Persian-capable fonts, Flatpak, Podman and Distrobox. The warm visual theme is an initial direction, not the final Korsi Shell. The live user is `korsi`, automatically logged in with passwordless sudo; the session is disposable and **not secure for untrusted networks**.

**This is not yet an installable distro.** There is no installer, Lahaf, Sini, Gozar, snapshot integration, application containers, preconfigured Flatpak remote or Korsi-specific update system yet. Do not install the live environment to disk by copying it. The development preview booted to the desktop and opened its launcher in a QEMU VM; other hardware and functionality are untested. Use a VM, not your main machine. Read [the roadmap](docs/vision.md) before treating this as a release.

### Live controls

- `Super + Return`: terminal; `Super + D`: app launcher; `Super + E`: files.
- `Super + Q`: close window; `Super + Space`: toggle floating; `Super + F`: fullscreen.
- `Super + 1–4`: switch workspace; add Shift to move a window. `Super + Shift + E`: exit.
- Network and audio are available from the top bar. Changes to the live system are lost on reboot.

## Development preview

[Download the experimental pre-release](https://github.com/mobjakdebug/korsi/releases/tag/v0.1.0-dev.1) or view its real VM screenshots: [desktop](docs/screenshots/desktop.png) and [launcher](docs/screenshots/launcher.png). The ISO is unsigned and is not an installer.

## Build with GitHub Actions

Open **Actions → Build experimental ISO → Run workflow**, select this branch, and download the `korsi-linux-experimental-*` artifact and `SHA256SUMS` when successful. Builds also run on relevant branch pushes. The workflow uses a privileged Arch container on a GitHub-hosted runner; it downloads current rolling-release packages and is not a reproducible or signed release. Artifact retention is seven days. Verify the checksum after downloading; it detects corruption, not malicious replacement of both files.

## Build on an Arch x86_64 machine

Install `archiso`, ensure substantial free disk space and run `sudo ./scripts/build-iso.sh`. The script creates a disposable profile from the host's `/usr/share/archiso/configs/releng`; outputs are in `out/`, work is in `.build/`. Build only in a trusted environment. If interrupted, inspect mounts with `findmnt` before cleanup: archiso may leave bind mounts inside the work tree. Do not blindly recursively delete mounted build directories. Validate with `bash tests/check.sh`; boot testing is still required.

Start the ISO in QEMU/KVM or another VM with UEFI/BIOS, 4+ GiB RAM and graphics acceleration where supported. Secure Boot is not supported. Hyprland in virtual machines may need different graphics settings; a failed session falls back to the live TTY. No storage is modified automatically.

## Project direction

See [vision and engineering plan](docs/vision.md) and [research notes](docs/research.md). Everything here is early-stage and subject to testing, upstream changes and license review. Upstream Arch Linux/archiso retains its own licenses; no Parch or Ryoku source code is copied into this repository.
