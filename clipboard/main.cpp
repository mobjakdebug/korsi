// Private Wayland client for the nested Korsi shell. No polling, simulated
// keystrokes or clipboard payloads in command lines, IPC methods or log files.
#include "control.h"
#include "history.h"
#include <QCoreApplication>
#include <QSocketNotifier>
#include <QTimer>
#include <csignal>
#include <sys/prctl.h>

namespace {
constexpr auto Marker = "application/x-korsi-clipboard";
constexpr auto Text = "text/plain;charset=utf-8";

struct Offer {
    QByteArray mime, format;
    int rank = 0;
    bool skip = false;
    void add(QByteArray name) {
        const auto lower = name.toLower().replace(" ", "");
        // Never request a value to determine if it is a password. Some clients
        // mark the whole offer confidential, others use a separate hint MIME.
        if (lower == Marker || lower.contains("password") || lower.contains("secret") ||
            lower.contains("sensitive") || lower.contains("keepass") || lower.contains("excludeclipboard") ||
            lower.contains("skipclipboardhistory")) skip = true;
        int priority = 0;
        if (lower == "image/png") priority = 6;
        else if (lower == "image/jpeg") priority = 5;
        else if (lower == "image/webp") priority = 4;
        else if (lower == Text || lower == "text/plain;charset=\"utf-8\"") priority = 3;
        else if (lower == "text/plain") priority = 2;
        else if (lower == "utf8_string") priority = 1;
        if (priority > rank) {
            rank = priority;
            mime = std::move(name);
            format = priority > 3 ? lower.mid(6) : QByteArray("text");
        }
    }
};

// A slow owner or paste target must not wedge the shell, or keep a partial
// copy alive indefinitely. Only our end of an incoming pipe is nonblocking.
class Transfer : public QSocketNotifier {
public:
    QByteArray bytes;
    qsizetype offset = 0;
    Transfer(int fd, Type type, QObject *parent) : QSocketNotifier(fd, type, parent) {
        QTimer::singleShot(5000, this, &Transfer::finish);
    }
    ~Transfer() override { close(socket()); }
    void finish() { setEnabled(false); deleteLater(); }
};

bool nonblocking(int fd) {
    const int flags = fcntl(fd, F_GETFL);
    return flags >= 0 && fcntl(fd, F_SETFL, flags | O_NONBLOCK) == 0;
}

struct Source {
    QObject *parent;
    Clip clip;
    static void send(void *data, ext_data_control_source_v1 *, const char *mime, int fd) {
        auto *source = static_cast<Source *>(data);
        const auto &clip = source->clip;
        const QByteArray type(mime);
        const bool accepted = clip.size.isValid() ? type == "image/png" :
            (type == Text || type == "text/plain" || type == "UTF8_STRING");
        if (!accepted || source->parent->children().size() >= 8 || !nonblocking(fd)) { close(fd); return; }
        auto *writer = new Transfer(fd, QSocketNotifier::Write, source->parent);
        writer->bytes = clip.bytes;
        QObject::connect(writer, &QSocketNotifier::activated, writer, [writer] {
            auto remaining = writer->bytes.size() - writer->offset;
            auto count = write(writer->socket(), writer->bytes.constData() + writer->offset, remaining);
            if (count < 0 && (errno == EAGAIN || errno == EINTR)) return;
            if (count <= 0 || count == remaining) writer->finish();
            else writer->offset += count;
        });
    }
    static void cancelled(void *data, ext_data_control_source_v1 *source) {
        ext_data_control_source_v1_destroy(source);
        delete static_cast<Source *>(data);
    }
};

class Clipboard : public QObject {
    wl_display *display = nullptr;
    wl_seat *seat = nullptr;
    ext_data_control_manager_v1 *manager = nullptr;
    ext_data_control_device_v1 *device = nullptr;
    QObject writers;
    Transfer *reader = nullptr;
    History history;
    QByteArray input;
    bool visible = false, asleep = false, ready = false;
    int generation = 0;
    QSocketNotifier *output = nullptr;

    void flush() {
        if (wl_display_flush(display) >= 0) output->setEnabled(false);
        else if (errno == EAGAIN) output->setEnabled(true);
        else QCoreApplication::quit();
    }

