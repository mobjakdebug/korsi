# Korsi: product and engineering plan

## Identity

A beautiful Arch + Hyprland system that feels comfortable from first boot without hiding Linux. Korsi should serve Persian-speaking users and the wider world equally; no mandatory AI, no bundled assistant, no forced accounts. Warm and calm by default, expressive by choice. The installed system should be complete, not padded merely to hit a number.

## Measurable goals, not promises

The desired full installation is roughly 15–22 GB, with useful apps rather than filler; measure actual filesystem use on clean installs and after updates. 30 GB is a constrained minimum to test, not a guarantee: 22 GB installed leaves only 8 GB before filesystem overhead, snapshots, caches, swap and user data. Recommend 50 GB or more until measured. Report ISO size, allocated and apparent disk use, free space and idle RAM with hardware, GPU, services, uptime, package versions and measurement method. No unverified 500 MB, instant rollback or three-second install promises.

## Architecture

1. **Foundation:** Arch repositories and signed packages, archiso, Hyprland, audio, network, authentication and portals. Start with the standard kernel; evaluate alternatives against actual hardware and maintenance cost. This repo's Waybar/Wofi live desktop is a temporary, working-direction prototype, not the future integrated shell.
2. **Korsi Shell:** build a cohesive shell, potentially Quickshell/QML, after validating package availability, maintenance and licensing. Handle launcher, bar, controls and notifications incrementally; use a proven lock implementation, never treat a custom lock as secure until audited.
3. **Lahaf Studio:** GUI and raw configuration coexist. Begin with a small supported settings subset, file watching, validation, atomic writes, history and reversible previews. Preserve comments and unknown syntax; detect conflicts, unsupported constructs and external edits rather than rewriting them. Quickshell widgets should use a documented declarative model. Arbitrary scripts/QML and every possible Hyprland config cannot automatically become lossless editable visual nodes. Expand coverage through tests, never promise 100% bidirectional synchronization upfront.
4. **Sini:** optional GUI/CLI front end to package sources, not a new package format. Native pacman first, then opt-in Flatpak and carefully scoped Distrobox integration; AUR build scripts require explicit review, Snap/AppImage can be evaluated later. Identify source, signature, permissions, size, runtime, updates and removal. A Debian/RPM container does not make every app work or fully isolate it; kernel modules, services, GPU access and desktop integration have limitations. Do not mix foreign packages into the Arch root. Theme support is best-effort, especially in sandboxes.
5. **Gozar:** optional explicit mirror/DNS/proxy settings and connectivity diagnostics with rollback. Separate trusted upstream keys from mirrors; communicate privacy and provider limitations. Persian and English localization, RTL and accessible typography are core requirements.
6. **Recovery:** design Btrfs subvolume layout, bootloader integration and snapshot retention together, with space budgets and tested restoration. Snapshots are not backups; mounted boot partitions, home data, containers and external disks have distinct coverage. Never silently roll back user data. Provide documented TTY recovery and a last-known-good desktop config before considering automatic fallback.

## Delivery milestones

- **0 — Live lab (current):** build ISO in CI, validate in UEFI and BIOS VMs and real hardware; resolve graphics, portals, Wi-Fi, audio and Persian input; publish results and checksums. No installer claims.
- **1 — Installer:** evaluate Calamares packaging and licenses, design safe partitioning, encryption, Btrfs, bootloader and rollback. Test clean installs, dual boot and explicit destructive warnings in disposable VMs. Document networking/offline requirements and release signing.
- **2 — First desktop release:** cohesive theme, reliable shell/session, accessibility, onboarding, hardware support matrix, Persian/English UI and measured storage/RAM. Build a package/update process with recovery and a supported security policy.
- **3 — Lahaf MVP:** edit a few safe appearance settings and shell widgets, raw/visual conflict handling, previews and undo; verify behavior with round-trip and crash tests.
- **4 — Sini and Gozar:** native/Flatpak package experience and opt-in network configuration, then container support after evaluating trust, permissions and space. Android/Waydroid, gaming, commercial drivers and preloaded images are optional profiles subject to licensing, compatibility and storage testing.
- **5 — Community:** user interviews and cited research, threat modeling, documentation, contributor guidelines, translations and issue triage. Avoid deadlines until a team and baseline exist.

## Release gates

CI must build and verify artifacts, and automated checks alone are not evidence of a working installer. Test boot, networking, sound, screen sharing, user permissions, installation, updates, upgrades, restore and space exhaustion on a documented matrix of VM/Intel/AMD/NVIDIA hardware. Provide signed releases, key fingerprints, checksums, transparent update provenance and recovery instructions before public distribution.
