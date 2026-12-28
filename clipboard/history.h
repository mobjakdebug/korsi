// Only explicit pins and the user's opt-in go to disk. The shell gets bounded
// plain text and thumbnails over its private pipe while the menu is open.
#pragma once
#include <QBuffer>
#include <QDateTime>
#include <QDir>
#include <QImageReader>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLockFile>
#include <QSaveFile>
#include <algorithm>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>

constexpr int MiB = 1024 * 1024;
constexpr int MaxText = MiB / 2, MaxImage = 8 * MiB, MaxPins = 8, MaxPinnedBytes = 12 * MiB;

struct Clip {
    int id = 0;
    QByteArray bytes;
    QString preview;
    QSize size;
    qint64 time = QDateTime::currentMSecsSinceEpoch();
    bool pinned = false;

    bool decode(QByteArray data, const QByteArray &format) {
        if (data.isEmpty()) return false;
        if (format == "text") {
            if (data.size() > MaxText || data.contains('\0') || !data.isValidUtf8()) return false;
            bytes = std::move(data);
            preview = QString::fromUtf8(bytes.first(qMin<qsizetype>(4096, bytes.size()))).simplified().left(512);
            return true;
        }
        if (data.size() > MaxImage || (format != "png" && format != "jpeg" && format != "webp")) return false;
        QBuffer input(&data);
        input.open(QIODevice::ReadOnly);
        QImageReader reader(&input, format);
        reader.setAutoDetectImageFormat(false);
        size = reader.size();
        if (size.isEmpty() || size.width() > 16384 || size.height() > 16384 ||
            qint64(size.width()) * size.height() > 16777216) return false;
        reader.setAutoTransform(true);
        const QImage image = reader.read();
        if (image.isNull()) return false;
        size = image.size();
        if (format == "png") bytes = std::move(data);
        else {
            // Offer a single interoperable still image even to PNG-only clients.
            QBuffer output(&bytes);
            output.open(QIODevice::WriteOnly);
            if (!image.save(&output, "PNG") || bytes.size() > MaxImage) return false;
        }
        QBuffer thumb;
        thumb.open(QIODevice::WriteOnly);
        if (!image.scaled(96, 72, Qt::KeepAspectRatio, Qt::SmoothTransformation).save(&thumb, "PNG")) return false;
        preview = "data:image/png;base64," + QString::fromLatin1(thumb.data().toBase64());
        return true;
    }

    QJsonObject row() const {
        return {{"id", id}, {"pinned", pinned}, {"time", time}, {"bytes", bytes.size()},
                {"width", size.width()}, {"height", size.height()}, {"preview", preview}};
    }
};

class History {
    const QString dir;
    const QString file;
    QLockFile lock;
    QList<Clip> items;
    int serial = 0;
    bool recording = false;
    struct stat saved{};

    bool acquire() {
        if (!QDir::isAbsolutePath(dir) || (!lock.isLocked() && !QDir().mkpath(dir))) return false;
        struct stat st{};
        return lstat(QFile::encodeName(dir), &st) == 0 && S_ISDIR(st.st_mode) && st.st_uid == getuid() &&
               !(st.st_mode & 0077) && (lock.isLocked() || lock.tryLock(0));
    }

    bool unchanged() const {
        struct stat current{};
        if (lstat(QFile::encodeName(file), &current) != 0) return errno == ENOENT && !saved.st_nlink;
        return saved.st_nlink && current.st_dev == saved.st_dev && current.st_ino == saved.st_ino &&
               current.st_ctim.tv_sec == saved.st_ctim.tv_sec && current.st_ctim.tv_nsec == saved.st_ctim.tv_nsec;
    }

    bool save(const QList<Clip> &candidate, bool enabled) {
        // Recheck after taking the writer lock. Preserve external replacements,
        // deletions and edits, including a file created by another session.
        if (!acquire() || !unchanged()) return false;
        QJsonArray pins;
        int total = 0;
        for (const auto &clip : candidate) {
            if (!clip.pinned) continue;
            total += clip.bytes.size();
            if (pins.size() == MaxPins || total > MaxPinnedBytes) return false;
            pins.append(QJsonObject{{"type", clip.size.isValid() ? "png" : "text"}, {"time", clip.time},
                                    {"data", QString::fromLatin1(clip.bytes.toBase64())}});
        }
        const QJsonDocument state(QJsonObject{{"version", 1}, {"enabled", enabled}, {"pins", pins}});
        const auto data = state.toJson(QJsonDocument::Compact);
        QSaveFile target(file);
        return target.open(QIODevice::WriteOnly) && target.setPermissions(QFile::ReadOwner | QFile::WriteOwner) &&
               target.write(data) == data.size() && unchanged() && target.commit() &&
               lstat(QFile::encodeName(file), &saved) == 0;
    }

public:
    explicit History(const QString &base): dir(base + "/korsi/clipboard"), file(dir + "/state.json"),
                                           lock(dir + "/writer.lock") {
        lock.setStaleLockTime(0);
    }

