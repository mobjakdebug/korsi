# 0.6 · Korsi Software

**0.6.0-dev.2** opens directly to a bilingual Fedora catalog. Pick an app, language or package. Software and [Essentials](essentials.md) share the catalog, mirror settings, [dependency estimates](#estimate-total) and applied Lahaf theme. [راهنمای فارسی](essentials-fa.md)

[![Korsi Software showing Discover, the language collection and everyday apps](images/catalog-en.webp)](images/catalog-en.webp)

## Try it

Use a regular Linux account, **Quickshell 0.3.2+** and **Python 3.10+**. A desktop file chooser also needs PyGObject and a working desktop portal. In a checkout, keep the launcher at the same path after adding AppImages. Building the Rust helper is optional for Software.

```sh
./korsi software                         # Open Catalog
./korsi install                          # Open Install
./korsi install ~/Downloads/Demo.AppImage # Fill the path without executing it
./korsi software inspect ~/Downloads/Demo.AppImage
./korsi software status                  # Detect tools and read preferences
./korsi software list                    # AppImages and Wine environments
./korsi software --safe-mode             # Review only, with saved preferences skipped
```

## Browse Fedora

1. Open **Korsi Software** from the application menu or run `./korsi software`. **Discover** shows everyday apps. Choose **Languages & tools** for Python, Rust, Go, Node.js, GCC, OpenJDK, Cargo, pip and editors. Seven categories contain 62 handpicked entries with English and Persian descriptions.
2. Press **Ctrl+F** and try `python`, `gcc-c++`, `پایتون` or `ویرایش`. Typing searches this computer. App cards appear first. **All packages** lets you browse the full alphabetical list, including libraries and tools. Use **Page Down** and **Page Up** or the arrows beside the package count. Each page shows up to 24 repository rows. A card on page one replaces the matching package row.
3. **Refresh** on Fedora 45 x86-64 asks DNF5 for the latest available x86-64 and noarch packages from `fedora` and `updates`. Refresh adds descriptions, versions, architectures, repositories and download sizes. The date is the local indexing date. **Mirrors** lets you choose Isfahan University of Technology, 23M, kernel.org, Princeton or Fedora defaults. Korsi checks the base and updates separately and falls back to Fedora for each unverified source.
4. Select a card or row to [review the actual package](images/catalog-en-rust.webp). Keyboard users can press **↓** from search and **Enter** on a result. Check the version, source and size. **Estimate total** includes dependencies. **Continue to DNF5** opens Foot for system authorization and the final transaction. DNF5 resolves required dependencies together. Read the list and answer **N** to cancel. Already installed and older versions are review-only.

| Development | Search after a refresh |
| :---: | :---: |
| [![Python, Rust, Go, Node.js, Java and more in Development](images/catalog-en-development.webp)](images/catalog-en-development.webp) | [![Python and pip cards above the matching Fedora packages](images/catalog-en-python.webp)](images/catalog-en-python.webp) |

### Find a newly published tool

Leave your search in place and choose **Refresh**. In this example, Fedora added `lazygit` after the release list shipped. The result appeared under the same search once Software had indexed `updates`.

| Before refresh | After refresh |
| :---: | :---: |
| [![No match for lazygit in the bundled list](images/catalog-refresh-before.webp)](images/catalog-refresh-before.webp) | [![LazyGit from Fedora updates in the same window](images/catalog-refresh-after.webp)](images/catalog-refresh-after.webp) |

Select a result and choose **Estimate total**. On our test desktop [LazyGit needed two packages totaling 12 MiB](images/catalog-lazygit-estimate.webp). The [Zig compiler needed seven totaling 97 MiB](images/catalog-zig-estimate.webp). DNF5 reuses installed dependencies. In a [separate installation test](testing.md#dependency-reuse), installing Thunar first reduced the download for Ristretto from 30 RPMs to one.

**Updating from 0.6.0-dev.1?** Choose **Refresh** once, or **Read cache** in low-data mode, to update the saved list. This corrects [two version choices](testing.md#version-selection) where Fedora changed the package architecture. The previous index remains available until a successful rebuild. Opening a review always checks the available builds again.

### On a limited connection

The **299,399-byte** bundled list contains 67,222 distinct Fedora 45 release package names. It works on first launch, offline and in safe mode. You need Fedora 45 x86-64 and DNF5 for details and installation. Only the names and curated cards ship with the app. The RPMs are downloaded when you authorize installation.

**Refresh** and package details can fetch tens of megabytes of repository metadata. **Esc** stops a check. **Connection → Low-data mode** changes Refresh to **Read cache** and blocks online installation. Read cache can rebuild the catalog from DNF5’s local data, which may be old or missing. A failed refresh keeps the previous index. If a newer package is missing and you know its exact name, use **Check exact package name**. This performs a separate Fedora lookup.

Our [verified snapshot](testing.md#fedora-software-catalog) had [68,642 names](images/catalog-en-all.webp). Counts change as Fedora publishes updates. Repository descriptions use the upstream text. Persian translations cover controls and curated cards. [Persian search](images/catalog-fa-python.webp) · [Small display](images/catalog-fa-small.webp)

Use **Ctrl+1** through **Ctrl+6** for Catalog, Install, My apps, Updates, Mirrors and Connection. **Ctrl+L** switches Software and Essentials between English and Persian. **F6** returns to the sidebar.

## Install a local file

1. Drop one local file, press **Ctrl+O** to browse or enter a full path. The [Fedora desktop entry](../packaging/fedora/org.korsi.Software.desktop) also accepts a file manager’s **Open With** request. If an AppImage appears as a generic executable, choose it inside Software. Korsi leaves your chosen file associations alone.
2. Select **Review file**. Check the name, location, size and SHA-256 against a checksum from the publisher. **Only RPMs receive signature verification by Korsi.** A matching file format or a SHA-256 calculated locally cannot establish who supplied the file. Decline any unexpected request. **Esc** stops a check or closes a review.
3. Read the action and confirm separately. Korsi makes a private copy and checks the file again. Allow space for the copy, runtime and app. Keep the window open during installation. Close Foot when each terminal step finishes. A closed terminal alone cannot establish success.

**Example: a DEB from Downloads.** Drag the file without holding any keys. The window border lights up and releasing the mouse fills in the path. Korsi leaves the original in Downloads. If your file manager only offers to move the file, use **Browse** or enter its full path.

[![Thunar dragging a Persian-named installer over the highlighted Software window](images/software-drop.webp)](images/software-drop.webp)

Select [**Review file**](images/software-drop-deb.webp) to see the package name, version and checksum. In the example, low-data mode blocks the Ubuntu installation. You can still inspect the file and cancel.

### Finding a missing tool

On Fedora 45, choose **Review setup** in a [file review](images/catalog-runtime.webp) or select the format in [Install](images/catalog-install.webp). Software offers Wine for Windows installers, Flatpak for `.flatpakref`, and [Distrobox and Podman together](images/catalog-ubuntu-estimate.webp) when both are missing for Ubuntu. If you already have one of those two tools, Software asks for the other. Tools are shared across installers. The Ubuntu image, Flatpak runtimes and individual apps can require further downloads.

After setup, **Review file** checks the original selection again. Setting up a tool never runs your installer. If you’re following the [0.5 installer](images/software.webp) or its [manual Wine lookup](images/software-query.webp), the new setup button takes you directly to the package review.

### Estimate total

In a Fedora package or update review, press **Tab** from **Cancel**, then **Space** on **Estimate total**. Korsi asks DNF5 to use the local index. This step works in low-data mode and needs no password, download or installation. **Esc** during the calculation stops it and keeps the review open. Press **Esc** again to leave the review.

[![Wine: 11.6 KiB for the selected package, 189 RPMs totaling 453 MiB and 2 GiB of extra disk space with dependencies](images/software-estimate.webp)](images/software-estimate.webp)

**This RPM** shows the selected package alone. The [earlier review](images/software-cost.webp) shows why this matters: `wine` contains no installed files of its own. It asks for the packages that supply Wine. Our [minimal Fedora 45 system](testing.md#download-estimates-with-dependencies) needed **189 RPMs and a 452.8 MiB download**. DNF5 rounded that to 453 MiB in its summary. Previously downloaded RPMs can reduce the transfer. The disk figure is the net change after replacing old versions. Allow extra space for downloads and temporary files.

If you see [no estimate](images/software-estimate-missing.webp), you can still cancel. The cache may be incomplete or the transaction may have an unfamiliar format. Check the package again when you have a connection. If the package changed, start a new review. **Continue to DNF5** is a separate choice. Read the final figures in Foot and answer **N** to stop. Repository metadata can change between the estimate and installation.

### Check the total offline

On Fedora 45, you can preview a Wine installation in a terminal **without sudo**. Run this as your usual user. It needs cached metadata for the standard `fedora` and `updates` repositories. `--cacheonly` keeps the check offline. `--assumeno` declines the transaction.

```sh
dnf5 --no-plugins --cacheonly --assumeno --setopt=assumeyes=False \
  --repo=fedora --repo=updates '--setopt=*.skip_if_unavailable=False' \
  --setopt=install_weak_deps=False install --no-allow-downgrade -- wine
```

Read **Need to download** and the disk-space line below it. After the summary, “Operation aborted by the user” and exit status 1 are expected. If DNF5 reports a missing cache instead, there is no estimate. A custom mirror can have a separate cache. A later install can use newer metadata and a different package cache, so check the final totals again.

## Updating a source installation

**Keep the same folder path if you added AppImages.** Each menu shortcut records the full path of the Korsi launcher that added it. A symbolic link resolves to the actual folder. Korsi leaves your existing shortcuts alone when you open a second checkout.

1. Save your work, quit Korsi and back up any local edits. In the old folder, run `./korsi --version` and `./korsi software list`. Keep the original installers.
2. For a Git checkout, update the same checkout after reviewing your changes. For a downloaded release, get the project’s `.tar.gz` and `SHA256SUMS` together from [Releases](https://github.com/mobjakdebug/korsi/releases). Run `sha256sum --check SHA256SUMS` in the download folder. Extract into an empty directory. Rename the old folder to a backup name, then move the new folder to the old folder’s exact location. Keep the backup until you have checked the update.
3. Run `./korsi --version` and `./korsi software list` again. If you use Storage or the nested session, rebuild the matching helper with `./tools/build.sh`. Try a trusted AppImage from its menu shortcut and check your preferences.

If a shortcut stopped working after moving Korsi, restore the launcher at its original location. To go back, close Korsi and swap the two folders back. This changes the source in use. It leaves your designs, installed applications and their settings in place. [Source upgrade and recovery test](testing.md#source-upgrade-and-appimage-shortcuts)

## Formats and recovery

### Fedora RPM

Use an x86-64 or noarch binary RPM up to 1 GiB on Fedora 45. Korsi checks the system trust store and sends the reviewed copy to DNF5 with repositories disabled. Dependencies must already be present. For online installs, use Catalog. Review any requested system changes and authentication in Foot on Wayland. To remove a package, review the proposed transaction with `sudo dnf5 remove PACKAGE`. See [Fedora package details](essentials.md#review-before-changing-the-system).

**Review only** can mean that this version or a newer one is already installed. Korsi compares versions using RPM’s own rules. Always read the final DNF5 summary and answer **N** if it proposes any unexpected replacement, removal or downgrade. On earlier builds, selecting an older signed local RPM could start a downgrade after confirmation.

**“The package or source changed.”** Another window may have installed the update while you were reading the review. Check the file and its source, then choose [**Review file** again](images/software-changed.webp). In [this example](images/software-installed.webp) the installed version now matches the file. Choose **Cancel**. No further installation is needed.

**Updating the Korsi RPM:** Save open designs and documents first. Wait for DNF5 to finish and close Foot. Reopen Korsi to load the new interface. Starting with a running copy of `0.5.0-dev.3`, replacing a QML file no longer automatically reloads the window while you are editing or reviewing a package. [See the open Studio draft after an upgrade](testing.md#updating-with-studio-and-software-open). An unsaved draft can still be lost if the process stops.

| Reviewing a signed 0.4 RPM on a 0.5 system | همان بازبینی به فارسی |
| :---: | :---: |
| [![The installed version is newer and Continue to DNF5 is disabled](images/software-rollback.webp)](images/software-rollback.webp) | [![مقایسهٔ نسخهٔ نصب‌شده با نسخهٔ قدیمی‌تر](images/software-rollback-fa.webp)](images/software-rollback-fa.webp) |

### Rolling back a Korsi test upgrade

Use a disposable Fedora 45 system with the [signed lab packages](../packaging/README.md#sign-disposable-copies) and the matching test key already trusted there. Keep a snapshot and back up your profile and user data first. Close Korsi windows and quit any nested session. The commands below change the application package system-wide. They require the same private Quickshell runtime and all dependencies to remain installed.

1. Inspect `previous.rpm` (0.4) and `app1.rpm` (the newer Korsi build) from the same test set. Check the names, architecture, versions and signatures. Stop if either check fails.

   ```sh
   rpm -q korsi korsi-quickshell
   rpm -qp ./previous.rpm ./app1.rpm
   rpmkeys --define '_pkgverify_level all' -K ./previous.rpm ./app1.rpm
   ```

2. To **return to 0.4**, explicitly request the downgrade. Check that only the intended Korsi package will change. Decline with **N** or confirm with **Y**. Wait for completion, then verify the result.

   ```sh
   sudo dnf5 --disable-repo='*' --setopt=localpkg_gpgcheck=True downgrade ./previous.rpm
   rpm -q korsi
   rpm -V korsi korsi-quickshell
   ```

3. While using 0.4, Essentials, Software and their AppImage launch command are unavailable. The saved settings, managed copies and shortcuts [survived the 0.5 test](testing.md#signed-upgrades-and-rollback). To **return to the newer build** offline, use the newer signed application RPM and check it again.

   ```sh
   sudo dnf5 --disable-repo='*' --setopt=localpkg_gpgcheck=True upgrade ./app1.rpm
   rpm -q korsi
   rpm -V korsi korsi-quickshell
   korsi software list
   ```

Changing the application RPM does not undo edits to your files or changes made by other installers. If verification reports differences, review them before starting Korsi again. Do not import a disposable key on your everyday system.

### AppImage

Use an x86-64 Type 2 AppImage with an embedded SquashFS filesystem. **Add to menu** copies the reviewed image without running it. [My apps](images/software-library.webp) offers **Open** and **Remove**. Launching from the desktop shortcut verifies the saved copy, then runs it with your account’s privileges. The runtime normally [mounts the app with FUSE](testing.md#appimage-with-fuse). If `/dev/fuse` is inaccessible, Korsi requests `APPIMAGE_EXTRACT_AND_RUN=1`. Older runtimes may require FUSE. AppImages can access your files and network.

**Remove** deletes the matching managed copy and its shortcut. It keeps the downloaded file and app settings. An edited shortcut, a different checksum or extra files in the managed directory stop removal. Inspect those files before deciding what to do. The command `./korsi software open ID` accepts the full SHA-256 from `software list` and launches an existing copy.

**If adding a copy fails:** Keep the original. Check **My apps** or `./korsi software list` before trying again. Your account needs room for a second copy, its library record and its shortcut. If the disk appears to have enough space, [check your home quota](essentials.md#diagnostics-and-recovery). After making space, review the same file again. [Tests with an enforced quota](testing.md#interrupted-saves-at-the-home-quota)

### Ubuntu and Debian DEB

Use `amd64` or `all` packages compatible with Ubuntu 24.04. Software reads the control archive without running maintainer scripts. On older Python versions Zstandard archives require `dpkg-deb`. The built-in reader limits the compressed control archive to 4 MiB and its unpacked contents to 8 MiB. APT resolves dependencies and makes the final compatibility checks.

You need **Distrobox**, **local rootless Podman**, **Foot** and Wayland. Software creates or reuses the `korsi-ubuntu` box with `docker.io/library/ubuntu:24.04` and passes the reviewed file to APT there. Initial setup can download hundreds of megabytes and require more disk space. Distrobox shares your home directory. Use trusted packages because their scripts can change your files. A DEB may depend on a different Ubuntu release, system services, drivers or other components unavailable in the box.

In [this GNU Hello example](images/software-ubuntu.webp), the name in the package is `hello` even though the file is named `سلام دنیا.deb`. Check the package name, version and checksum before selecting **Continue to Ubuntu**. If you choose **Cancel** here, Software leaves the Ubuntu environment alone.

1. **First use:** Wait for Distrobox to report [that it created `korsi-ubuntu`](images/software-ubuntu-create.webp). Close that Foot window to continue. In our offline test Distrobox used a generic icon because it could not download one.
2. **Package installation:** The second terminal shows [Ubuntu setup and APT](images/software-ubuntu-apt.webp). On later installs only the APT terminal is needed. APT sees a private copy named `reviewed.deb`. Read the result before closing Foot. For this example, APT installed `hello` without a further prompt. It warned that `_apt` could not read the private copy, so Ubuntu’s root account read it. Leave your home permissions intact.
3. **Check the result:** Run `distrobox enter --name korsi-ubuntu --no-workdir -- hello` for this example. The [guest test](testing.md#ubuntu-on-rootless-podman) printed `Hello, world!`. For other packages use the command supplied by the publisher. The command name can differ from the package name.

If Software cannot verify the box, check `podman info` and `distrobox list`. The built-in route needs a local Distrobox with the expected image and your usual home folder. Keep an unrelated container named `korsi-ubuntu` or a separate home configuration intact and use your own container workflow instead.

To manage an installed app, enter the box with `distrobox enter --name korsi-ubuntu`. Choose the command you need **inside Ubuntu**. Replace `APP` and `PACKAGE` with the actual application and package names. Review the removal list before agreeing.

```sh
distrobox-export --app APP           # Add an Ubuntu desktop entry to your menu
distrobox-export --app APP --delete  # Remove just the exported entry
sudo apt remove PACKAGE              # Remove the Ubuntu package
```

Export and deletion are separate choices. The box remains available for other applications. Korsi does not convert a DEB to an RPM or run APT on Fedora.

### Windows EXE and MSI

Choose **Review setup** if Wine is missing. **Run with Wine** starts the reviewed program immediately. Each distinct file gets its own Wine prefix, a directory containing Windows settings and installed files. Running the same installer again reuses that directory. **My apps → Manage in Wine** opens the prefix’s uninstaller. The list includes attempted installs, and Korsi keeps the prefix after uninstallation. Use the application’s own menu shortcut when the installer creates one.

For example, we tested [7-Zip 26.06](testing.md#windows-installers) using both EXE installers and the x64 MSI. In each environment we selected **7-Zip → Remove** in Wine. The MSI opened a setup wizard again to finish removal. To find the right environment if you installed several versions, compare the first twelve characters of the installer’s SHA-256 with the entry in **My apps**.

| After running the x64 EXE | After choosing Remove in Wine |
| :---: | :---: |
| [![7-Zip 26.06 installed in the test environment](images/software-wine.webp)](images/software-wine.webp) | [![Wine showing the selected 7-Zip environment and its uninstaller](images/software-wine-remove.webp)](images/software-wine-remove.webp) |

Wine can access your home directory. Prefer standalone installers: files beside the original are excluded from the private copy. A portable EXE may simply run once. Some 32-bit apps need additional Wine components. Windows drivers, programs that require kernel services, particular graphics features, anti-cheat or DRM may be incompatible. Different installers for the same product get separate prefixes, including upgrades.

### Flatpak

Open an application `.flatpakref` up to 256 KiB with an HTTPS repository URL. Check the application ID, repository and runtime source. Continuing runs `flatpak install --user --from` in Foot on Wayland. Flatpak may ask separately about keeping the source, fetching the runtime and installing the app. Read the permission prompts before agreeing. Standalone `.flatpak` bundles and runtime-only references are outside this release.

| Check the two source URLs | Check the runtime, permissions and download in Foot |
| :---: | :---: |
| [![Software reviewing a local test Flatpak reference with a Persian filename](images/software-flatpak.webp)](images/software-flatpak.webp) | [![Flatpak installing a test runtime and an app that requests Wayland access](images/software-flatpak-foot.webp)](images/software-flatpak-foot.webp) |

The screenshots show a private [test repository](testing.md#flatpak-installation-and-cleanup). **Cancelling in Foot or uninstalling an app may leave a source configured for your account.** To check what remains, run:

```sh
flatpak list --user --columns=application,origin
flatpak remotes --user --columns=name,url,options
```

Use `flatpak uninstall --user APP_ID` for the chosen app. Check the lists again. Remove a source with `flatpak remote-delete --user NAME` only if you recognize it and no apps or runtimes still need it. Replace `APP_ID` and `NAME` with the values from the lists. Korsi never deletes shared runtimes or sources automatically.

## Data and permissions

Software accepts regular local files without symbolic links. The general limit is 4 GiB; RPM and Flatpak reference limits are smaller. Use trusted sources. Wine prefixes and Distrobox containers provide compatibility and may read or change your user data. **Low-data mode** pauses Wine, Ubuntu and Flatpak setup and online DNF5 transactions. AppImages can still be added or launched. Programs you run independently control their own network access.

The default nested session and safe mode allow inspection only. `--devices` on the nested session enables actual changes. Software and Essentials share [preferences](architecture.md#korsi-essentials). Managed copies and prefixes live under `$XDG_DATA_HOME/korsi/software/<sha256>/`, normally `~/.local/share/korsi/software/`. AppImage shortcuts live under `$XDG_DATA_HOME/applications/`. Uninstalling Korsi leaves these user files in place. Back up your data before managing prefixes or changing the launcher location.

## Delivery plan

| Step | Work | Acceptance check |
| --- | --- | --- |
| 1 | A dedicated Software window with the offline catalog, local files, library, updates and mirror controls | Open from a menu, shortcut, file manager or command line. Enter a path, browse or drop a single local file. |
| 2 | Native packages and AppImages | Preserve signed RPM review and DNF5 confirmation. Add an AppImage to the current user's menu, launch the reviewed copy and remove it without touching the original. |
| 3 | Ubuntu and Windows compatibility | Use an Ubuntu Distrobox for DEBs and separate Wine prefixes for Windows installers. Offer clear requirements and block incompatible files. |
| 4 | Flatpak and limited connections | Support per-user Flatpak references. Keep download-dependent routes disabled in low-data mode. |
| 5 | Validation and delivery | Check English and Persian navigation, altered files, missing tools and cancellation. Publish source and keep real application compatibility results separate. |

All five steps have source implementations and [test evidence](testing.md#software-validation). The [roadmap](roadmap.md) tracks the remaining work toward Aurora, including tests on physical workstations and with more applications.
