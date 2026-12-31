#!/bin/bash
# Runs the desktop tests on every desktop that is installed. Needs: Xvfb, dbus-run-session, and any of the desktops below.
cd "$(dirname "$0")" || exit 1
PY=${PYTHON:-python3}; bad=0; ran=0; n=90
try() { # name, command line
  n=$((n + 1)); echo "== $1"; ran=$((ran + 1))
  Xvfb ":$n" -screen 0 1600x1000x24 +extension Composite >/dev/null 2>&1 & x=$!
  sleep 1
  if GSH_DESKTOP="$1" DISPLAY=:$n XDG_SESSION_TYPE=x11 timeout -k 5 240 dbus-run-session -- bash -c "($2) >/tmp/gsh-wm-$n.log 2>&1 & sleep 4; $PY test_desktop.py $TESTS" 2>&1 | tee /tmp/gsh-test-$n.log; test "${PIPESTATUS[0]}" = 0; then echo "   $1: OK"; else echo "   $1: FAILED"; bad=1; fi
  kill $x; wait $x 2>/dev/null
}
want() { command -v "$1" >/dev/null && { [ -z "$ONLY" ] || [ "$ONLY" = "$1" ]; }; }
want picom    && want openbox && try "openbox + picom" "openbox & exec picom --backend xrender --config /dev/null"
[ "$ONLY" = picom ] && try "openbox + picom" "openbox & exec picom --backend xrender --config /dev/null"
want xfwm4    && try "Xfce (xfwm4)" "exec xfwm4 --compositor=on"
want kwin_x11 && try "KDE (kwin_x11)" "exec env KWIN_COMPOSE=O2 LIBGL_ALWAYS_SOFTWARE=1 kwin_x11"
want muffin   && try "Cinnamon (muffin)" "exec env LIBGL_ALWAYS_SOFTWARE=1 muffin --x11"
want mutter   && try "GNOME (mutter)" "exec env LIBGL_ALWAYS_SOFTWARE=1 mutter --x11"
[ $ran -gt 0 ] || { echo "no desktop found"; exit 1; }
exit $bad
