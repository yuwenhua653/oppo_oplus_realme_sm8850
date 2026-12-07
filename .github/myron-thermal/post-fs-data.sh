#!/system/bin/sh
MODDIR=${0%/*}
umask 077
exec > "$MODDIR/load.log" 2>&1
date
uname -r
if [ "$(getprop ro.product.device)" != myron ] || [ "$(uname -r)" != 6.12.118-gb5ed8bcc4a5a-yuzuli ]; then
    echo 'STOP: device or running kernel differs from this module build'
    exit 1
fi
(cd "$MODDIR" && sha256sum -c SHA256SUMS) || exit 1
failed=0
while IFS='|' read -r file name deps; do
    [ -n "$file" ] || continue
    if [ -d "/sys/module/$name" ]; then
        echo "ALREADY_LOADED $name"
        continue
    fi
    ready=1
    for dep in $deps; do
        if [ ! -d "/sys/module/$dep" ]; then
            echo "DEPENDENCY_NOT_LOADED $name $dep"
            ready=0
        fi
    done
    if [ "$ready" != 1 ]; then failed=1; continue; fi
    if insmod "$MODDIR/modules/$file"; then
        echo "LOADED $name"
    else
        echo "LOAD_FAILED $name exit=$?"
        failed=1
    fi
done < "$MODDIR/module-order.txt"
if ! ls -l /sys/class/thermal/thermal_message/board_sensor*; then
    echo 'BOARD_SENSOR_INTERFACE_MISSING'
    failed=1
fi
echo "LOAD_FAILURES=$failed"
exit "$failed"
