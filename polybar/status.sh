#!/usr/bin/env bash
# Status modules for polybar. Same numbers and thresholds as i3blocks/config.
# Usage: status.sh music|uptime|load|temp|net|battery|disk|memory

LABEL=${LABEL:-#7EF074}
WARN=${WARN:-#E5C07B}
ALERT=${ALERT:-#E06C75}

# show <color> <label> <value>
show() { printf '%%{F%s}%s%%{F-} %s\n' "$1" "$2" "$3"; }

case $1 in
music)
    case $(playerctl status 2>/dev/null) in
        Playing) icon="▶" ;;
        Paused)  icon="⏸" ;;
        *)       echo; exit 0 ;;
    esac
    text=$(playerctl metadata --format '{{artist}} - {{title}}' 2>/dev/null)
    # a title must not be able to inject polybar %{...} tags
    text=${text//'%{'/'% {'}
    (( ${#text} > 90 )) && text="${text:0:89}…"
    [ -n "$text" ] && echo "$icon $text" || echo
    ;;
uptime)
    read -r s _ < /proc/uptime
    s=${s%.*}
    d=$((s / 86400))
    if   (( d > 0 ));     then v="${d}d"
    elif (( s >= 3600 )); then v="$((s / 3600))h"
    else v="$((s / 60))m"
    fi
    if   (( d > 20 )); then v="%{F$ALERT}$v%{F-}"
    elif (( d > 10 )); then v="%{F$WARN}$v%{F-}"
    fi
    show "$LABEL" "UP:" "$v"
    ;;
load)
    read -r l _ < /proc/loadavg
    color=$LABEL
    (( ${l%.*} >= 8 ))  && color=$WARN
    (( ${l%.*} >= 16 )) && color=$ALERT
    show "$color" "LOAD:" "$l"
    ;;
temp)
    p=$(ls /sys/devices/pci0000:00/0000:00:18.3/hwmon/hwmon*/temp1_input 2>/dev/null | head -n1)
    if [ -n "$p" ]; then
        raw=$(cat "$p")
    else
        raw=$(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | sort -nr | head -n1)
    fi
    [ -n "$raw" ] || exit 0
    t=$((raw / 1000))
    color=$LABEL
    (( t >= 60 )) && color=$WARN
    (( t >= 80 )) && color=$ALERT
    show "$color" "TEMP:" "$t °C"
    ;;
net)
    # same script as i3bar; color the W: / E: labels
    ~/.config/i3blocks/netip |
        sed -E "s/%\{/% {/g; s/(^| \| )([WE]:)/\1%{F$LABEL}\2%{F-}/g"
    ;;
battery)
    b=$(ls -d /sys/class/power_supply/BAT* 2>/dev/null | head -n1)
    [ -d "$b" ] || exit 0
    cap=$(cat "$b/capacity" 2>/dev/null)
    stat=$(cat "$b/status" 2>/dev/null)
    [ -n "$cap" ] || exit 0
    color=$LABEL
    (( cap <= 30 )) && color=$WARN
    (( cap <= 15 )) && color=$ALERT
    show "$color" "BAT:" "$cap% ($stat)"
    ;;
disk)
    # a host file can set BAR_DISK_TB=0 to leave out the terabyte figure
    show "$LABEL" "DISK:" "$(df -k / | awk -v tb="${BAR_DISK_TB:-1}" 'NR==2 {printf "%dG", $4/(1024*1024); if (tb) printf " (%.2fT)", $4/(1024*1024*1024)}')"
    ;;
memory)
    # used/available; label warns when little is available
    pct=$(free -m | awk '/^Mem:/ {printf "%d", $7/$2*100}')
    color=$LABEL
    (( pct <= 40 )) && color=$WARN
    (( pct <= 20 )) && color=$ALERT
    show "$color" "MEM:" "$(free -h | awk '/^Mem:/ {print $3 "/" $7}')"
    ;;
esac
