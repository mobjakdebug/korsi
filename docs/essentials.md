# 0.6 · Korsi Essentials

**Goal:** On a fresh Fedora 45 desktop, a Persian or English speaker can choose a working download source, install a tool, check for updates and reclaim space. Each action should explain what will change, how much it costs and how to back out. The tools should take no CPU time when closed.

Essentials first shipped in `0.5.0-dev.1`. This guide covers **0.6.0-dev.2** and the [upgrade and recovery checks](roadmap.md#upgrades-and-compatibility). [0.4 · Daily use](roadmap.md#04--daily-use) still needs workstation testing. The [0.4.0-dev.3 release](https://github.com/mobjakdebug/korsi/releases/tag/v0.4.0-dev.3) and its local lab ISO are frozen. They do not include Essentials.

[Quick start](../README.md#korsi-essentials) · [راهنمای فارسی](essentials-fa.md) · [Testing evidence](testing.md#essentials-validation) · [Package builds](../packaging/README.md)

## Work plan

| Order | Deliverable | Acceptance check | Status |
| --- | --- | --- | --- |
| 1 | Mirrors and connectivity | Compare Iranian and international Fedora sources on demand. Show unavailable or stale sources, retain signature verification, test fallback and return to Fedora defaults. | Checked: four live sources and [offline routing tests](../tests/essentials.py) |
| 2 | Apps and Updates | Search the offline catalog, review package details and download sizes, handle a signed local RPM and review selected updates. Require explicit approval. Test installation, cancellation and failure in a disposable environment. | Checked: isolated DNF5 transactions and [review controls](../tests/tst_essentials.qml) |
| 3 | Storage | Show actual disk use, preview a narrowly scoped cache cleanup and support recovery. Test changed files, links and unrelated data. | Checked: [disposable thumbnail caches](../core/tests/storage.rs) and [Tumbler regeneration](testing.md#thumbnail-recovery-with-tumbler) |
| 4 | Welcome and language | Provide a first-run checklist, Persian and English navigation, right-to-left layout, a Persian date and low-data choices. Exercise keyboard controls, narrow windows and persistence. | Checked: [Qt navigation](../tests/tst_essentials.qml) and [Persian input](../tests/input.py) |
| 5 | Speed and size | Keep the tools on demand. Compare launcher work before and after on the same host and measure the added source payload. Record regressions and test conditions. | Checked: [offscreen, nested and idle measurements](testing.md#launcher-comparison) and process cleanup |
| 6 | Delivery | Verify source and packaging, run the regression suite and document how to use, reproduce and review each feature. Keep any unverified hardware or release gates open. | Checked for the [source pre-release](testing.md#source-and-package-checks). [Binary and workstation gates](roadmap.md#remaining-gates-toward-10) remain open. |

## Try the tools

Use a regular account with Quickshell 0.3.2+ and Python 3.10+. In a source checkout, run `./tools/build.sh` to enable Storage and load the applied design. The [installed desktop entry](../packaging/fedora/org.korsi.Essentials.desktop) runs `korsi essentials`. In a checkout, prefix the commands with `./`.

| Page | Shortcut | Try this |
| --- | --- | --- |
| `korsi setup` | Ctrl+1 | Switch to فارسی with **Ctrl+L**. Check the date and switch back. **Finish setup** opens Apps and makes it the default. **Show Welcome on launch** reverses the choice. |
| `korsi network` | Ctrl+2 | Read NetworkManager's last report. Enable **Low-data mode** to pause mirror tests and online installs. The catalog works even with an empty cache. |
| `korsi mirrors` | Ctrl+3 | When online, choose **Test mirrors**. Compare the base and updates columns. Select a source, then use **Use Fedora default** to reset it. |
| `korsi apps` | Ctrl+4 | Use **Ctrl+F**, type `فایل`, then **↓** to focus Thunar. On Fedora, **Enter** requests package details. Use **Esc** to cancel the review. |
| `korsi updates` | Ctrl+5 | Choose **Read cache** or **Check for updates**. Select one result to compare the installed and offered versions. Close with **Esc**. |
| `korsi storage` | Ctrl+6 | Scan and [review old thumbnails](../storage/README.md). **Move to recovery** keeps them on disk. Rescan and restore them. Deletion needs a separate review. |

In the sidebar, **↑**, **↓**, **Home** and **End** select a page. **→** enters its controls (**←** in Persian). **F6** returns to the sidebar. **Page Down** and **Page Up** scroll long reviews. Focus starts on **Cancel**. The preview’s `korsi welcome` command remains separate from `korsi setup`.

### Browse the catalog

**Apps → Catalog** shares [Software’s catalog](software.md#browse-fedora). Try **Development** for Python and Rust, **Creative** for Krita and Blender, or **All packages** for all 67,222 Fedora 45 release names offline. **Page Down** and **Page Up** move between pages of 24 packages. **Refresh** adds repository descriptions and versions, including updates. The date shows when this computer built the index. A live package review checks the actual version again.

[![Python and pip cards with versioned packages from Fedora mirrors](images/catalog-en-python.webp)](images/catalog-en-python.webp)

### On a limited connection

Typing a search does not contact a server. **Test mirrors** requests up to 1.5 MiB of HTTPS metadata. The displayed time is the slowest matching response from each mirror. Throughput and availability vary by connection. If only the base matches, Korsi uses the preferred source for the base and Fedora’s configured source for updates. It checks again when using the preference. Existing `.repo` files stay in place.

Opening a package or checking updates can fetch a large index. With low-data mode enabled, Korsi reads only cached metadata, which may be stale. If the cache is empty, turn off low-data mode when you have a suitable connection and explicitly request details or updates. Re-enable it for later use. A trusted [local RPM](images/essentials-local.webp) can be installed offline when its dependencies are already present.

**Example:** [This cached update](images/essentials-update.webp) shows `0.5.0~dev.3-1.fc45` installed and `0.5.0~dev.3-2.fc45` available in a test repository. The 3.9 MiB figure estimates the package download. Reading this screen transferred no package data. **Continue to DNF5** stays disabled for a repository update in low-data mode.

Select **Estimate total** in the review to include dependencies. In the [same update](images/essentials-estimate-update.webp) DNF5 rounded the download to 4 MiB and reported zero net disk change. In the [Mousepad example](images/essentials-estimate.webp) it found 12 packages totaling 3 MiB. Previously downloaded packages may reduce the transfer. **Esc** stops a calculation and leaves the review open. [What the figures include](software.md#estimate-total) · [Terminal example without sudo](software.md#check-the-total-offline)

Press **Esc** to stop a slow check, including an index download or mirror test. Any data already transferred still counts toward your allowance. After continuing to Foot, use DNF5’s own confirmation prompt. Storage changes also run to completion once confirmed.

### Review before changing the system

Use a disposable Fedora 45 x86-64 environment for installation tests. Review the architecture, version, source and download and installed sizes. They cover the selected package alone. For a local `.rpm`, check the full path and SHA-256 as well. Use a signed binary package for `x86_64` or `noarch`, up to 1 GiB, with enough space for a temporary copy. Korsi never imports a key on your behalf.

**Since `0.5.0-dev.3`:** If the same version or a newer one is installed, the catalog and local RPM screens allow review only. A previously downloaded RPM can still be validly signed and out of date. If you need to undo a Korsi test upgrade, see [deliberate rollback](software.md#rolling-back-a-korsi-test-upgrade).

**Continue to DNF5** rechecks your selection and opens Foot on Wayland. `sudo` handles authorization in the terminal. DNF5 lists system changes, including dependencies, and asks for confirmation. Answer **N** to cancel. If you proceed, wait for DNF5 to finish before closing Foot. If the result is uncertain, check the installed version before retrying. [See how cancellation and approval worked in the Fedora Cloud guest](testing.md#fedora-cloud-under-uefi). In the default nested session and safe mode, installation and Storage changes are disabled.

### Diagnostics and recovery

**Storage reports skipped files.** Review the remaining files before trying again. A file manager may have regenerated a thumbnail while its previous copy was in recovery. In [this example](images/essentials-restore.webp), **Restore files** brought back nine thumbnails and kept the two new ones. The two older copies stayed in recovery, taking up 32 KiB. You can leave them there or select **Review deletion** to check the names. Only **Delete permanently** removes those copies. [Recovery rules](../storage/README.md)

**Saving fails even though Home shows free space.** The bars report space on the filesystem. Your account may have a smaller quota. Check your allowance with `quota -s` if available, or ask the system administrator. Keep the original settings file. Moving thumbnails to recovery frees no space, and clearing a separate cache may leave your home quota unchanged. After making space on the right filesystem, check your saved settings and try saving again. [What happened at the quota limit](testing.md#thumbnail-recovery-with-tumbler)

```sh
./korsi essentials status    # Capabilities and saved preferences
./korsi network status       # Local NetworkManager report
./korsi storage scan         # Read-only disk and thumbnail report
./korsi mirrors test         # Explicit HTTPS requests, unless low-data mode is on
./korsi essentials --safe-mode
```

These status commands print JSON. Review any paths and filenames before sharing output. A stale preferences warning means another window saved first. Reload and review that change. A malformed file stays untouched. Safe mode skips the saved design and preferences and blocks downloads. Close all Essentials windows and back up `$XDG_CONFIG_HOME/korsi/essentials/settings.json` (normally `~/.config/korsi/essentials/settings.json`) before moving it aside to restore defaults. [Preference format and helper behavior](architecture.md#korsi-essentials)

## Boundaries

- Reuse Forma, Qt Quick and the existing private runtime. Keep existing desktops, login choices, application defaults and hand-edited repository files intact.
- No automatic mirror tests, package downloads, installs, cleanup, telemetry or extra background services. Keep the initial view useful offline. Never ask for a system password in Korsi.
- Use Fedora's package manager and trust store. Show which actions affect Korsi alone and which affect the system. Publish evidence separately for simulated tests, real package transactions and workstations.
- Work in small increments. Reuse the retained local ISO for offline validation and clear temporary build data. Avoid another long emulator run for application work.

## Follow-up

The second build added [Korsi Software](software.md), including optional per-user Flatpak references. The third added [RPM downgrade protection and recovery checks](testing.md#signed-upgrades-and-rollback), and the fourth added dependency estimates. Broader desktop translation, system network profiles and physical validation remain open. A stable release still needs the [distribution and hardware checks](roadmap.md#remaining-gates-toward-10).
