import QtQuick
import "Apps.js" as Apps

// The Quick tests and the Quickshell host share the same action gates.
QtObject {
    id: root
    property string page: "setup"
    property bool firstRun: false
    property bool software: false
    property string installer: ""
    property var library: null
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
    readonly property bool canStop: ["connection", "test", "refresh", "details", "updates", "estimate", "local", "scan", "inspect", "library"].includes(pending)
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
    property string collection: "picks"
    property int packageOffset: 0
    property int revision: 0
    property var catalog: ({})
    property string resultKey: ""
    property var result: null
    readonly property bool searching: !!filter.trim()
    readonly property var picks: page === "apps" && !localMode ? Apps.matches(filter, collection) : []
    readonly property string searchKey: ready && page === "apps" && !localMode && (searching || collection === "all")
        ? JSON.stringify({query: filter.trim(), offset: packageOffset, omit: picks.map(app => app.id), revision}) : ""
    readonly property var hits: searchKey && searchKey === resultKey ? result : null
    onFilterChanged: packageOffset = 0
    function receivePage(key, data) {
        if (!key || key !== searchKey) return
        if (data && data.index && Array.isArray(data.rows) && data.rows.length <= 24) {
            catalog = data.index
            if (!data.rows.length && packageOffset) { packageOffset = 0; return }
            result = data
        } else result = {error: true, count: 0, rows: []}
        resultKey = key
    }
    function browse(id) {
        if (locked) return
        collection = id
        packageOffset = 0
        filter = ""
        error = ""; notice = ""
    }
    function reviewPackage(name) {
        if (locked) return
        if (fedora) start("details", {name})
        else notice = tr("Fedora package: ", "بستهٔ فدورا: ") + name
    }
    function toolFor(format) {
        if (available(format)) return ""
        if (["wine", "exe", "msi"].includes(format)) return "wine"
        if (format === "flatpakref") return "flatpak"
        if (format !== "deb") return ""
        const runtime = info.runtimes || {}
        return !runtime.distrobox ? "distrobox" : !runtime.podman ? "podman" : ""
    }
    function setupTool(format) {
        const name = toolFor(format)
        if (!name || !fedora || limited || pending || (review && (!fileReview || review.file.kind !== format))) return
        const ubuntu = name === "distrobox" && !(info.runtimes || {}).podman
        // Keep the path but discard the file approval. Never execute a local
        // installer as a consequence of setting up the compatibility tool.
        review = null
        start("details", {name, ubuntu})
    }
    property string localPath: ""
    property bool localMode: false
    property int offset: 0
    readonly property var pages: software ? [
        {id: "apps", title: tr("Catalog", "فهرست"), symbol: "grid-2x2"},
        {id: "install", title: tr("Install", "نصب"), symbol: "plus"},
        {id: "library", title: tr("My apps", "برنامه‌های من"), symbol: "app-window"},
        {id: "updates", title: tr("Updates", "به‌روزرسانی‌ها"), symbol: "rotate-ccw"},
        {id: "mirrors", title: tr("Mirrors", "آینه‌ها"), symbol: "waves"},
        {id: "network", title: tr("Connection", "اتصال"), symbol: "wifi"}
    ] : [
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
    readonly property bool fileReview: !!review && !!review.file
    readonly property bool needsData: fileReview && review.file.kind !== "appimage"
    function available(kind) {
        if (kind === "rpm") return fedora && !!info.canApply
        const runtime = ["exe", "msi"].includes(kind) ? "wine" : kind
        return !!info.runtimes && !!info.runtimes[runtime]
    }
    readonly property bool packageChange: !!review && !!review.pkg
        && (review.change === "upgrade" ? !!(review.installed || []).length
            : review.kind !== "upgrade" && review.change === "install" && !(review.installed || []).length)
        && !(review.installed || []).includes(review.pkg.version)
    readonly property bool estimable: fedora && packageChange && ["install", "upgrade"].includes(review.kind)
    readonly property bool canConfirm: !!review && !pending && ready && !limited
        && (fileReview ? (review.kind === "remove" || available(review.file.kind)) && (!needsData || !prefs.offline)
            : storageReview ? backend : !!info.canApply && (review.kind === "local" || !prefs.offline)
            && packageChange)
    signal run(string action, var data)
    signal stopRead()
    signal dismissChooser()
    signal close()
    signal studio()
    signal openSoftware()

    function inspectFile() {
        if (locked || !ready || !installer) return
        if (installer.toLowerCase().endsWith(".rpm")) {
            if (!fedora) { error = "fedora"; return }
            start("local", {path: installer})
        } else start("inspect", {path: installer})
    }
    function acceptDrop(urls) {
        if (locked || !software || !ready) return false
        const uri = urls.length === 1 ? String(urls[0]) : ""
        let value = ""
        if (/^file:\/\/\/[^/?#][^?#]*$/.test(uri)) {
            try { value = decodeURIComponent(uri.slice(7)) } catch (e) { value = "" }
        }
        if (!value || value.length > 4096 || /^\/\//.test(value) || /[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/.test(value)) {
            error = "fileDrop"; return false
        }
        go("install"); installer = value
        return true
    }
    function selectFile(item, operation) {
        if (locked || limited || !ready || !library || !["open", "remove", "uninstaller"].includes(operation)) return
        review = {kind: operation, file: item}
        error = ""; notice = ""
    }

    function tr(en, persian) { return fa ? persian : en }
    function num(n) { return Apps.digits(n, fa) }
    function bytes(n) { return Apps.bytes(n, fa) }
    function versionLabel(value: string): string { return fa ? "\u2066" + value + "\u2069" : value }
    // Keep suffixes and path separators in file order around Persian text.
    // Direction marks are for static labels only. Keep the original path for I/O.
    function fileLabel(value: string): string {
        return /[\u0590-\u08ff]/.test(value) ? "\u200e" + value.replace(/\//g, "\u200e/\u200e") : value
    }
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
        if (name === "library" && ready && !library) start("library")
    }
    function start(action, data = {}) {
        if (pending || (action !== "state" && !ready)) return
        if (action === "test" && prefs.offline) return
        if (["details", "local", "updates", "apply", "refresh"].includes(action) && !fedora) return
        if (action === "refresh" && (locked || info.safe)) return
        if (action === "estimate") {
            if (!estimable) return
            data = {kind: review.kind, package: review.pkg, routes: review.routes, installed: review.installed}
            if (review.companion) data.companion = review.companion
            review = Object.assign({}, review, {estimate: null})
        }
        if (["hold", "restore", "purge", "apply", "install", "manage"].includes(action) && (!canConfirm || data.approved !== true)) return
        if (action === "scan" && !backend) return
        if (action === "save" && !writable) return
        if (action === "choose" && (!portal || info.safe)) return
        if (action === "updates") { updates = null; offset = 0 }
        if (action === "state") { ready = false; updates = null; review = null; storage = null; library = null }
        error = ""
        notice = ""
        pending = action
        request = action === "save" ? data : Object.assign({prefs: prefs}, data)
        if (action === "state" && software) request.software = true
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
            if (action === "estimate" && ["cache", "timeout", "estimate", "unavailable"].includes(error)) {
                error = "estimate"
                return
            }
            if (["hold", "restore", "purge", "scan"].includes(action)) storage = null
            if (action === "apply" || action === "estimate") updates = null
            if (["install", "manage", "library"].includes(action)) library = null
            review = null
            if (error === "conflict" || error === "preferences") ready = false
            return
        }
        switch (action) {
        case "state":
            info = result
            catalog = result.index || {}
            revision++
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
            notice = tr("Saved for Software and Essentials.", "برای نرم‌افزارها و ابزارهای کرسی ذخیره شد.")
            break
        case "refresh":
            catalog = result.index
            packageOffset = 0
            revision++
            notice = routeText(catalog.routes)
            break
        case "test": sources = result.sources; break
        case "connection": connection = result; break
        case "choose":
            if (result.path && request.installer) installer = result.path
            else if (result.path) localPath = result.path
            else if (!result.cancelled) error = "portal"
            break
        case "inspect": review = {kind: "install", file: result.file, path: request.path}; break
        case "library": library = result; break
        case "install": case "manage":
            if (result.items) {
                library = result
                page = "library"
                notice = action === "install" ? tr("AppImage added to your menu.", "برنامه به فهرست شما افزوده شد.")
                    : tr("Managed copy and shortcut removed.", "رونوشت و میان‌بر حذف شدند.")
            } else if (result.started) notice = tr("Launch requested.", "درخواست اجرا فرستاده شد.")
            else {
                library = null
                notice = tr("Installer closed. Check its result before retrying.", "نصب‌کننده بسته شد. پیش از تلاش دوباره نتیجه را بررسی کنید.")
            }
            review = null
            break
        case "details": case "local":
            review = {kind: action === "local" ? "local" : "install", pkg: result.package, companion: result.companion,
                      installed: result.installed, change: result.change, routes: result.routes, path: request.path}
            break
        case "updates": updates = result; break
        case "estimate":
            if (!Number.isSafeInteger(result.count) || result.count <= 0 || !Number.isSafeInteger(result.bytes)
                || result.bytes <= 0 || !Number.isSafeInteger(result.disk)) error = "estimate"
            else review = Object.assign({}, review, {estimate: result})
            break
        case "apply":
            updates = null
            if (result.runtimes) info = Object.assign({}, info, {runtimes: result.runtimes})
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
        review = {kind: "upgrade", pkg, routes: updates.routes, change: (updates.changes || [])[index],
                  installed: updates.installed[pkg.name + "." + pkg.arch]}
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
        if (fileReview) start(review.kind === "install" ? "install" : "manage",
            {approved: true, file: review.file, path: review.path, operation: review.kind})
        else if (storageReview) start(review.kind, {approved: true, revision: review.batch.revision})
        else start("apply", {approved: true, software, kind: review.kind, package: review.pkg, companion: review.companion, routes: review.routes,
                             installed: review.installed, path: review.path})
    }
    function cancel() {
        if (pending === "choose") dismissChooser()
        else if (canStop && !stopping) { stopping = true; stopRead() }
        else if (pending) return
        else if (review) { review = null; error = ""; notice = "" }
        else close()
    }
    readonly property string working: {
        if (stopping) return tr("Stopping…", "در حال توقف…")
        switch (pending) {
        case "": return ""
        case "test": return tr("Comparing Fedora metadata…", "در حال مقایسهٔ فراداده‌های فدورا…")
        case "apply": return tr("Review the prompt in Foot. Close the terminal when DNF5 finishes.", "پیام را در Foot بررسی کنید. پس از پایان DNF5 پایانه را ببندید.")
        case "updates": case "details": return tr("Reading Fedora metadata…", "در حال خواندن فراداده‌های فدورا…")
        case "refresh": return tr("Indexing Fedora packages…", "در حال فهرست کردن بسته‌های فدورا…")
        case "estimate": return tr("Checking dependencies from the cache…", "در حال بررسی پیش‌نیازها از حافظهٔ محلی…")
        case "local": return tr("Verifying the RPM signature…", "در حال بررسی امضای بسته…")
        case "inspect": return tr("Checking file and calculating SHA-256…", "در حال بررسی فایل و محاسبهٔ SHA-256…")
        case "install": return tr("Preparing your copy. Follow any installer prompts and close Foot when finished.", "در حال آماده‌سازی رونوشت. مراحل نصب را دنبال کنید و در پایان Foot را ببندید.")
        case "choose": return request.installer ? tr("Choose a local installer…", "فایل نصب را انتخاب کنید…") : tr("Choose a local RPM…", "یک بستهٔ محلی انتخاب کنید…")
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
        case "indexWrite": return tr("Cannot save the catalog. Check free space and cache permissions.", "ذخیرهٔ فهرست ممکن نیست. فضا و مجوزهای حافظهٔ نهان را بررسی کنید.")
        case "estimate": return tr("No estimate available from the cache. Check DNF5’s final totals before installing.", "برآورد از حافظهٔ محلی ممکن نیست. پیش از نصب، حجم کل را در DNF5 بررسی کنید.")
        case "signature": return tr("Signature rejected. Use a binary RPM signed by a trusted key.", "امضا پذیرفته نشد. یک بسته با امضای مورد اعتماد انتخاب کنید.")
        case "path": return software ? tr("Use a local file, without symbolic links. Limit: 1 GiB for RPMs, 4 GiB otherwise.", "فایل محلی بدون پیوند نمادین انتخاب کنید. سقف RPM یک و سایر فایل‌ها چهار گیبی‌بایت است.")
            : tr("Choose a regular .rpm file up to 1 GiB, without symbolic links.", "یک فایل معمولی ‎.rpm تا ۱ گیبی‌بایت و بدون پیوند نمادین انتخاب کنید.")
        case "fedora": return tr("RPM review requires Fedora 45 x86-64 and DNF5.", "برای بررسی RPM به فدورا ۴۵ و DNF5 نیاز است.")
        case "fileDrop": return tr("Drop one local file without holding any keys, or enter its full path.", "یک فایل محلی را بدون نگه داشتن کلیدهای صفحه‌کلید رها کنید یا مسیر کامل آن را بنویسید.")
        case "format": return tr("Unknown or damaged installer. Check the format and the download.", "قالب نصب ناشناخته یا خراب است. فایل دریافت‌شده را بررسی کنید.")
        case "architecture": return tr("This processor or package architecture is unsupported.", "معماری این بسته پشتیبانی نمی‌شود.")
        case "duplicate": return tr("This copy already exists. Look in My apps.", "این رونوشت در برنامه‌های من وجود دارد.")
        case "library": return tr("Check the managed files and menu entry. Korsi leaves edited entries alone.", "فایل‌ها و میان‌بر برنامه را بررسی کنید. ورودی ویرایش‌شده تغییر نمی‌کند.")
        case "softwareBusy": return tr("Another library operation is running.", "درخواست دیگری در حال انجام است.")
        case "runtimeMissing": return tr("A required tool is missing. Check the Install page.", "ابزار مورد نیاز را در صفحهٔ نصب بررسی کنید.")
        case "ubuntu": return tr("Cannot verify korsi-ubuntu. Use local, rootless Podman and an Ubuntu 24.04 Distrobox with your usual home folder.", "محیط korsi-ubuntu تأیید نشد. از پادمن محلی بدون دسترسی ریشه و دیستروباکس اوبونتو ۲۴٫۰۴ با پوشهٔ خانگی معمول خود استفاده کنید.")
        case "debReader": return tr("This DEB needs Python with Zstandard or dpkg-deb to read its metadata.", "برای خواندن این بسته به پایتون با پشتیبانی Zstandard یا dpkg-deb نیاز است.")
        case "wine": return tr("Wine returned an error. Check compatibility and the Wine environment in My apps.", "واین با خطا بسته شد. سازگاری برنامه و محیط واین را بررسی کنید.")
        case "portal": return tr("File chooser unavailable. Enter the full path.", "انتخابگر در دسترس نیست. مسیر کامل را وارد کنید.")
        case "name": case "missing": return tr("No matching Fedora package. Check the exact name and case.", "بسته‌ای یافت نشد. نام دقیق و بزرگی حروف را بررسی کنید.")
        case "repository": return tr("Cannot load Fedora metadata. Check the connection or try Fedora defaults.", "دریافت فراداده ممکن نیست. اتصال یا آینهٔ پیش‌فرض را بررسی کنید.")
        case "timeout": return tr("Request timed out. Check your connection and retry.", "زمان درخواست به پایان رسید. اتصال را بررسی و دوباره تلاش کنید.")
        case "changed": return tr("The package or source changed. Review it again.", "بسته یا منبع تغییر کرده است. دوباره بررسی کنید.")
        case "downgrade": return tr("A newer version is installed. Korsi blocked the downgrade.", "نسخهٔ جدیدتری نصب است. کرسی از نصب نسخهٔ قدیمی‌تر جلوگیری کرد.")
        case "conflict": return tr("Preferences changed elsewhere. Reload to continue.", "تنظیمات جای دیگری تغییر کرده است. دوباره بارگیری کنید.")
        case "preferences": return tr("Cannot read settings.json. The original file is untouched.", "خواندن settings.json ممکن نیست. فایل اصلی تغییر نکرده است.")
        case "cancelled": return tr("Installer closed. Check the result before retrying.", "نصب‌کننده بسته شد. پیش از تلاش دوباره نتیجه را بررسی کنید.")
        case "storage": return tr("Cache changed or inaccessible. Scan again and check permissions.", "حافظهٔ نهان تغییر کرده یا در دسترس نیست. دوباره بررسی کنید.")
        case "busy": return tr("Another mirror operation is running.", "درخواست دیگری برای آینه‌ها در حال اجراست.")
        default: return tr("Action unavailable. Check the tools and try again.", "این کار ممکن نیست. ابزارها را بررسی و دوباره تلاش کنید.")
        }
    }
}
