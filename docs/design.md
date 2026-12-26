# Forma and the Aurora identity

## The folded K

![Korsi folded K](../assets/brand/korsi.svg) ![Lahaf Studio](../assets/icons/apps/lahaf.svg) ![Korsi Settings](../assets/icons/apps/settings.svg) ![Korsi Welcome](../assets/icons/apps/welcome.svg) ![Korsi Apps](../assets/icons/apps/apps.svg) ![Korsi Storage](../assets/icons/apps/storage.svg)

The [master SVG](../assets/brand/korsi.svg) uses three filled paths on a 64 × 64 canvas. The diagonal crosses the darker stem and lower arm. The three faces use `#7863E4`, `#9683FF` and `#CBC3FF`. Keep the native aspect ratio, with clear space around the silhouette. Use the [dark mark](../assets/brand/korsi-dark.svg) against a light background and the [light mark](../assets/brand/korsi-light.svg) when the palette requires maximum separation.

The [brand directory](../assets/brand/) includes both outlined wordmarks, launcher and distributor marks, installer and boot splash artwork, a terminal mark, and SVG and multi-size ICO favicons. The five original application icons shown above are vector assets. Apps and Storage are identity studies for later work. **Make it yours.** is the project tagline.

## Color

[`Style.qml`](../forma/Style.qml) binds a named palette from the [Aurora catalog](../themes/aurora.json). Use its semantic properties in controls so a palette change reaches all surfaces in the active shell or preview.

| Palette | Background | Panel | Text | Accent | Text on accent |
| --- | --- | --- | --- | --- | --- |
| Eclipse | `#14161B` | `#1C1E25` | `#F3F5FA` | `#B4ACFF` | `#211955` |
| Porcelain | `#F7F8FB` | `#FFFFFF` | `#1B2030` | `#5540BB` | `#FFFFFF` |
| Tide | `#111F23` | `#192B30` | `#EAF8FA` | `#71DFCE` | `#10322F` |
| Contrast | `#000000` | `#000000` | `#FFFFFF` | `#FFE453` | `#000000` |

`surface` and `raised` distinguish controls from panels. `muted` is for supporting text. Use `accentInk` for a label on a filled primary action. Contrast forces opaque shell surfaces, visible window borders and no shadows. A checkmark and outline identify a selected wallpaper; a checkmark also identifies a selected palette.

The tests check a 4.5:1 minimum for text, muted, accent and danger against four **solid** surfaces in each palette, and for the label on an accent fill. Transparency, wallpaper text, focus rings and real assistive technology need separate visual and interaction testing. These checks alone do not establish accessibility conformance.

## Controls and typography

- Use **Inter** for interface text, **JetBrains Mono** for Terminal and shortcuts, and **Vazirmatn** for Persian text, including کرسی. The bundled fonts load through `FontLoader`. The prototype’s interface language is English.
- Work on a 4 px grid. Typical sizes are 12–13 px for supporting text, 14 px for body text, 15–16 px for group titles and 20–27 px for headings. Base control corners are 6 px. Default panel and window radii are 16 and 12 px respectively.
- `Action` is a button, `Tile` a keyboard-operable target, and `MenuRow` a labeled row with an optional leading image or symbol. Supply meaningful text or a hint for icon-only buttons. `Toggle`, `Choice` and `Slider` report user intent to the model. They should never write profiles directly.
- `ScrollPane` reveals focused descendants when a narrow window clips content. `Thumbnail` uses the small previews. `NotePad` accepts plain text. `Icon` tints local Lucide SVGs. The Wayland launcher and dock use installed app icons with local Papirus and Lucide fallbacks. The preview uses Korsi and Papirus artwork.
- Standard transitions use 180 ms and cubic easing. Short feedback uses half the configured duration. Panel and dock transitions default to 220 ms. Reduce motion or an active power saver sets shell transition durations to zero. Shadows use a shared nine-slice texture.

Example from a component one directory below the repository root:

```qml
import QtQuick
import "../forma" as F
import "../shell/models"

F.Toggle {
    width: 320
    text: "Show date"
    value: Profiles.draft.showDate
    onEdited: value => Profiles.edit("showDate", value)
}
```

## Layouts

| Preset | Bar | Dock | Desktop widgets |
| --- | --- | --- | --- |
| [Flow](images/flow.webp) | Floating, top | Bottom, smart hiding by default | Off |
| [Edge](images/edge.webp) | Full-width bottom taskbar with pinned apps | Off | Off |
| [Focus](images/focus.webp) | Compact, centered at the top | Off | Off |
| [Canvas](images/canvas.webp) | Separate top-left and top-right controls | Off | Clock and Notes |

Layouts provide starting positions. The bar can move between top and bottom, and the dock between left, right, bottom and off. Edge retains its pinned taskbar if you add a dock. In Canvas, the date appears on the clock widget. The active palette and wallpaper stay independent of the layout.

In the Wayland shell, narrower bars drop the date before the time and keep device details available in Quick settings. The visible workspace indicators follow the active workspace. When the bar and dock share the bottom edge, a hover at the edge reveals the dock above the bar. In the launcher, moving the pointer selects a result. Typing or using the arrow keys keeps the keyboard selection even if the list moves under the pointer.

## Wallpapers

Click a preview to open the 2560 × 1440 WebP. **Auto** picks the light version with Porcelain and the dark version with the other palettes. Light and Dark override that choice independently of the theme.

| Design | Dark | Light |
| --- | --- | --- |
| **Fold** · violet pleats | [![Dark Fold](../assets/wallpapers/previews/fold-dark.webp)](../assets/wallpapers/fold-dark.webp) | [![Light Fold](../assets/wallpapers/previews/fold-light.webp)](../assets/wallpapers/fold-light.webp) |
| **Orbit** · ringed planet | [![Dark Orbit](../assets/wallpapers/previews/orbit-dark.webp)](../assets/wallpapers/orbit-dark.webp) | [![Light Orbit](../assets/wallpapers/previews/orbit-light.webp)](../assets/wallpapers/orbit-light.webp) |
| **Mist** · mountain ridges | [![Dark Mist](../assets/wallpapers/previews/mist-dark.webp)](../assets/wallpapers/mist-dark.webp) | [![Light Mist](../assets/wallpapers/previews/mist-light.webp)](../assets/wallpapers/mist-light.webp) |
| **Dune** · sunlit sand | [![Dark Dune](../assets/wallpapers/previews/dune-dark.webp)](../assets/wallpapers/dune-dark.webp) | [![Light Dune](../assets/wallpapers/previews/dune-light.webp)](../assets/wallpapers/dune-light.webp) |
| **Depth** · underwater light | [![Dark Depth](../assets/wallpapers/previews/depth-dark.webp)](../assets/wallpapers/depth-dark.webp) | [![Light Depth](../assets/wallpapers/previews/depth-light.webp)](../assets/wallpapers/depth-light.webp) |
| **Prism** · refracted glass | [![Dark Prism](../assets/wallpapers/previews/prism-dark.webp)](../assets/wallpapers/prism-dark.webp) | [![Light Prism](../assets/wallpapers/previews/prism-light.webp)](../assets/wallpapers/prism-light.webp) |

The procedural artwork uses curves, sampled noise, color ramps and a fixed random seed. The shell only loads the finished images. See [rebuilding the artwork](testing.md#rebuilding-the-artwork) for generation instructions.
