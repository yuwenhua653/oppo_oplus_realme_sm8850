[ "$(getprop ro.product.device)" = myron ] || abort "Requires myron"
[ "$(uname -r)" = 6.12.118-gb5ed8bcc4a5a-yuzuli ] || abort "Requires the b5ed8bcc 6.12.118 kernel"
(cd "$MODPATH" && sha256sum -c SHA256SUMS) || abort "Module files failed checksum verification"
set_perm_recursive "$MODPATH" 0 0 0755 0644
set_perm "$MODPATH/post-fs-data.sh" 0 0 0755
ui_print "Six kernel-matched thermal modules installed. Reboot normally into Android."