    bool load() {
        struct stat st{};
        if (lstat(QFile::encodeName(file), &st) != 0) return errno == ENOENT;
        if (!acquire()) return false;
        QFile input;
        const int fd = open(QFile::encodeName(file), O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
        if (fd < 0) return false;
        if (!input.open(fd, QIODevice::ReadOnly, QFileDevice::AutoCloseHandle)) { close(fd); return false; }
        if (fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_uid != getuid() || (st.st_mode & 0077) ||
            st.st_nlink != 1 || st.st_size > 17 * MiB) return false;
        const auto obj = QJsonDocument::fromJson(input.read(17 * MiB + 1)).object();
        const auto pins = obj["pins"].toArray();
        if (obj["version"].toInt() != 1 || !obj["enabled"].isBool() || !obj["pins"].isArray() ||
            pins.size() > MaxPins) return false;
        QList<Clip> restored;
        int total = 0;
        for (const auto &v : pins) {
            const auto pin = v.toObject();
            const auto format = pin["type"].toString().toLatin1();
            auto bytes = QByteArray::fromBase64(pin["data"].toString().toLatin1(), QByteArray::AbortOnBase64DecodingErrors);
            total += bytes.size();
            Clip clip;
            clip.pinned = true;
            clip.id = ++serial;
            clip.time = pin["time"].toInteger();
            if (clip.time <= 0 || total > MaxPinnedBytes || (format != "png" && format != "text") ||
                !clip.decode(std::move(bytes), format)) return false;
            restored.append(std::move(clip));
        }
        items = std::move(restored);
        saved = st;
        recording = obj["enabled"].toBool();
        return true;
    }

    bool enabled() const { return recording; }
    QJsonArray rows() const {
        QJsonArray rows;
        for (const auto &clip : items) rows.append(clip.row());
        return rows;
    }

    Clip find(int id) const {
        for (const auto &clip : items) if (clip.id == id) return clip;
        return {};
    }

    void remember(Clip clip) {
        if (!recording) return;
        // Keep stable ids so an older visible row can never target a newer copy.
        int total = clip.bytes.size();
        for (int i = items.size() - 1; i >= 0; --i) {
            const auto &other = items.at(i);
            if (clip.size == other.size && clip.bytes == other.bytes) {
                clip.id = other.id;
                clip.pinned = other.pinned;
                items.removeAt(i);
            } else total += other.bytes.size();
        }
        if (!clip.id) clip.id = ++serial;
        clip.time = QDateTime::currentMSecsSinceEpoch();
        items.prepend(std::move(clip));
        for (int i = items.size() - 1; i > 0 && (items.size() > 32 || total > 24 * MiB); --i) {
            if (!items.at(i).pinned) {
                total -= items.at(i).bytes.size();
                items.removeAt(i);
            }
        }
    }

    QString change(const QString &action, int id) {
        auto next = items;
        bool enabled = recording;
        bool persist = true;
        if (action == "enable" || action == "pause") enabled = action == "enable";
        else if (action == "clear") next.clear();
        else if (action == "recent") {
            next.removeIf([](const Clip &clip) { return !clip.pinned; });
            persist = false;
        } else {
            auto it = std::find_if(next.begin(), next.end(), [id](const Clip &clip) { return clip.id == id; });
            if (it == next.end()) return "missing";
            if (action == "delete") { persist = it->pinned; next.erase(it); }
            else if (action == "pin") {
                it->pinned = !it->pinned;
                int count = 0, total = 0;
                for (const auto &clip : std::as_const(next)) if (clip.pinned) { ++count; total += clip.bytes.size(); }
                if (count > MaxPins || total > MaxPinnedBytes) return "limit";
            } else return "invalid";
        }
        if (persist && !save(next, enabled)) {
            // A full or read-only disk must never keep recording after Pause.
            if (action == "pause") { recording = false; return "temporaryPause"; }
            return "save";
        }
        recording = enabled;
        items = std::move(next);
        return {};
    }
};
