# 0.5 · Korsi Essentials

**Goal:** On a fresh Fedora 45 desktop, a Persian or English speaker can choose a working download source, install a tool, check for updates and reclaim space. Each action should explain what will change, how much it costs and how to back out. The tools should take no CPU time when closed.

This is the working plan for the next development build. [0.4 · Daily use](roadmap.md#04--daily-use) still needs workstation testing. The [0.4.0-dev.3 release](https://github.com/mobjakdebug/korsi/releases/tag/v0.4.0-dev.3) and its local lab ISO are frozen. They do not include Essentials.

## Work plan

| Order | Deliverable | Acceptance check | Status |
| --- | --- | --- | --- |
| 1 | Mirrors and connectivity | Compare Iranian and international Fedora sources on demand. Show unavailable or stale sources, retain signature verification, test fallback and return to Fedora defaults. | Planned |
| 2 | Apps and Updates | Search a small offline catalog, review package details and download sizes, handle a signed local RPM and review selected updates. Require explicit approval. Test installation, cancellation and failure in a disposable environment. | Planned |
| 3 | Storage | Show actual disk use, preview a narrowly scoped cache cleanup and support recovery. Test changed files, links and unrelated data. | Planned |
| 4 | Welcome and language | Provide a first-run checklist, Persian and English navigation, right-to-left layout, a Persian date and low-data choices. Exercise keyboard controls, narrow windows and persistence. | Planned |
| 5 | Speed and size | Keep the tools on demand. Compare launcher work before and after on the same host and measure the added source payload. Record regressions and test conditions. | Planned |
| 6 | Delivery | Verify source and packaging, run the regression suite and document how to use, reproduce and review each feature. Keep any unverified hardware or release gates open. | Planned |

## Boundaries

- Reuse Forma, Qt Quick and the existing private runtime. Keep existing desktops, login choices, application defaults and hand-edited repository files intact.
- No automatic mirror tests, package downloads, installs, cleanup, telemetry or extra background services. Keep the initial view useful offline. Never ask for a system password in Korsi.
- Use Fedora's package manager and trust store. Show which actions affect Korsi alone and which affect the system. Publish evidence separately for simulated tests, real package transactions and workstations.
- Work in small increments. Reuse the retained local ISO for offline validation and clear temporary build data. Avoid another long emulator run for application work.

## Follow-up

Optional Flatpak integration, broader desktop translation, system network profiles and physical validation have their own dependency and permission costs. Keep these visible as follow-up work. A stable release still needs the [distribution and hardware checks](roadmap.md#remaining-gates-toward-10).