    void reply(QString result = {}) {
        if (!visible || asleep) return;
        const QJsonObject state{{"result", result}, {"enabled", history.enabled()}, {"rows", history.rows()},
                                {"generation", generation}};
        const auto json = QJsonDocument(state).toJson(QJsonDocument::Compact) + '\n';
        if (fwrite(json.constData(), 1, json.size(), stdout) != size_t(json.size()) || fflush(stdout))
            QCoreApplication::quit();
    }

    void cancel() {
        if (reader) { delete reader; reader = nullptr; }
    }

    void receive(ext_data_control_offer_v1 *offer, const Offer &info) {
        int pipe[2];
        if (pipe2(pipe, O_CLOEXEC)) return;
        if (!nonblocking(pipe[0])) { close(pipe[0]); close(pipe[1]); return; }
        ext_data_control_offer_v1_receive(offer, info.mime.constData(), pipe[1]);
        close(pipe[1]);
        reader = new Transfer(pipe[0], QSocketNotifier::Read, this);
        connect(reader, &QObject::destroyed, this, [this] { reader = nullptr; });
        connect(reader, &QSocketNotifier::activated, reader, [this, format = info.format] {
            char buffer[65536];
            const auto n = read(reader->socket(), buffer, sizeof buffer);
            if (n < 0 && (errno == EAGAIN || errno == EINTR)) return;
            if (n > 0 && reader->bytes.size() + n <= (format == "text" ? MaxText : MaxImage)) {
                reader->bytes.append(buffer, n);
                return;
            }
            reader->finish();
            Clip clip;
            if (!n && !asleep && history.enabled() && clip.decode(std::move(reader->bytes), format)) {
                history.remember(std::move(clip));
                reply();
            }
        });
    }

    static void offered(void *, ext_data_control_device_v1 *, ext_data_control_offer_v1 *offer) {
        static const ext_data_control_offer_v1_listener listener{
            [](void *data, ext_data_control_offer_v1 *, const char *mime) { static_cast<Offer *>(data)->add(mime); }};
        ext_data_control_offer_v1_add_listener(offer, &listener, new Offer);
    }
    static void discard(ext_data_control_offer_v1 *offer) {
        if (!offer) return;
        delete static_cast<Offer *>(ext_data_control_offer_v1_get_user_data(offer));
        ext_data_control_offer_v1_destroy(offer);
    }
    static void selection(void *data, ext_data_control_device_v1 *, ext_data_control_offer_v1 *offer) {
        auto *self = static_cast<Clipboard *>(data);
        self->cancel();
        if (!offer) return;
        const auto *info = static_cast<Offer *>(ext_data_control_offer_v1_get_user_data(offer));
        if (self->ready && !self->asleep && self->history.enabled() && !info->skip && info->rank)
            self->receive(offer, *info);
        discard(offer);
    }

    void copy(const Clip &clip) {
        static const ext_data_control_source_v1_listener listener{Source::send, Source::cancelled};
        auto *source = ext_data_control_manager_v1_create_data_source(manager);
        ext_data_control_source_v1_add_listener(source, &listener, new Source{&writers, clip});
        ext_data_control_source_v1_offer(source, Marker);
        if (clip.size.isValid()) ext_data_control_source_v1_offer(source, "image/png");
        else for (const char *type : {Text, "text/plain", "UTF8_STRING"}) ext_data_control_source_v1_offer(source, type);
        ext_data_control_device_v1_set_selection(device, source);
        flush();
        history.remember(clip);
        reply("copied");
    }

    void command(const QJsonObject &request) {
        const auto action = request["action"].toString();
        const int id = request["id"].toInt();
        if (action == "sleep") { asleep = true; visible = false; cancel(); return; }
        if (action == "wake") { asleep = false; return; }
        if (action == "hide") { visible = false; return; }
        if (asleep) return;
        if (action == "show") { generation = request["generation"].toInt(); visible = true; reply(); return; }
        if (!visible) return;
        if (action == "copy" || action == "insert") {
            Clip clip;
            if (action == "insert") {
                const auto text = request["text"].toString().toUtf8();
                if (text.size() > 128 || !clip.decode(text, "text")) { reply("invalid"); return; }
            } else {
                clip = history.find(id);
                if (!clip.id) { reply("missing"); return; }
            }
            cancel();
            copy(clip);
            return;
        }
        if (action == "pause" || action == "recent" || action == "clear") cancel();
        const QString error = history.change(action, id);
        reply(error.isEmpty() ? "changed" : error);
    }

