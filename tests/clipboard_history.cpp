// Exercise the history policy with no display, real clipboard or user files.
#include "../clipboard/history.h"
#include <QCoreApplication>
#include <QTemporaryDir>
#include <cassert>

static Clip text(QByteArray data) {
    Clip c;
    assert(c.decode(data, "text"));
    return c;
}

int main(int argc, char **argv) {
    QCoreApplication app(argc, argv);
    umask(0077);
    QTemporaryDir base;
    assert(base.isValid());
    const QString file = base.path() + "/korsi/clipboard/state.json";
    const auto original = QByteArray("  سلام\n\t🙂  ");
    const auto temporary = QByteArray("session-only");
    {
        History h(base.path());
        assert(h.load() && !h.enabled());
        h.remember(text(temporary));
        assert(h.rows().isEmpty() && !QFile::exists(file));
        assert(h.change("enable", 0).isEmpty());
        History other(base.path());
        assert(!other.load());
        h.remember(text(original));
        assert(h.change("pin", 1).isEmpty());
        h.remember(text(temporary));
        h.remember(text(original));
        assert(h.rows().size() == 2 && h.rows().first().toObject()["id"].toInt() == 1);
        assert(h.find(1).pinned && h.find(1).bytes == original);
        assert(h.change("pause", 0).isEmpty());
        h.remember(text("skipped"));
        assert(h.rows().size() == 2);
        QFile saved(file);
        assert(saved.open(QIODevice::ReadOnly));
        auto json = saved.readAll();
        assert(json.contains(original.toBase64()) && !json.contains(temporary.toBase64()));
    }
    {
        History h(base.path());
        assert(h.load() && !h.enabled() && h.rows().size() == 1 && h.find(1).bytes == original);
        assert(h.change("enable", 0).isEmpty());
        for (int i = 0; i < 64; ++i) h.remember(text(QByteArray::number(i)));
        assert(h.rows().size() == 32 && h.find(1).pinned && !h.find(2).id);
        assert(h.change("delete", 2) == "missing");
        for (int id = 65; id > 58; --id) assert(h.change("pin", id).isEmpty());
        assert(h.change("pin", 58) == "limit" && !h.find(58).pinned);
        assert(h.change("recent", 0).isEmpty() && h.rows().size() == 8);
        assert(h.change("pin", 1).isEmpty() && !h.find(1).pinned);
        assert(h.change("delete", 65).isEmpty() && !h.find(65).id);
        assert(h.change("clear", 0).isEmpty() && h.rows().isEmpty());
        for (int i = 0; i < 5; ++i) {
            Clip c;
            c.size = QSize(1600, 1200);
            c.bytes = QByteArray(7 * MiB, 'a' + i);
            h.remember(c);
        }
        assert(h.rows().size() == 3);
        assert(h.change("pin", 70).isEmpty());
        assert(h.change("pin", 69) == "limit");
        assert(h.change("clear", 0).isEmpty());
    }
    {
        History h(base.path());
        assert(h.load() && h.enabled() && h.rows().isEmpty());
        assert(!Clip().decode(QByteArray("a\0b", 3), "text"));
        assert(!Clip().decode(QByteArray(1, char(0xff)), "text"));
        assert(!Clip().decode(QByteArray(MaxText + 1, 'x'), "text"));
        assert(!Clip().decode(QByteArray(MaxImage + 1, 'x'), "png"));
        assert(!Clip().decode("<svg/>", "svg"));
        QImage image(512, 288, QImage::Format_RGB32);
        image.fill(Qt::blue);
        for (QByteArray format : {"png", "jpeg", "webp"}) {
            // Fedora's minimal RPM builder lacks the optional WebP plugin.
            // The desktop package requires it and exercises it in the picker.
            if (format == "webp" && !QImageReader::supportedImageFormats().contains(format)) {
                puts("WebP plugin unavailable in this build root; checking PNG and JPEG.");
                continue;
            }
            QBuffer data;
            assert(data.open(QIODevice::WriteOnly));
            assert(image.save(&data, format.constData()));
            Clip c;
            assert(c.decode(data.data(), format) && c.size == image.size());
            assert(c.preview.startsWith("data:image/png;base64,"));
            assert(QImage::fromData(c.bytes, "PNG").size() == image.size());
        }
        QImage wide(16385, 1, QImage::Format_RGB32);
        wide.fill(Qt::red);
        QBuffer over;
        assert(over.open(QIODevice::WriteOnly) && wide.save(&over, "PNG"));
        assert(!Clip().decode(over.data(), "png"));
        assert(QFile::setPermissions(QFileInfo(file).path(), QFile::ReadOwner | QFile::ExeOwner));
        assert(h.change("pause", 0) == "temporaryPause" && !h.enabled());
        h.remember(text("private"));
        assert(h.rows().isEmpty());
        assert(QFile::setPermissions(QFileInfo(file).path(), QFile::ReadOwner | QFile::WriteOwner | QFile::ExeOwner));
        assert(h.change("enable", 0).isEmpty());
        h.remember(text(original));
        assert(QFile::rename(file, file + ".old") && QFile::link(file + ".old", file));
        assert(h.change("pin", 1) == "save" && !h.find(1).pinned && QFileInfo(file).isSymLink());
        assert(QFile::remove(file) && QFile::rename(file + ".old", file));
    }
    assert(QFile::setPermissions(file, QFile::ReadOwner | QFile::WriteOwner | QFile::ReadOther));
    assert(!History(base.path()).load());
    assert(QFile::setPermissions(file, QFile::ReadOwner | QFile::WriteOwner));
    QFile corrupt(file);
    assert(corrupt.open(QIODevice::WriteOnly) && corrupt.write("{wrong") == 6);
    corrupt.close();
    assert(!History(base.path()).load() && corrupt.size() == 6);
    assert(QFile::rename(file, file + ".orig") && QFile::link(file + ".orig", file));
    assert(!History(base.path()).load() && QFileInfo(file).isSymLink());
    puts("History: consent, deduplication, byte and pin limits, formats, restart, pause, clear and failed saves passed.");
}
