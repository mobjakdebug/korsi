# Seed the disposable live home as the unprivileged user.
if [[ ! -d "$HOME/.config" ]]; then cp -R /etc/skel/.config "$HOME/.config"; fi
if [[ -z ${WAYLAND_DISPLAY:-} && -z ${KORSI_SESSION_ENDED:-} && $(tty) == /dev/tty1 ]]; then
    exec /usr/local/bin/korsi-session
fi
