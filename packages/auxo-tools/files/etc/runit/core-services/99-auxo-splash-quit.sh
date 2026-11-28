# shellcheck shell=sh
# Close the Auxo boot splash at the end of runit stage 1 (see 03-auxo-splash.sh). It stays up a
# moment longer, so the peak has finished drawing, while the services and the login screen start.
if [ -e /run/auxo-splash ] && command -v plymouth >/dev/null 2>&1; then
    ( sleep 3; plymouth quit 2>/dev/null; rm -f /run/auxo-splash ) </dev/null >/dev/null 2>&1 &
fi
