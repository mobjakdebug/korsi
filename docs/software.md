# 0.5 · Korsi Software

**0.5.0-dev.3** checks installed RPM versions before opening the terminal. The installer and the [Essentials tools](essentials.md) share this check, your preferences and your applied Lahaf theme. Open **Korsi Software** from the application menu, search in the nested launcher or run `./korsi software` in a source checkout. [راهنمای فارسی](essentials-fa.md)

[![The Software window showing each supported format and its requirements](images/software.webp)](images/software.webp)

## Try it

Use a regular Linux account, **Quickshell 0.3.2+** and **Python 3.10+**. A desktop file chooser also needs PyGObject and a working desktop portal. In a checkout, keep the launcher at the same path after adding AppImages. Building the Rust helper is optional for Software.

```sh
./korsi software                         # Open the Software window
./korsi install ~/Downloads/Demo.AppImage # Fill the path without executing it
./korsi software inspect ~/Downloads/Demo.AppImage
./korsi software status                  # Detect tools and read preferences
./korsi software list                    # AppImages and Wine environments
./korsi software --safe-mode             # Review only, with saved preferences skipped
```

1. Drop one local file, press **Ctrl+O** to browse or enter a full path. The [Fedora desktop entry](../packaging/fedora/org.korsi.Software.desktop) also accepts a file manager’s **Open With** request. If an AppImage appears as a generic executable, choose it inside Software. Korsi leaves your chosen file associations alone.
2. Select **Review file**. Check the name, location, size and SHA-256 against a checksum from the publisher. **Only RPMs receive signature verification by Korsi.** A matching file format or a SHA-256 calculated locally cannot establish who supplied the file. Decline any unexpected request. **Esc** stops a check or closes a review.
3. Read the action and confirm separately. Korsi makes a private copy and checks the file again. Allow space for the copy, runtime and app. Keep the window open during installation. Close Foot when each terminal step finishes. A closed terminal alone cannot establish success.

**Example: a DEB from Downloads.** Drag the file without holding any keys. The window border lights up and releasing the mouse fills in the path. Korsi leaves the original in Downloads. If your file manager only offers to move the file, use **Browse** or enter its full path.

[![Thunar dragging a Persian-named installer over the highlighted Software window](images/software-drop.webp)](images/software-drop.webp)

Select [**Review file**](images/software-drop-deb.webp) to see the package name, version and checksum. In the example, low-data mode blocks the Ubuntu installation. You can still inspect the file and cancel.

Use **Ctrl+1** through **Ctrl+6** for Install, Catalog, My apps, Updates, Mirrors and Connection. **Ctrl+F** searches the offline catalog, including exact Fedora package lookups. **Ctrl+L** switches both utilities between English and Persian. A missing runtime can be looked up by package name on Fedora 45. Installing a runtime is a separate choice.

## Formats and recovery

### Fedora RPM

