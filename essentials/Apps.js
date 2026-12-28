.pragma library

// Curated starting points. catalog.py searches the complete Fedora index.
const categories = [
    ["picks", "Discover", "پیشنهادها"], ["all", "All packages", "همهٔ بسته‌ها"],
    ["code", "Development", "برنامه‌نویسی"], ["create", "Creative", "هنر"],
    ["play", "Games", "بازی"], ["web", "Internet", "اینترنت"],
    ["work", "Office", "اداری"], ["media", "Media", "رسانه"], ["tools", "Tools", "ابزارها"]
]
const apps = [
    ["web", "firefox", "Firefox", "Web browser", "مرورگر وب فایرفاکس"],
    ["create", "krita", "Krita", "Digital painting", "نقاشی دیجیتال"],
    ["media", "vlc", "VLC", "Music & video", "موسیقی و ویدیو"],
    ["code", "python3", "Python", "Scripts & data science", "پایتون و علم داده", "python"],
    ["code", "rust", "Rust", "Systems programming", "زبان برنامه‌نویسی راست"],
    ["code", "git", "Git", "Version control", "مدیریت نسخه‌های کد با گیت"],
    ["tools", "Thunar", "Thunar", "File manager", "مدیریت فایل‌ها و پوشه‌ها", "thunar"],
    ["work", "libreoffice-writer", "LibreOffice Writer", "Word processor", "واژه‌پرداز"],
    ["create", "blender", "Blender", "3D & animation", "مدل‌سازی سه‌بعدی"],
    ["play", "supertuxkart", "SuperTuxKart", "Kart racing", "مسابقهٔ ماشین‌سواری"],
    ["create", "gimp", "GIMP", "Photo editor", "ویرایش عکس"],
    ["create", "inkscape", "Inkscape", "Vector drawing", "طراحی برداری"],
    ["create", "kdenlive", "Kdenlive", "Video editor", "تدوین ویدیو"],
    ["create", "godot", "Godot", "Game engine", "موتور بازی‌سازی"],
    ["media", "obs-studio", "OBS Studio", "Record & stream", "ضبط و پخش زنده", "obs"],
    ["media", "audacity", "Audacity", "Audio editor", "ویرایش صدا"],
    ["media", "mpv", "mpv", "Video player", "پخش ویدیو و صدا"],
    ["media", "rhythmbox", "Rhythmbox", "Music library", "کتابخانهٔ موسیقی"],
    ["media", "ristretto", "Ristretto", "Photo viewer", "نمایش عکس‌ها"],
    ["web", "chromium", "Chromium", "Web browser", "مرورگر کرومیوم", "chromium-browser"],
    ["web", "thunderbird", "Thunderbird", "Email & calendar", "رایانامه و تقویم"],
    ["web", "fractal", "Fractal", "Matrix chat", "گفت‌وگو در ماتریکس", "org.gnome.Fractal"],
    ["web", "transmission-gtk", "Transmission", "BitTorrent client", "بارگیری تورنت", "transmission"],
    ["web", "nextcloud-client", "Nextcloud", "File sync", "همگام‌سازی فایل‌ها", "nextcloud"],
    ["web", "remmina", "Remmina", "Remote desktop", "میزکار راه دور"],
    ["work", "libreoffice-calc", "LibreOffice Calc", "Spreadsheets", "صفحه‌گسترده"],
    ["work", "libreoffice-impress", "LibreOffice Impress", "Presentations", "ساخت اسلاید"],
    ["work", "evince", "Evince", "Read PDF documents", "خواندن سندهای پی‌دی‌اف"],
    ["work", "gnome-calculator", "Calculator", "Scientific calculator", "ماشین‌حساب علمی"],
    ["work", "mousepad", "Mousepad", "Text editor", "ویرایش متن و کد"],
    ["play", "0ad", "0 A.D.", "Strategy game", "بازی راهبردی"],
    ["play", "gnome-chess", "Chess", "Play against the computer", "شطرنج"],
    ["play", "minetest", "Luanti", "Voxel sandbox", "ساخت دنیای مکعبی"],
    ["play", "lutris", "Lutris", "Game library", "کتابخانهٔ بازی‌ها"],
    ["play", "bottles", "Bottles", "Wine environments", "مدیریت محیط‌های واین", "com.usebottles.bottles"],
    ["code", "golang", "Go", "Go compiler & tools", "کامپایلر زبان گو", "@Go"],
    ["code", "nodejs", "Node.js", "JavaScript runtime", "اجرای جاوااسکریپت", "@JS"],
    ["code", "java-25-openjdk-devel", "OpenJDK 25", "Java development kit", "ابزار توسعهٔ جاوا", "java"],
    ["code", "gcc", "GCC", "C compiler", "کامپایلر سی", "@C"],
    ["code", "gcc-c++", "G++", "C++ compiler", "کامپایلر سی‌پلاس‌پلاس", "@C++"],
    ["code", "ruby", "Ruby", "Ruby interpreter", "زبان روبی", "@Rb"],
    ["code", "php", "PHP", "Web development", "توسعهٔ وب", "@php"],
    ["code", "lua", "Lua", "Embedded scripting", "زبان لوا", "@Lua"],
    ["code", "cargo", "Cargo", "Rust package manager", "مدیریت بسته‌های راست", "rust"],
    ["code", "python3-pip", "pip", "Python packages", "مدیریت بسته‌های پایتون", "python"],
    ["code", "cmake", "CMake", "Build automation", "ساخت خودکار", "CMakeSetup"],
    ["code", "gnome-builder", "Builder", "GNOME development IDE", "محیط توسعهٔ گنوم", "builder"],
    ["code", "neovim", "Neovim", "Terminal editor", "ویرایشگر پایانه", "nvim"],
    ["code", "kate", "Kate", "Code editor", "ویرایشگر کد"],
    ["code", "meld", "Meld", "Compare & merge files", "مقایسه و ادغام فایل‌ها"],
    ["code", "sqlitebrowser", "DB Browser", "SQLite databases", "پایگاه دادهٔ اس‌کیوالایت"],
    ["tools", "foot", "Foot", "Wayland terminal", "پایانهٔ ویلند"],
    ["tools", "keepassxc", "KeePassXC", "Password manager", "مدیریت گذرواژه‌ها"],
    ["tools", "gnome-disk-utility", "GNOME Disks", "Drives & partitions", "دیسک‌ها و پارتیشن‌ها", "org.gnome.DiskUtility"],
    ["tools", "gnome-boxes", "Boxes", "Virtual machines", "ماشین‌های مجازی"],
    ["tools", "wine", "Wine", "Windows apps", "اجرای برنامه‌های ویندوز با واین"],
    ["tools", "file-roller", "File Roller", "Extract archives", "باز کردن بایگانی", "#layers"],
    ["tools", "fuzzel", "Fuzzel", "Keyboard launcher", "اجرای برنامه‌ها با صفحه‌کلید", "#search"],
    ["tools", "tumbler", "Tumbler", "Thunar thumbnails", "پیش‌نمایش تصاویر برای تونار", "#image"],
    ["tools", "flatpak", "Flatpak", "Desktop app packages", "بسته‌های فلت‌پک", "#shapes"],
    ["tools", "podman", "Podman", "Rootless containers", "کانتینرهای پادمن", "#layers"],
    ["tools", "distrobox", "Distrobox", "Linux environments", "محیط‌های لینوکس", "#app-window"]
].map(row => ({section: row[0], id: row[1], name: row[2], en: row[3], fa: row[4], icon: row[5] || row[1]}))

function normalized(text) {
    return text.toLowerCase().replace(/ي/g, "ی").replace(/ك/g, "ک").replace(/[\u064b-\u065f\u200c]/g, "")
}

function matches(query, section) {
    if (!query.trim()) {
        if (section === "picks") return ["firefox", "krita", "vlc", "libreoffice-writer", "blender", "supertuxkart",
            "Thunar", "thunderbird", "audacity"].map(name => apps.find(app => app.id === name))
        return apps.filter(app => app.section === section)
    }
    const terms = normalized(query.trim()).split(/\s+/)
    const hits = apps.filter(app => {
        const text = normalized([app.name, app.id, app.en, app.fa].join(" "))
        return terms.every(term => text.includes(term))
    })
    const rank = app => [app.id.toLowerCase(), app.name.toLowerCase()].includes(terms[0]) ? 0 : 1
    return hits.sort((a, b) => rank(a) - rank(b)).slice(0, 9)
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