    void commands() {
        char bytes[4096];
        const auto n = read(STDIN_FILENO, bytes, sizeof bytes);
        if (n <= 0) { QCoreApplication::quit(); return; }
        input.append(bytes, n);
        while (input.contains('\n')) {
            auto end = input.indexOf('\n');
            command(QJsonDocument::fromJson(input.first(end)).object());
            input.remove(0, end + 1);
        }
        if (input.size() > 4096) QCoreApplication::quit();
    }

public:
    explicit Clipboard(const QString &base) : history(base) {}
    bool start() {
        display = wl_display_connect(nullptr);
        if (!display || !history.load()) return false;
        static const wl_registry_listener globals{
            [](void *data, wl_registry *registry, uint32_t id, const char *name, uint32_t version) {
                auto *self = static_cast<Clipboard *>(data);
                if (!strcmp(name, wl_seat_interface.name) && !self->seat && version >= 1)
                    self->seat = static_cast<wl_seat *>(wl_registry_bind(registry, id, &wl_seat_interface, 1));
                if (!strcmp(name, ext_data_control_manager_v1_interface.name) && !self->manager)
                    self->manager = static_cast<ext_data_control_manager_v1 *>(
                        wl_registry_bind(registry, id, &ext_data_control_manager_v1_interface, 1));
            }, [](void *, wl_registry *, uint32_t) {}};
        auto *registry = wl_display_get_registry(display);
        wl_registry_add_listener(registry, &globals, this);
        if (wl_display_roundtrip(display) < 0 || !seat || !manager) return false;
        wl_registry_destroy(registry);
        static const ext_data_control_device_v1_listener events{
            offered, selection, [](void *, ext_data_control_device_v1 *) { QCoreApplication::quit(); },
            [](void *, ext_data_control_device_v1 *, ext_data_control_offer_v1 *offer) { discard(offer); }};
        device = ext_data_control_manager_v1_get_data_device(manager, seat);
        ext_data_control_device_v1_add_listener(device, &events, this);
        // Ignore the initial selection. It might predate consent or a pause.
        if (wl_display_roundtrip(display) < 0) return false;
        ready = true;
        int fd = wl_display_get_fd(display);
        auto *eventsIn = new QSocketNotifier(fd, QSocketNotifier::Read, this);
        output = new QSocketNotifier(fd, QSocketNotifier::Write, this);
        connect(output, &QSocketNotifier::activated, this, &Clipboard::flush);
        connect(eventsIn, &QSocketNotifier::activated, this, [this] {
            if (wl_display_dispatch(display) < 0) QCoreApplication::quit();
            else flush();
        });
        auto *requests = new QSocketNotifier(STDIN_FILENO, QSocketNotifier::Read, this);
        connect(requests, &QSocketNotifier::activated, this, &Clipboard::commands);
        flush();
        return true;
    }
    ~Clipboard() override {
        cancel();
        if (display) wl_display_disconnect(display);
    }
};
}

int main(int argc, char **argv) {
    if (argc != 1 || getuid() == 0 || qgetenv("KORSI_SAFE") != "0" || qEnvironmentVariableIsEmpty("NIRI_SOCKET") ||
        qEnvironmentVariableIsEmpty("KORSI_SESSION_DIR") || qEnvironmentVariableIsEmpty("WAYLAND_DISPLAY")) return 2;
    umask(0077);
    prctl(PR_SET_DUMPABLE, 0);
    std::signal(SIGPIPE, SIG_IGN);
    QCoreApplication app(argc, argv);
    QImageReader::setAllocationLimit(96);
    auto base = qEnvironmentVariable("XDG_STATE_HOME");
    if (base.isEmpty()) base = QDir::homePath() + "/.local/state";
    Clipboard client(base);
    if (!QDir::isAbsolutePath(base) || !client.start()) return 1;
    return app.exec();
}
