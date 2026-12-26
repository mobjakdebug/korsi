import QtQuick
import QtTest
import "../forma" as F
import "../shell/models"

TestCase {
    name: "Assets"
    Image { id: sample; cache: false }

    function test_wallpapers() {
        for (const name of Profiles.wallpapers) {
            for (const light of [false, true]) {
                sample.source = F.Style.wallpaper(name, light)
                compare(sample.status, Image.Ready, sample.source.toString())
                compare(sample.sourceSize, Qt.size(2560, 1440))
                sample.source = F.Style.preview(name, light)
                compare(sample.status, Image.Ready, sample.source.toString())
                compare(sample.sourceSize, Qt.size(512, 288))
            }
        }
    }

    function test_identity() {
        for (const name of ["korsi", "korsi-dark", "korsi-light", "wordmark-dark", "wordmark-light",
                            "installer", "launcher", "boot-splash", "distributor-logo", "favicon"]) {
            sample.source = F.Style.asset("brand/" + name + ".svg")
            compare(sample.status, Image.Ready, name)
        }
        for (const app of Session.apps) {
            sample.source = Session.icon(app.id)
            compare(sample.status, Image.Ready, app.id)
        }
    }

    // Relative luminance of solid sRGB tokens, before any wallpaper compositing.
    function luminance(hex) {
        function channel(offset) {
            const c = parseInt(hex.slice(offset, offset + 2), 16) / 255
            return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)
        }
        return 0.2126 * channel(1) + 0.7152 * channel(3) + 0.0722 * channel(5)
    }

    function checkPair(palette, ink, surface) {
        const a = luminance(palette[ink])
        const b = luminance(palette[surface])
        const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05)
        verify(ratio >= 4.5, palette.name + " " + ink + " on " + surface + ": " + ratio)
    }

    function test_palette_contrast() {
        for (const palette of F.Style.palettes) {
            for (const ink of ["text", "muted", "accent", "danger"]) {
                for (const surface of ["background", "panel", "surface", "raised"])
                    checkPair(palette, ink, surface)
            }
            checkPair(palette, "onAccent", "accent")
            for (const id of Profiles.choices.accent) {
                const colors = Object.assign({}, palette, {accent: F.Style.accentFor(palette, id)})
                if (palette.id === "contrast" || id === "auto") compare(colors.accent, palette.accent)
                for (const surface of ["background", "panel", "surface", "raised"])
                    checkPair(colors, "accent", surface)
                checkPair(colors, "onAccent", "accent")
            }
        }
    }
}
