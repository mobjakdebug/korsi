.pragma library

// A small, bundled index. Versions and sizes always come from the user's DNF.
const apps = [
    {id: "Thunar", name: "Thunar", icon: "layers", en: "Browse, copy and organize files", fa: "مدیریت و کپی فایل‌ها و پوشه‌ها"},
    {id: "ristretto", name: "Ristretto", icon: "image", en: "View photos and browse image folders", fa: "نمایش عکس‌ها و مرور پوشه‌های تصویر"},
    {id: "mousepad", name: "Mousepad", icon: "file-text", en: "Edit plain text and source files", fa: "ویرایش متن ساده و کد"},
    {id: "firefox", name: "Firefox", icon: "app-window", en: "Browse the web", fa: "مرورگر وب فایرفاکس"},
    {id: "evince", name: "Evince", icon: "book-open", en: "Read PDF documents", fa: "خواندن سندهای پی‌دی‌اف"},
    {id: "mpv", name: "mpv", icon: "circle-play", en: "Play video and audio files", fa: "پخش ویدیو و صدا"},
    {id: "tumbler", name: "Tumbler", icon: "grid-2x2", en: "Generate thumbnails for Thunar", fa: "ساخت پیش‌نمایش تصاویر برای تونار"},
    {id: "foot", name: "Foot", icon: "square", en: "Open a Wayland terminal", fa: "پایانهٔ ویلند"},
    {id: "fuzzel", name: "Fuzzel", icon: "search", en: "Launch applications from the keyboard", fa: "اجرای برنامه‌ها با صفحه‌کلید"},
    {id: "gnome-disk-utility", name: "GNOME Disks", icon: "activity", en: "Inspect drives and partitions", fa: "بررسی دیسک‌ها و پارتیشن‌ها"},
    {id: "file-roller", name: "File Roller", icon: "copy", en: "Create and extract archives", fa: "ساخت و باز کردن بایگانی‌های فشرده"},
    {id: "git", name: "Git", icon: "history", en: "Track changes to source code", fa: "مدیریت نسخه‌های کد با گیت"}
]

function normalized(text) {
    return text.toLowerCase().replace(/ي/g, "ی").replace(/ك/g, "ک").replace(/[\u064b-\u065f\u200c]/g, "")
}

function matches(query) {
    const terms = normalized(query.trim()).split(/\s+/)
    return apps.filter(app => {
        const text = normalized([app.name, app.id, app.en, app.fa].join(" "))
        return terms.every(term => text.includes(term))
    })
}

function digits(value, persian) {
    return persian ? String(value).replace(/[0-9]/g, d => "۰۱۲۳۴۵۶۷۸۹"[Number(d)]) : String(value)
}

function dateLabel(date, persian) {
    if (!date) return ""
    const months = persian ? ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
                           : ["Farvardin", "Ordibehesht", "Khordad", "Tir", "Mordad", "Shahrivar", "Mehr", "Aban", "Azar", "Dey", "Bahman", "Esfand"]
    return digits(date[2] + " " + months[date[1] - 1] + " " + date[0], persian)
}

function bytes(n, persian) {
    const units = persian ? ["بایت", "کیبی‌بایت", "مبی‌بایت", "گیبی‌بایت", "تبی‌بایت"] : ["B", "KiB", "MiB", "GiB", "TiB"]
    let i = 0
    while (n >= 1024 && i < units.length - 1) { n /= 1024; i++ }
    return digits(Number(n.toFixed(i ? 1 : 0)), persian) + " " + units[i]
}
