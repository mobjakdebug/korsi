# Third-party notices

These notices apply to the listed files and dependencies. They do not grant a project-wide license to the original Korsi source, branding or wallpapers.

## Bundled fonts

The variable TrueType files in [assets/fonts](assets/fonts/) use the SIL Open Font License 1.1. Each file retains its own name and copyright metadata.

| Typeface | Upstream | Notice |
| --- | --- | --- |
| Inter 4.001 | [The Inter Project Authors](https://github.com/rsms/inter) | [Inter OFL](assets/fonts/Inter-OFL.txt) |
| JetBrains Mono 2.211 | [The JetBrains Mono Project Authors](https://github.com/JetBrains/JetBrainsMono) | [JetBrains Mono OFL](assets/fonts/JetBrainsMono-OFL.txt) |
| Vazirmatn 33.003 | [The Vazirmatn Project Authors](https://github.com/rastikerdar/vazirmatn) | [Vazirmatn OFL](assets/fonts/Vazirmatn-OFL.txt) |

The Korsi wordmarks and installer lockup use outlined Inter lettering. The geometric K is drawn separately.

## Bundled icons

- [Lucide](assets/icons/lucide/): 58 unmodified SVGs from [`lucide-static` 0.468.0](https://www.npmjs.com/package/lucide-static/v/0.468.0). Copyright Lucide Contributors, with portions from Feather by Cole Bemis. See the [ISC notice](assets/icons/lucide/LICENSE) and [Feather MIT notice](assets/icons/lucide/FEATHER-LICENSE). Forma tints these files at display time.
- [Papirus](assets/icons/papirus/): five unmodified 64 px SVG source files from [Papirus Icon Theme, revision `e37bfc3183`](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme/tree/e37bfc3183379430e26bf46769c7e8cd715a8c10/Papirus/64x64), by Alexey Varfolomeev and the [Papirus contributors](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme/blob/e37bfc3183379430e26bf46769c7e8cd715a8c10/AUTHORS), under the [GNU GPL v3](assets/icons/papirus/LICENSE). The source paths are `places/folder-blue.svg` and `apps/{accessories-text-editor,firefox,multimedia-photo-viewer,utilities-terminal}.svg`.

Firefox is a trademark of the Mozilla Foundation. The preview tile identifies an offline guide; the preview does not ship Firefox. Other product names and marks belong to their respective owners. Screenshots in `docs/images/` show these assets as rendered by the prototype.

## Runtime, build and test dependencies

The source tree references [Qt](https://www.qt.io/licensing/), [Quickshell](https://quickshell.org/), and optionally [Qt for Python](https://doc.qt.io/qtforpython-6/). Development builds in `build/` and `target/` are excluded from the source distribution. Check each upstream license before distributing a binary bundle.

The Rust workspace pins crate versions in [Cargo.lock](Cargo.lock). The current Linux helper uses `serde_core`, `serde_json` and `itoa` (MIT or Apache-2.0), `memchr` (Unlicense or MIT) and `zmij` (MIT). To inspect the resolved dependencies, run `cargo tree --locked --format '{p} {l}'`.

Artwork regeneration uses NumPy, SciPy, Pillow, CairoSVG and fontTools. These tools, along with optional test dependencies such as Weston and Xvfb, are external to the source tree.
