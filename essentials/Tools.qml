import QtQuick
import "Apps.js" as Apps

// The Quick tests and the Quickshell host share the same action gates.
QtObject {
    id: root
    property string page: "setup"
    property bool firstRun: false
    property bool ready: false
    property bool backend: false
    property bool portal: false
    property var info: ({})
    property var prefs: ({language: "en", mirror: "auto", offline: false, finished: false})
    readonly property bool fa: prefs.language === "fa"
    readonly property bool limited: !!info.restricted
    readonly property bool fedora: !!info.fedora
    readonly property bool writable: ready && !info.safe
    readonly property string date: [Apps.dateLabel(info.jalali, fa), info.date ? "\u2066" + info.date + "\u2069" : ""].filter(Boolean).join("  ·  ")
    property string pending: ""
    readonly property bool canStop: ["connection", "test", "details", "updates", "local", "scan"].includes(pending)
    property bool stopping: false
    property var request: ({})
    property string error: ""
    property string notice: ""
    property var sources: []
    property var connection: null
    property var review: null
    property var updates: null
    property var storage: null
    property string filter: ""
    property string localPath: ""
    property bool localMode: false
    property int offset: 0
    readonly property var pages: [
        {id: "setup", title: tr("Welcome", "خوش آمدید"), symbol: "house"},
        {id: "network", title: tr("Connection", "اتصال"), symbol: "wifi"},
        {id: "mirrors", title: tr("Mirrors", "آینه‌ها"), symbol: "waves"},
        {id: "apps", title: tr("Apps", "برنامه‌ها"), symbol: "grid-2x2"},
        {id: "updates", title: tr("Updates", "به‌روزرسانی‌ها"), symbol: "rotate-ccw"},
        {id: "storage", title: tr("Storage", "فضای ذخیره‌سازی"), symbol: "layers"}
    ]
    readonly property string title: review ? tr("Review", "بازبینی") : (pages.find(p => p.id === page) || pages[0]).title
    readonly property bool locked: !!pending || !!review
    readonly property bool storageReview: !!review && !!review.batch
    readonly property bool canConfirm: !!review && !pending && ready && !limited
        && (storageReview ? backend : !!info.canApply && (review.kind === "local" || !prefs.offline)
            && (review.kind !== "upgrade" || !!(review.installed || []).length)
            && !(review.installed || []).includes(review.pkg.version))
    signal run(string action, var data)
    signal stopRead()
    signal dismissChooser()
    signal close()
    signal studio()

    function tr(en, persian) { return fa ? persian : en }
    function num(n) { return Apps.digits(n, fa) }
    function bytes(n) { return Apps.bytes(n, fa) }
    function host(id) {
        if (id === "auto") return tr("Fedora default", "پیش‌فرض فدورا")
        if (id === "cache") return tr("Local cache", "حافظهٔ محلی")
        const entry = sources.find(s => s.id === id)
        return entry ? entry.host : id
    }
    function routeText(routes) {
        return !routes ? "" : tr("Base: ", "پایه: ") + host(routes.fedora) + "   ·   " + tr("Updates: ", "به‌روزرسانی: ") + host(routes.updates)
    }
    function go(name) {
        if (locked || !pages.some(p => p.id === name)) return
        page = name
        notice = ""
        if (ready) error = ""
    }
    function start(action, data = {}) {
        if (pending || (action !== "state" && !ready)) return
        if (action === "test" && prefs.offline) return
        if (["details", "local", "updates", "apply"].includes(action) && !fedora) return
        if (["hold", "restore", "purge", "apply"].includes(action) && (!canConfirm || data.approved !== true)) return
        if (action === "scan" && !backend) return
        if (action === "save" && !writable) return
        if (action === "choose" && (!portal || info.safe)) return
        if (action === "updates") { updates = null; offset = 0 }
        if (action === "state") { ready = false; updates = null; review = null; storage = null }
        error = ""
        notice = ""
        pending = action
        request = action === "save" ? data : Object.assign({prefs: prefs}, data)
        run(action, request)
    }
    function save(key, value) {
        if (locked || prefs[key] === value) return
        const next = Object.assign({}, prefs)
        next[key] = value
        start("save", {expected: prefs, prefs: next})
    }
    function complete(result) {
        const action = pending
        if (!action) return
        pending = ""
        if (stopping) {
            // Ignore a reply that crossed the cancellation request. Wait for
            // the helper to exit before allowing another query to start.
            stopping = false
            notice = tr("Check cancelled.", "بررسی لغو شد.")
            return
        }
        if (!result || result.error) {
            error = result && result.error || "unavailable"
            if (["hold", "restore", "purge", "scan"].includes(action)) storage = null
            if (action === "apply") updates = null
            review = null
            if (error === "conflict" || error === "preferences") ready = false
            return
        }
        switch (action) {
        case "state":
            info = result
            sources = result.sources
            prefs = result.prefs
            if (firstRun && prefs.finished) page = "apps"
            firstRun = false
            ready = true
            break
        case "save":
            if (!prefs.finished && result.prefs.finished && page === "setup") page = "apps"
            if (prefs.offline !== result.prefs.offline || prefs.mirror !== result.prefs.mirror) {
                updates = null
                offset = 0
            }
            prefs = result.prefs
            notice = tr("Saved for Essentials.", "برای ابزارهای کرسی ذخیره شد.")
            break
        case "test": sources = result.sources; break
        case "connection": connection = result; break
        case "choose":
            if (result.path) localPath = result.path
            else if (!result.cancelled) error = "portal"
            break
        case "details": case "local":
            review = {kind: action === "local" ? "local" : "install", pkg: result.package,
                      installed: result.installed, routes: result.routes, path: request.path}
            break
        case "updates": updates = result; break
        case "apply":
            updates = null
            notice = result.present ? tr("The reviewed version is installed.", "نسخهٔ بررسی‌شده نصب است.")
                : tr("Installation unconfirmed. Check the DNF5 result.", "نصب تأیید نشد. نتیجهٔ DNF5 را بررسی کنید.")
            review = null
            break
        case "hold": case "restore": case "purge": case "scan":
            storage = result
            if (action !== "scan") notice = tr("Completed: ", "انجام‌شده: ") + num(result.completed)
                + tr("   ·   Skipped: ", "   ·   ردشده: ") + num(result.failed)
            review = null
            break
        }
    }
    function selectUpdate(index) {
        // Repeater can wrap modelData in a new JS object. Take the reviewed
        // record directly from the unchanged query, including its page offset.
        if (locked || !updates || !Number.isInteger(index) || !updates.updates[index]) return
        notice = ""
        const pkg = updates.updates[index]
        review = {kind: "upgrade", pkg, routes: updates.routes, installed: updates.installed[pkg.name + "." + pkg.arch]}
    }
    function selectBatch(kind) {
        if (locked || !storage || limited || !["hold", "restore", "purge"].includes(kind)) return
        if (kind === "hold" && storage.held.files.length) return
        const batch = kind === "hold" ? storage.ready : storage.held
        if (!batch.files.length) return
        notice = ""
        review = {kind, batch}
    }
    function confirm() {
        if (!canConfirm) return
        if (storageReview) start(review.kind, {approved: true, revision: review.batch.revision})
        else start("apply", {approved: true, kind: review.kind, package: review.pkg, routes: review.routes,
                             installed: review.installed, path: review.path})
    }
    function cancel() {
        if (pending === "choose") dismissChooser()
        else if (canStop && !stopping) { stopping = true; stopRead() }
        else if (pending) return
        else if (review) review = null
        else close()
    }
    readonly property string working: {
        if (stopping) return tr("Stopping…", "در حال توقف…")
        switch (pending) {
        case "": return ""
        case "test": return tr("Comparing Fedora metadata…", "در حال مقایسهٔ فراداده‌های فدورا…")
        case "apply": return tr("Review the prompt in Foot. Close the terminal when DNF5 finishes.", "پیام را در Foot بررسی کنید. پس از پایان DNF5 پایانه را ببندید.")
        case "updates": case "details": return tr("Reading Fedora metadata…", "در حال خواندن فراداده‌های فدورا…")
        case "local": return tr("Verifying the RPM signature…", "در حال بررسی امضای بسته…")
        case "choose": return tr("Choose a local RPM…", "یک بستهٔ محلی انتخاب کنید…")
        default: return tr("Working…", "در حال انجام…")
        }
    }
    readonly property string message: {
        if (pending) return working + (canStop && !stopping ? tr("  Esc to stop", "  برای توقف Esc را بزنید") : "")
        switch (error) {
        case "": return notice || (info.safe ? tr("Safe mode · Saved settings skipped. Changes and downloads are disabled.", "حالت امن · تنظیمات ذخیره‌شده خوانده نشد. تغییرات و بارگیری غیرفعال است.") : "")
        case "cache": return info.safe ? tr("No usable cache. Safe mode cannot refresh metadata.", "حافظهٔ محلی آماده نیست. در حالت امن نمی‌توان فراداده را تازه کرد.")
            : tr("No usable cache. Turn off low-data mode to fetch metadata.", "حافظهٔ محلی آماده نیست. برای دریافت فراداده حالت کم‌مصرف را خاموش کنید.")
        case "metadata": return tr("Cannot read the package details. Check the Fedora version and package architecture.", "خواندن مشخصات بسته ممکن نیست. نسخهٔ فدورا و معماری بسته را بررسی کنید.")
        case "signature": return tr("Signature rejected. Use a binary RPM signed by a trusted key.", "امضا پذیرفته نشد. یک بسته با امضای مورد اعتماد انتخاب کنید.")
        case "path": return tr("Choose a regular .rpm file up to 1 GiB, without symbolic links.", "یک فایل معمولی ‎.rpm تا ۱ گیبی‌بایت و بدون پیوند نمادین انتخاب کنید.")
        case "portal": return tr("File chooser unavailable. Enter the full path.", "انتخابگر در دسترس نیست. مسیر کامل را وارد کنید.")
        case "name": case "missing": return tr("No matching Fedora package. Check the exact name and case.", "بسته‌ای یافت نشد. نام دقیق و بزرگی حروف را بررسی کنید.")
        case "repository": return tr("Cannot load Fedora metadata. Check the connection or try Fedora defaults.", "دریافت فراداده ممکن نیست. اتصال یا آینهٔ پیش‌فرض را بررسی کنید.")
        case "timeout": return tr("Request timed out. Check your connection and retry.", "زمان درخواست به پایان رسید. اتصال را بررسی و دوباره تلاش کنید.")
        case "changed": return tr("The package or source changed. Review it again.", "بسته یا منبع تغییر کرده است. دوباره بررسی کنید.")
        case "conflict": return tr("Preferences changed elsewhere. Reload to continue.", "تنظیمات جای دیگری تغییر کرده است. دوباره بارگیری کنید.")
        case "preferences": return tr("Cannot read settings.json. The original file is untouched.", "خواندن settings.json ممکن نیست. فایل اصلی تغییر نکرده است.")
        case "cancelled": return tr("Review closed. Check DNF5 before retrying.", "بازبینی بسته شد. پیش از تلاش دوباره DNF5 را بررسی کنید.")
        case "storage": return tr("Cache changed or inaccessible. Scan again and check permissions.", "حافظهٔ نهان تغییر کرده یا در دسترس نیست. دوباره بررسی کنید.")
        case "busy": return tr("Another mirror operation is running.", "درخواست دیگری برای آینه‌ها در حال اجراست.")
        default: return tr("Action unavailable. Check the tools and try again.", "این کار ممکن نیست. ابزارها را بررسی و دوباره تلاش کنید.")
        }
    }
}
