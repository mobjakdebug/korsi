%pre --interpreter=/usr/bin/bash --erroronfail --log=/tmp/pre-anaconda-logs/korsi-planner.log
set -euo pipefail
echo KORSI_PLANNER_STARTED | tee /dev/console
echo 'Review the test disks on the VM display. Continue here after Finish review.' | tee /dev/console

# When called from a login session Fedora's helper starts a separate unit
# without returning the child's status. Start outside that session ourselves.
# Anaconda 45.30 sets both display names even in text mode. Drop just this
# pair in the %pre process. The new session still rejects inherited displays.
if [[ ${WAYLAND_DISPLAY-} == wl-sysinstall-0 && ${DISPLAY-} == :1 ]]; then
    unset WAYLAND_DISPLAY DISPLAY XAUTHORITY
fi
prefix=()
if [[ $(< /proc/self/loginuid) != 4294967295 ]]; then
    prefix=(/usr/bin/systemd-run --wait --quiet --collect --service-type=exec)
fi
status=0
"${prefix[@]}" /usr/libexec/anaconda/run-in-new-session \
    --user install-user --service anaconda --session-type wayland --session-class user \
    --session-desktop gnome-kiosk --vt 6 \
    /usr/bin/python3 -IB /run/install/repo/planner/guest.py --lab --kiosk || status=$?
if (( status != 42 )); then
    # The VM can exit as soon as STOPPED reaches serial. Keep child output private.
    echo "KORSI_PLANNER_EXIT=$status" | tee /dev/console
    echo KORSI_PLANNER_STOPPED | tee /dev/console
    echo 'Review cancelled or unavailable. Stop this trial. Use a new VM for the text installer.' | tee /dev/console
    exit 1
fi
echo KORSI_PLANNER_REVIEWED | tee /dev/console
echo 'No settings applied. Select only vda, uncheck vdb and choose Use Free Space and Btrfs.' | tee /dev/console
%end
