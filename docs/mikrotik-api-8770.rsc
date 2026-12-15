# ============================================================
# NMS Kopegtel - aktifkan RouterOS API read-only di port 8770
# Target: RouterOS 6.48.3 (perintah kompatibel RouterOS v6/v7)
# Jalankan dari WinBox > New Terminal, atau:
#   /import file-name=mikrotik-api-8770.rsc
#
# GANTI dua nilai berikut sebelum dijalankan:
#   apiPass  : password sementara yang kuat (ASCII, tanpa tanda kutip)
#   nmsNet   : IP/subnet laptop NMS yang boleh memakai API
# ============================================================

:local apiPort 8770
:local apiUser "nms-ro"
:local apiPass "GANTI-PASSWORD-KUAT"
:local nmsNet "192.168.30.0/24"

# 0) Backup konfigurasi sebelum perubahan
/system backup save name=before-nms-api-8770

# 1) Grup read-only + izin API
#    Jika grup sudah ada, policy-nya diperbarui (tidak menambah duplikat).
:if ([:len [/user group find name=$apiUser]] = 0) do={
    /user group add name=$apiUser policy=read,api
} else={
    /user group set [find name=$apiUser] policy=read,api
}

# 2) User API read-only, dibatasi ke jaringan NMS
#    Jika user sudah ada, password/address-nya diperbarui.
:if ([:len [/user find name=$apiUser]] = 0) do={
    /user add name=$apiUser group=$apiUser password="$apiPass" address=$nmsNet
} else={
    /user set [find name=$apiUser] group=$apiUser password="$apiPass" address=$nmsNet
}

# 3) Pastikan service API aktif di port 8770 dan batasi sumbernya.
#    PERINGATAN: baris ini mengganti daftar address API yang sudah ada.
#    Jika ada sistem lain yang memakai API, tambahkan IP mereka ke $nmsNet.
/ip service set api port=$apiPort disabled=no address=$nmsNet

# 4) Rule firewall input agar API tidak tertahan rule drop.
#    Rule lama dengan komentar yang sama dihapus dulu supaya idempoten.
/ip firewall filter remove [find comment="NMS API"]
/ip firewall filter remove [find comment="NMS API 8770"]
/ip firewall filter add chain=input protocol=tcp dst-port=$apiPort src-address=$nmsNet action=accept place-before=0 comment="NMS API 8770"

# 5) Tampilkan hasil untuk verifikasi
/ip service print where name=api
/user print where name=$apiUser
/user group print where name=$apiUser
/ip firewall filter print where comment="NMS API 8770"
