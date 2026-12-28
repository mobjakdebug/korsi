# 0.5 · Korsi Software

**0.5.0-dev.2** adds a dedicated installer to the [Essentials tools](essentials.md). Open it from the application menu, search for **Korsi Software** in the nested launcher or run `./korsi software` in a source checkout. It uses the existing Quickshell runtime, Forma and your applied Lahaf theme. [راهنمای فارسی](essentials-fa.md)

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

Use **Ctrl+1** through **Ctrl+6** for Install, Catalog, My apps, Updates, Mirrors and Connection. **Ctrl+F** searches the offline catalog, including exact Fedora package lookups. **Ctrl+L** switches both utilities between English and Persian. A missing runtime can be looked up by package name on Fedora 45. Installing a runtime is a separate choice.

## Formats and recovery

### Fedora RPM

Use an x86-64 or noarch binary RPM up to 1 GiB on Fedora 45. Korsi checks the system trust store and sends the reviewed copy to DNF5 with repositories disabled. Dependencies must already be present. For online installs, use Catalog. Review any requested system changes and authentication in Foot on Wayland. To remove a package, review the proposed transaction with `sudo dnf5 remove PACKAGE`. See [Fedora package details](essentials.md#review-before-changing-the-system).

### AppImage

Use an x86-64 Type 2 AppImage with an embedded SquashFS filesystem. **Add to menu** copies the reviewed image without running it. [My apps](images/software-library.webp) offers **Open** and **Remove**. Launching from the desktop shortcut verifies the saved copy, then runs it with your account’s privileges. If `/dev/fuse` is inaccessible, Korsi requests `APPIMAGE_EXTRACT_AND_RUN=1`. Older runtimes may require FUSE. AppImages can access your files and network.

**Remove** deletes the matching managed copy and its shortcut. It keeps the downloaded file and app settings. An edited shortcut, a different checksum or extra files in the managed directory stop removal. Inspect those files before deciding what to do. The command `./korsi software open ID` accepts the full SHA-256 from `software list` and launches an existing copy.

### Ubuntu and Debian DEB

Use `amd64` or `all` packages compatible with Ubuntu 24.04. Software reads the control archive without running maintainer scripts. On older Python versions Zstandard archives require `dpkg-deb`. The built-in reader limits the compressed control archive to 4 MiB and its unpacked contents to 8 MiB. APT resolves dependencies and makes the final compatibility checks.

You need **Distrobox**, **rootless Podman**, **Foot** and Wayland. Software creates or reuses the `korsi-ubuntu` box with `docker.io/library/ubuntu:24.04`, checks the image name, and passes the reviewed file to APT there. Initial setup can download hundreds of megabytes and require more disk space. Distrobox shares your home directory. Use trusted packages because their scripts can change your files. A DEB may depend on a different Ubuntu release, system services, drivers or other components unavailable in the box.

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

Wine can access your home directory. Prefer standalone installers: files beside the original are excluded from the private copy. A portable EXE may simply run once. Some 32-bit apps need additional Wine components. Windows drivers, programs that require kernel services, particular graphics features, anti-cheat or DRM may be incompatible. Different installers for the same product get separate prefixes, including upgrades.

### Flatpak

Open an application `.flatpakref` up to 256 KiB with an HTTPS repository URL. Review the listed application and runtime sources. Continuing runs `flatpak install --user --from` in Foot on Wayland. This can add a per-user remote and download an app and runtime. Read Flatpak’s permission prompts before agreeing. Use `flatpak list --user` and `flatpak uninstall --user APP_ID` to manage the installation. Standalone `.flatpak` bundles and runtime-only references are outside this release.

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

All five steps have source implementations and [test evidence](testing.md#software-validation). Full Distrobox and Flatpak transactions, successful interactive authorization, physical hardware and broader app compatibility are open. The [roadmap](roadmap.md) tracks the remaining work toward Aurora.
