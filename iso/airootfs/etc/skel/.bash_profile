# Seed the disposable live home as the unprivileged user.
mkdir -p "$HOME/.config"
cp -Rn /etc/skel/.config/. "$HOME/.config/"
if [[ -z ${WAYLAND_DISPLAY:-} && -z ${KORSI_SESSION_ENDED:-} && $(tty) == /dev/tty1 ]]; then
    exec /usr/local/bin/korsi-session
fi
