#!/bin/bash
# A pretend umu-run for the tests: it "installs" a store without Windows.
echo "$WINEPREFIX | $PROTONPATH | $PROTON_USE_XALIA $PROTON_NO_NTSYNC $QSG_RHI_BACKEND | $*" >> "$FAKE_LOG"
c="$WINEPREFIX/drive_c"
case "$1" in
  wineboot) mkdir -p "$c/windows" "$WINEPREFIX/dosdevices" ;;
  winetricks) ;;
  *setup_galaxy.exe) [ -n "$FAKE_FAIL" ] && exit 1; mkdir -p "$c/Program Files (x86)/GOG Galaxy" "$c/ProgramData/GOG.com/Galaxy"; echo MZ > "$c/Program Files (x86)/GOG Galaxy/GalaxyClient.exe"
    echo '{"libraryPath": "C:\\Games", "x": 1}' > "$c/ProgramData/GOG.com/Galaxy/config.json" ;;
  *Battle.net-Setup.exe) mkdir -p "$c/Program Files (x86)/Battle.net"; echo MZ > "$c/Program Files (x86)/Battle.net/Battle.net Launcher.exe"
    exec -a 'C:\Program Files (x86)\Battle.net\Battle.net.exe' sleep 600 ;;       # this installer never ends
esac
