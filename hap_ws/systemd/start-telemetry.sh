#!/bin/bash
set -e
cd "$HOME/hap_ws"
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
mkdir -p recordings
boot_id=$(cat /proc/sys/kernel/random/boot_id)
# Reuse this boot's recording across service and node restarts.
state=recordings/.current-boot
if [[ -f "$state" ]] && read -r previous filename < "$state" &&
    [[ "$previous" == "$boot_id" && "$filename" == telemetry-*.jsonl && "$filename" != */* ]]; then
    : # Already selected for this boot.
elif [[ -f "recordings/telemetry-$boot_id.jsonl" ]]; then
    # Keep an in-progress recording from the previous naming scheme.
    filename="telemetry-$boot_id.jsonl"
else
    stamp=$(TZ=Europe/Copenhagen date +%Y-%m-%d_%H-%M-%S)
    filename="telemetry-$stamp.jsonl"
    # Handle repeated wall-clock times, including daylight saving changes.
    n=1
    while [[ -e "recordings/$filename" ]]; do
        filename="telemetry-$stamp-$n.jsonl"
        ((n+=1))
    done
    echo "$boot_id $filename" > "$state.tmp"
    mv "$state.tmp" "$state"
fi
exec ros2 launch hap_telemetry telemetry.launch.py use_sim:=false respawn:=true \
    "output_file:=$PWD/recordings/$filename"
