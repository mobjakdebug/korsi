pragma ComponentBehavior: Bound
import QtQuick
import "../forma" as F
import "../shell/models"

Column {
    id: root
    spacing: 10
    readonly property var timeline: Profiles.past.concat([Profiles.draft], Profiles.future)
    readonly property var steps: timeline.map((p, i) => ({index: i, data: p, before: i ? timeline[i - 1] : null})).reverse()

    function label(k) {
        const title = {barOrder: "Module order", barPadding: "Bar side padding", clock24: "24-hour clock",
            uiScale: "Interface scale", clockX: "Clock · horizontal", clockY: "Clock · vertical",
            notesX: "Notes · horizontal", notesY: "Notes · vertical", studioKey: "Studio shortcut",
            launcherKey: "Launcher shortcut", barSwipe: "Swipe along the bar", variant: "Wallpaper variant"}
        if (title[k]) return title[k]
        const name = k.replace(/([A-Z])/g, " $1")
        return name[0].toUpperCase() + name.slice(1).toLowerCase()
    }
    function value(v) {
        return v === true ? "On" : v === false ? "Off" : typeof v === "string" ? v[0].toUpperCase() + v.slice(1) : String(v)
    }
    function formatted(key, v) {
        if (key === "duration") return v + " ms"
        if (key === "uiScale" || key === "opacity" || /^(clock|notes)(Size|X|Y)$/.test(key)) return v + "%"
        if (key in Profiles.ranges) return v + " px"
        if (key === "barOrder") return v.split(",").map(k => value(k)).join(", ")
        if (key === "studioKey" && v === "comma") return "Comma"
        return value(v)
    }
    function describe(step) {
        if (!step.before) return Profiles.equal(step.data, Profiles.saved) ? "Applied design" : "Oldest edit"
        const keys = Object.keys(Profiles.defaults).filter(k => step.data[k] !== step.before[k])
        if (keys.includes("layout")) return value(step.data.layout) + " layout"
        for (const name of ["clock", "notes"]) {
            if (keys.length === 2 && keys.includes(name + "X") && keys.includes(name + "Y"))
                return value(name) + " position · " + step.data[name + "X"] + "%, " + step.data[name + "Y"] + "%"
        }
        if (keys.length > 1) return keys.length + " settings changed"
        if (!keys.length) return "Applied design"
        const key = keys[0]
        return label(key) + (key === "barOrder" ? "" : " · " + formatted(key, step.data[key]))
    }
    F.Label {
        width: parent.width; color: F.Style.muted; wrapMode: Text.WordWrap; size: 13
        text: "Up to 64 edits. New edits replace the redo steps. Apply starts a new history."
    }
    F.Action {
        objectName: "history-revert"; width: parent.width; symbol: "undo-2"; text: "Revert all edits"
        enabled: Profiles.dirty; onClicked: Profiles.change(Profiles.saved)
    }
    F.Label { topPadding: 6; text: "Edit history"; weight: Font.DemiBold; size: 15 }
    Repeater {
        model: root.steps
        F.Tile {
            id: entry
            required property var modelData
            readonly property int position: modelData.index
            objectName: "history-step-" + position
            width: root.width; height: 46; active: position === Profiles.past.length
            text: root.describe(modelData)
            Accessible.checked: active
            onClicked: Profiles.jump(position)
            F.Icon { x: 12; anchors.verticalCenter: parent.verticalCenter; symbol: entry.active ? "check" : entry.position > Profiles.past.length ? "redo-2" : "undo-2"; color: entry.active ? F.Style.accent : F.Style.muted; size: 16 }
            F.Label {
                x: 40; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 118
                text: entry.text; color: entry.active ? F.Style.accent : F.Style.text; weight: Font.Medium
            }
            F.Label {
                anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                text: entry.active ? "Current" : entry.position > Profiles.past.length ? "Redo" : "Undo"
                size: 12; color: entry.active ? F.Style.accent : F.Style.muted
            }
        }
    }
    F.Label { visible: Profiles.dirty; topPadding: 8; text: "Changes since Apply"; weight: Font.DemiBold; size: 15 }
    Repeater {
        model: Profiles.changes
        Column {
            id: change
            required property string modelData
            width: root.width; spacing: 5
            F.Label { text: root.label(change.modelData); size: 13; weight: Font.Medium }
            F.Label {
                width: parent.width; color: F.Style.muted; size: 12; wrapMode: Text.Wrap
                text: root.formatted(change.modelData, Profiles.saved[change.modelData]) + "  →  " + root.formatted(change.modelData, Profiles.draft[change.modelData])
            }
        }
    }
}
