# Clipboard and emoji

[فارسی](clipboard-fa.md) · [Run the Wayland shell](../README.md#run-the-wayland-shell) · [Tests](testing.md#clipboard-history)

Inside `./korsi session`, press **Super+V**. If your host desktop opens its own menu, use **Alt+Shift+V** or type `clipboard` in **Alt+Space**. **Alt+V** still toggles a floating window. The picker belongs to Korsi’s nested desktop. It leaves your host shortcuts alone.

## Try it

1. Choose **Turn on history**. Only subsequent copies on this display are eligible.
2. Press **Esc**. In a nested app, copy a line of text. Copy an image in another app using **Copy image**.
3. Press **Super+V** and type part of the line, or type `image`. Click a match or select it with the arrows and **Enter**.
4. The menu closes and your app gets focus back. Use the app’s **Paste** command, usually **Ctrl+V**. In Foot use **Ctrl+Shift+V**. Korsi never types into an app for you.

| First use | History |
| :---: | :---: |
| [![Turn on history with a note about memory and saved pins](images/live-clipboard-start.webp)](images/live-clipboard-start.webp) | [![Text, a picture and a link from three different copies](images/live-clipboard-history.webp)](images/live-clipboard-history.webp) |

**Ctrl+P** saves the selection across restarts. Press it again to remove the saved copy and keep the item in memory. Search checks the short text preview, image dimensions and labels such as `image`, `pinned` and `تصویر`. The full text, including line breaks and spaces, is available when you paste.

| Search | Pinned |
| :---: | :---: |
| [![Searching for make finds Make it yours.](images/live-clipboard-search.webp)](images/live-clipboard-search.webp) | [![A pinned image and text marked Saved](images/live-clipboard-pins.webp)](images/live-clipboard-pins.webp) |

## Characters and shortcuts

**Emoji** and **Symbols** work without enabling history, including in safe mode. Search either language, for example `rocket`, `قلب آبی` or `zwnj`. Choose **ZWNJ** for the invisible half-space in `می‌روم`. The picker has [offline artwork](../THIRD_PARTY.md#bundled-icons); the receiving app renders the pasted Unicode with its own fonts.

| 128 emoji | 32 symbols |
| :---: | :---: |
| [![English emoji search and grinning face selected](images/live-clipboard-emoji.webp)](images/live-clipboard-emoji.webp) | [![Persian symbol grid with half-space selected](images/live-clipboard-symbols.webp)](images/live-clipboard-symbols.webp) |

| Shortcut | Action in the picker |
| --- | --- |
| **Ctrl+1** to **Ctrl+4** | History, Pinned, Emoji, Symbols |
| **Ctrl+L** | Switch English and Persian for this panel |
| **Ctrl+F** | Focus search and select the query |
| **↑ / ↓**, **Page Up / Down** | Move through results. With an empty search, use all four arrows in a grid. |
| **Enter** | Copy the highlighted result and return to your app |
| **Ctrl+H** | Pause or resume recording in History or Pinned after opting in |
| **Ctrl+P** / **Ctrl+Delete** | Toggle a pin / remove the selected item, including its saved copy |
| **Esc** | Cancel the clear prompt or close the menu |

## Memory and privacy

- **Pause before copying secrets.** Some apps mark sensitive copies; many send ordinary text. Korsi skips recognized hints, the initial clipboard and middle-click selections. Pausing stops new entries. You can still use existing items. With working [host integration](architecture.md#host-locking-and-sleep), a reported lock or sleep also suspends collection. Default nested sessions receive no host lock signal.
- **History** holds at most 32 distinct entries and 24 MiB of payloads, including pins. A repeat moves to the front. The oldest unpinned items leave first. Unpinned copies disappear when the helper or shell exits.
- **Pinned** holds at most eight entries totaling 12 MiB. Pins and the on/off preference live in `~/.local/state/korsi/clipboard/state.json` or `$XDG_STATE_HOME/korsi/clipboard/state.json`. This private file is **unencrypted**. Other programs running as you and your backups may be able to read it. Avoid sharing it or screenshots of real history.
- **Clear… → Keep pins** removes unpinned history. **Clear all** also removes pins. Neither changes the active system clipboard or turns off history. To stop recording and remove saved copies, **Pause** first, then **Clear all**. Copy harmless text to replace the current clipboard if needed. Deletion cannot erase independent backups or other managers’ histories.
- Plain UTF-8 text is limited to 512 KiB. PNG, JPEG and WebP input and the resulting PNG must each fit in 8 MiB. Images can have up to 16,777,216 pixels with neither side over 16,384. Use a still image. Files, rich formatting, animation and unsupported or oversized transfers may be skipped.

## Building from source

In addition to the [session requirements](../README.md#run-the-wayland-shell), use C++17, a C compiler, pkg-config, Qt Gui 6.8+, Wayland client headers, `wayland-scanner` and `wayland-protocols` with `staging/ext-data-control/ext-data-control-v1.xml`. Fedora 45 packages: `gcc`, `gcc-c++`, `pkgconf-pkg-config`, `qt6-qtbase-devel`, `wayland-devel` and `wayland-protocols-devel`. Use `qt6-qtimageformats` for WebP support.

```sh
./tools/build.sh
./tools/clipboard.sh    # require the helper; report any missing build inputs
./korsi doctor
./korsi session
```

**History unavailable?** Check the build, the compositor’s `ext_data_control_manager_v1` support and whether another Korsi session has the same state file open. The directory should belong to your user with mode `0700` and the regular file with mode `0600`. Korsi leaves damaged state in place. Exit Korsi before reviewing a private backup or moving that file aside. A new file starts with history off. If a pause cannot be saved, recording stops for this run only. `./korsi session --safe-mode` skips the history helper and its files entirely.
