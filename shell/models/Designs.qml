pragma Singleton
import QtQuick

// Named snapshots and explicit transfers never apply a draft on their own.
QtObject {
    id: root
    property bool connected: false
    // A form can stay open on a hidden workspace. Only a foreground form
    // handles keyboard shortcuts, but both can contain unsaved text.
    property bool formOpen: false
    property bool dialogOpen: false
    property bool damaged: false
    property bool canRestore: false
    property var copies: []
    property var previous: []
    property string revision: ""
    property string pending: ""
    property bool canBrowse: false
    property bool browsing: false
    signal browseRequested(bool saving)
    signal cancelBrowse()
    signal chosen(string path)
    property string error: ""
    signal requested(var args)
    signal completed(string action)
    signal refreshed()

    function load(library) {
        revision = library && library.revision || ""
        canRestore = !!library && library.canRestore === true
        damaged = !library || !Array.isArray(library.copies) || library.copies.length > 12
            || !library.copies.every(c => c && typeof c.name === "string" && Profiles.valid(c.data))
        copies = damaged ? [] : library.copies
    }

    function nextName() {
        let number = 1
        while (copies.some(c => c.name.toLowerCase() === "design " + number)) ++number
        return "Design " + number
    }

    function fail(message) {
        error = message
        return false
    }

    function request(action, args) {
        if (!connected || Profiles.busy) return false
        error = ""
        pending = action
        requested(args)
        return true
    }

    function edit(action, name = "", newName = "") {
        if (Profiles.busy || (damaged && action !== "restore")) return false
        const row = copies.findIndex(c => c.name === name)
        const next = copies.slice()
        const args = ["edit-library", revision, action]
        if (action === "copy" || action === "rename") {
            const label = action === "copy" ? name : newName
            if (!label || label.trim() !== label || label.length > 40 || /[\x00-\x1f\x7f-\x9f\/\\\u2028-\u202e\u2066-\u2069]/.test(label)
                    || !/[A-Za-z0-9\u00c0-\uffff]/.test(label)) return fail("Use 1–40 characters with letters or numbers and no slashes.")
            const key = label.toLowerCase()
            if (Profiles.layouts.some(l => l.id === key) || copies.some((c, i) => c.name.toLowerCase() === key && (action !== "rename" || i !== row)))
                return fail("That name is already in use.")
        }
        if (action === "copy") {
            if (next.length >= 12) return fail("The library holds 12 designs.")
            args.push(name, JSON.stringify(Profiles.draft))
            next.unshift({name, data: Profiles.draft})
        } else if (action === "restore") {
            if (!canRestore) return false
        } else {
            if (row < 0) return false
            args.push(name)
            if (action === "rename") {
                args.push(newName)
                next[row] = {name: newName, data: copies[row].data}
            } else if (action === "replace") {
                args.push(JSON.stringify(Profiles.draft))
                next[row] = {name, data: Profiles.draft}
            } else if (action === "remove") next.splice(row, 1)
            else return false
        }
        if (connected) return request(action, args)
        error = ""
        // Match the persistent store: an unchanged rename or replacement
        // must not rotate the last useful recovery point out of the library.
        if ((action !== "rename" || name !== newName)
                && (action !== "replace" || !Profiles.equal(copies[row].data, Profiles.draft))) {
            const old = copies
            copies = action === "restore" ? previous : next
            previous = old
            canRestore = true
        }
        completed(action)
        return true
    }

    function transfer(path, writing) {
        if (!path.endsWith(".json") || !(path.startsWith("/") || path.startsWith("~/")))
            return fail("Use an absolute .json path or start with ~/.")
        return writing ? request("export", ["write-file", path, JSON.stringify(Profiles.draft)])
                       : request("import", ["read-file", path])
    }

    function browse(saving) {
        if (!canBrowse || !connected || Profiles.busy || !dialogOpen) return
        error = ""
        browsing = true
        browseRequested(saving)
    }

    // The chooser supplies a suggestion. Import or export still requires
    // confirming the path in Studio, including after a portal cancellation.
    function picked(result) {
        if (!browsing) return
        browsing = false
        if (result && result.cancelled) { chosen(""); return }
        if (!result || typeof result.path !== "string" || !result.path.startsWith("/")
                || result.path.startsWith("//") || !result.path.endsWith(".json") || result.path.length > 4096) {
            fail("Couldn’t select a local .json file. Enter its path here instead.")
            chosen("")
            return
        }
        chosen(result.path)
    }

    function repair() {
        if (!Profiles.damaged || !Profiles.valid(Profiles.previous)) return false
        return request("repair", ["repair", JSON.stringify(Profiles.previous)])
    }

    function paste(text) {
        if (!Profiles.change(Profiles.parse(text))) return fail("Invalid design. Check the JSON and profile version.")
        error = ""
        completed("import")
        return true
    }

    function finish(ok, data) {
        if (!pending) return
        const action = pending
        pending = ""
        if (!ok) {
            const messages = {
                "import": "Couldn’t open this design. Check the file, format and permissions.",
                "export": "Couldn’t create the file. Choose a new name in a writable folder.",
                repair: "Recovery failed. Check the backup with ./korsi doctor and reopen Korsi before retrying.",
                restore: "Couldn’t restore the library. Check the backup and permissions."
            }
            fail(messages[action] || "Couldn’t update the library. Check the name and write permissions.")
            return
        }
        if (action === "import") {
            if (!Profiles.change(data)) { fail("Invalid profile data."); return }
        } else if (action === "repair") {
            const before = Profiles.draft
            if (!Profiles.load(data)) { fail("Couldn’t read the recovered design."); return }
            Profiles.damaged = false
            Profiles.persistent = true
            if (!Profiles.equal(before, data)) Profiles.future = [before]
        } else if (action !== "export") {
            if (data && data.conflict) {
                load(data.conflict)
                refreshed()
                return
            }
            load(data)
        }
        completed(action)
    }
}