Use an x86-64 or noarch binary RPM up to 1 GiB on Fedora 45. Korsi checks the system trust store and sends the reviewed copy to DNF5 with repositories disabled. Dependencies must already be present. For online installs, use Catalog. Review any requested system changes and authentication in Foot on Wayland. To remove a package, review the proposed transaction with `sudo dnf5 remove PACKAGE`. See [Fedora package details](essentials.md#review-before-changing-the-system).

**Review only** means that this version or a newer one is already installed. Korsi compares versions using RPM’s own rules. If the installed version changes during review, start again. Always read the final DNF5 summary and answer **N** if it proposes any unexpected replacement, removal or downgrade. On earlier builds, selecting an older signed local RPM could start a downgrade after confirmation.

**Updating Korsi itself:** Save open designs and documents first. Wait for DNF5 to finish and close Foot. Reopen Korsi to load the new interface. Starting with `0.5.0-dev.3`, replacing a QML file no longer automatically reloads the window while you are editing or reviewing a package. An unsaved draft can still be lost if the process stops.

| Reviewing a signed 0.4 RPM on a 0.5 system | همان بازبینی به فارسی |
| :---: | :---: |
| [![The installed version is newer and Continue to DNF5 is disabled](images/software-rollback.webp)](images/software-rollback.webp) | [![مقایسهٔ نسخهٔ نصب‌شده با نسخهٔ قدیمی‌تر](images/software-rollback-fa.webp)](images/software-rollback-fa.webp) |

### Rolling back a Korsi test upgrade

Use a disposable Fedora 45 system with the [signed lab packages](../packaging/README.md#sign-disposable-copies) and the matching test key already trusted there. Keep a snapshot and back up your profile and user data first. Close Korsi windows and quit any nested session. The commands below change the application package system-wide. They require the same private Quickshell runtime and all dependencies to remain installed.

1. Inspect `previous.rpm` (0.4) and `app1.rpm` (0.5) from the same test set. Check the names, architecture, versions and signatures. Stop if either check fails.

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

3. While using 0.4, Essentials, Software and their AppImage launch command are unavailable. The saved settings, managed copies and shortcuts [survived the test](testing.md#signed-upgrades-and-rollback). To **return to 0.5** offline, use the newer signed application RPM and check it again.

   ```sh
   sudo dnf5 --disable-repo='*' --setopt=localpkg_gpgcheck=True upgrade ./app1.rpm
   rpm -q korsi
   rpm -V korsi korsi-quickshell
   korsi software list
   ```

Changing the application RPM does not undo edits to your files or changes made by other installers. If verification reports differences, review them before starting Korsi again. Do not import a disposable key on your everyday system.

### AppImage

Use an x86-64 Type 2 AppImage with an embedded SquashFS filesystem. **Add to menu** copies the reviewed image without running it. [My apps](images/software-library.webp) offers **Open** and **Remove**. Launching from the desktop shortcut verifies the saved copy, then runs it with your account’s privileges. If `/dev/fuse` is inaccessible, Korsi requests `APPIMAGE_EXTRACT_AND_RUN=1`. Older runtimes may require FUSE. AppImages can access your files and network.

**Remove** deletes the matching managed copy and its shortcut. It keeps the downloaded file and app settings. An edited shortcut, a different checksum or extra files in the managed directory stop removal. Inspect those files before deciding what to do. The command `./korsi software open ID` accepts the full SHA-256 from `software list` and launches an existing copy.

### Ubuntu and Debian DEB

Use `amd64` or `all` packages compatible with Ubuntu 24.04. Software reads the control archive without running maintainer scripts. On older Python versions Zstandard archives require `dpkg-deb`. The built-in reader limits the compressed control archive to 4 MiB and its unpacked contents to 8 MiB. APT resolves dependencies and makes the final compatibility checks.

You need **Distrobox**, **local rootless Podman**, **Foot** and Wayland. Software creates or reuses the `korsi-ubuntu` box with `docker.io/library/ubuntu:24.04` and passes the reviewed file to APT there. Initial setup can download hundreds of megabytes and require more disk space. Distrobox shares your home directory. Use trusted packages because their scripts can change your files. A DEB may depend on a different Ubuntu release, system services, drivers or other components unavailable in the box.

Close Foot after the box is created. A second terminal opens for Ubuntu setup and APT. On later installs only the APT terminal is needed. Wait for the result before closing it. If Software cannot verify the box, check `podman info` and `distrobox list`. The built-in route needs a local Distrobox with the expected image and your usual home folder. Keep an unrelated container named `korsi-ubuntu` or a separate home configuration intact and use your own container workflow instead.

To run a program, export its desktop launcher or remove a package, enter the same box and replace `APP` and `PACKAGE` with the actual application and package names. Review the removal list before agreeing. **Run the last three commands inside the box.**

```sh
distrobox enter --name korsi-ubuntu
distrobox-export --app APP
distrobox-export --app APP --delete
sudo apt remove PACKAGE
```

Export and deletion are separate choices. The box remains available for other applications. Korsi does not convert a DEB to an RPM or run APT on Fedora.

### Windows EXE and MSI

Install Wine separately. **Run with Wine** starts the reviewed program immediately. Each distinct file gets its own Wine prefix, a directory containing Windows settings and installed files. Running the same installer again reuses that directory. **My apps → Manage in Wine** opens the prefix’s uninstaller. The list includes attempted installs, and Korsi keeps the prefix after uninstallation. Use the application’s own menu shortcut when the installer creates one.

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
