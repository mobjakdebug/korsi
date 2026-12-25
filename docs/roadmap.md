# Korsi Linux roadmap

**Aurora** is the codename for the 1.0 target. The working milestone is **0.1**, the design foundation and interactive desktop prototype. The following gates describe future work; no release dates or performance figures are implied.

## 0.1 · Design foundation

- [x] Original Korsi identity, bundled typography, application artwork and six wallpaper pairs.
- [x] Forma controls and the Eclipse, Porcelain, Tide and Contrast palettes.
- [x] Flow, Edge, Focus and Canvas in a windowed QML desktop, with live editing in Lahaf Studio.
- [x] Keyboard navigation, simulated workspaces and applications, in-memory drafts and optional local Rust profile storage.
- [x] Automated asset, control, interaction and recovery checks; screenshots from the running preview.

## Integration gates after the prototype

1. **Wayland session.** Run a separate, opt-in Niri session. Replace simulated workspaces and app windows with compositor state and desktop-entry launching. Test monitor changes, fractional scaling, input methods, locking and recovery from a shell crash. Keep other login sessions available.
2. **Desktop services.** Integrate audio, display, connectivity, battery and notifications through existing Linux services. Show missing capabilities clearly. Require explicit user action for persistent or privileged changes. Keep profiles data-only and versioned with tested migrations.
3. **Distribution and hardware.** Validate package availability and dependencies on Fedora 45. Establish package provenance, upgrade and rollback tests, and a repeatable x86-64 UEFI image build. Test live media and installation on disposable virtual disks before any physical machine work.
4. **Release readiness.** Resolve project-wide licensing, review upstream notices, complete keyboard and assistive-technology testing and document supported hardware. Measure startup, idle resource use, power and interactive latency under recorded conditions before publishing comparisons.

Keep the desktop usable offline. No telemetry, advertising, mandatory account or bundled AI is planned. No prototype operation should install software globally, modify another desktop session or perform disk maintenance.
