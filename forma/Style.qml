pragma Singleton
import QtQuick
import "../themes/Catalog.js" as Catalog

QtObject {
    id: root

    // Forma is independent of a host. A desktop can bind these inputs to a live draft.
    property string theme: "eclipse"
    property string accentName: "auto"
    property string typeface: "inter"
    property bool reduceMotion: false
    property int duration: 180
    property string easing: "cubic"

    readonly property var palettes: Catalog.data.themes
    readonly property var palette: palettes.find(p => p.id === theme) || palettes[0]
    readonly property bool light: theme === "porcelain"
    readonly property bool contrast: theme === "contrast"
    readonly property color bg: palette.background
    readonly property color text: palette.text
    readonly property color accent: accentFor(palette, accentName)
    readonly property color accentInk: palette.onAccent
    readonly property color muted: palette.muted
    readonly property color panel: palette.panel
    readonly property color surface: palette.surface
    readonly property color raised: palette.raised
    readonly property color border: palette.border
    readonly property color danger: palette.danger
    readonly property color hover: alpha(text, contrast ? 0.22 : 0.075)
    readonly property color divider: alpha(text, contrast ? 1 : 0.105)
    readonly property color selection: alpha(accent, contrast ? 0.24 : 0.14)
    readonly property int grid: 4
    readonly property int small: 6
    readonly property int fast: reduceMotion ? 0 : Math.round(duration / 2)
    readonly property int normal: reduceMotion ? 0 : duration
    readonly property int transition: reduceMotion ? 0 : Math.round(duration * 220 / 180)
    readonly property int curve: easing === "linear" ? Easing.Linear : easing === "quad" ? Easing.OutQuad : Easing.OutCubic

    readonly property FontLoader inter: FontLoader { source: "../assets/fonts/Inter.ttf" }
    readonly property FontLoader jetbrains: FontLoader { source: "../assets/fonts/JetBrainsMono.ttf" }
    readonly property FontLoader vazirmatn: FontLoader { source: "../assets/fonts/Vazirmatn.ttf" }
    readonly property string font: typeface === "vazirmatn" ? persian : inter.name || "sans-serif"
    readonly property string mono: jetbrains.name || "monospace"
    readonly property string persian: vazirmatn.name || inter.name || "sans-serif"

    function accentFor(colors, name) {
        const pair = Catalog.data.accents[name]
        return !pair || colors.id === "contrast" ? colors.accent : colors.id === "porcelain" ? pair.light : pair.dark
    }

    function alpha(color: color, opacity: real): color {
        return Qt.rgba(color.r, color.g, color.b, opacity)
    }

    function asset(path: string): url {
        return Qt.resolvedUrl("../assets/" + path)
    }

    function wallpaper(name: string, light: bool): url {
        return asset("wallpapers/" + name.toLowerCase() + (light ? "-light" : "-dark") + ".webp")
    }

    function preview(name: string, light: bool): url {
        return asset("wallpapers/previews/" + name.toLowerCase() + (light ? "-light" : "-dark") + ".webp")
    }
}
