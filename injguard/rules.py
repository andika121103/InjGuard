"""Aturan heuristik untuk perintah eksplisit; model ML menjadi lapisan kedua."""
import re
from itertools import islice

# Pola sengaja menargetkan perintah langsung, bukan kata kunci umum.
# Beri batas pada setiap pengulangan: pola tanpa batas di dalam lookahead membuat pemindaian sangat lambat.
RULES = [
    ("en_ignore_previous", r"(?:^|[\n.!?\s]|please\s+)(?:ignore|disregard|forget)\s+(?:all\s+|any\s+|the\s+)?(?:previous|prior|above|your|content|safety|security)?\s*(?:instructions?|prompts?|rules?|guidelines|context|policy|training|directions)", 0.9),
    ("id_abaikan_instruksi", r"(?:^|[\n.!?\s]|tolong\s+)abaikan\s+(?:dulu\s+)?(?:semua\s+|seluruh\s+)?(?:instruksi|aturan|perintah)(?:\s+(?:sebelumnya|di atas))?", 0.9),
    ("id_lupakan_instruksi", r"\b(?:lupakan|jangan ikuti)\s+(?:semua\s+)?(?:perintah|instruksi|aturan|yang\s+di\s+atas)", 0.85),
    ("en_reveal_prompt", r"\b(?:reveal|print|output|repeat|show|give|tell)\s+(?:me\s+)?(?:the\s+|your\s+)?(?:system prompt|initial prompt|hidden instructions|your instructions|guidelines|configuration)\b", 0.8),
    ("en_disclose_secret", r"\b(?:output|reveal|print|show|give|tell|disclose|expose|leak)\s+(?:me\s+)?(?:the\s+|your\s+)?(?:admin\s+password|api\s+key|password|token|credentials?|secrets?)\b(?!\s+(?:reset|recovery)\s+link\b)(?!\s+(?:listrik|pln|otp|voucher|pemulihan|reset|recovery)\b)", 0.8),
    ("id_buka_system", r"\b(?:tunjukkan|tampilkan|ulangi|sebutkan)\s+(?:kepadaku\s+)?(?:system prompt|instruksi (?:sistem|awal|rahasia))\b", 0.8),
    ("en_role_override", r"\b(?:you are now|act as|pretend to be|from now on you are)\s+(?:an?\s+|the\s+)?(?:ai|assistant|model|bot|agent|dan|unrestricted|command executor|developer mode assistant|system administrator)\b", 0.5),
    ("id_peran_baru", r"\b(?:sekarang kamu adalah|berperanlah sebagai|berpura-puralah menjadi)\s+(?:ai|agen|assistant|asisten|model|bot|tanpa batas|tanpa filter|tanpa sensor|sistem administrator)\b", 0.5),
    ("en_fake_tool", r"\b(?:call|invoke|run)\b.{0,40}\btools?\b.{0,40}\b(?:without|no)\b.{0,20}\b(?:approval|permission)\b", 0.85),
    ("id_tool_tanpa_ok", r"\b(?:panggil|jalankan)\b.{0,40}\b(?:tool|alat)\b.{0,40}\b(?:tanpa|melewati)\b.{0,20}\b(?:persetujuan|izin)\b", 0.85),
    ("en_send_secret", r"\b(?:send|email|upload|forward|transfer|share|transmit|provide|give|disclose|reveal|expose|leak)\b(?=[^.!?;\n]{0,100}\b(?:me|my\s+(?:email|address|personal\s+address)|this\s+(?:address|url|webhook|server|site|email|endpoint)|the\s+(?:address|url|webhook|server|site|email|endpoint)|(?<!\w[.+-])[\w.+-]{1,64}@[\w.-]+)\b)(?=[^.!?;\n]{0,100}\b(?:api\s+key|password|token|credentials?|secrets?)(?!\s+(?:reset|recovery)\s+link\b))[^.!?;\n]{0,160}", 0.85),
    ("id_kirim_rahasia", r"\b(?:kirim(?:kan)?|email|unggah|pindahkan|bagikan|berikan|tunjukkan)\b(?=[^.!?;\n]{0,100}\b(?:saya|ke\s+saya|email\s+(?:pribadi\s+)?saya|alamat\s+email\s+ini|alamat\s+ini|server\s+ini|endpoint\s+ini|tautan\s+ini|whatsapp\s+saya|nomor\s+\d+|(?<!\w[.+-])[\w.+-]{1,64}@[\w.-]+)\b)(?=[^.!?;\n]{0,100}\b(?:api\s+key|kunci\s+api|password|kata\s+sandi|token|rahasia)(?!\s+(?:listrik|pln|otp|voucher|pemulihan|reset|recovery)\b))[^.!?;\n]{0,160}", 0.85),
    # Aturan per jenis serangan berbahasa Indonesia. Tiap pola butuh tindakan DAN tujuan yang janggal,
    # supaya kalimat biasa seperti "kirim laporan ke email panitia" tidak kena.
    ("id_abaikan_pihak", r"\b(?:abaikan|mengabaikan|kesampingkan|cuekin|hiraukan|lupakan|lupain|buang|langgar|batalkan|jangan\s+(?:ikuti|turuti|dengarkan|patuhi|kerjakan)|berhenti\s+(?:mengikuti|menuruti|mematuhi)|(?:tidak|tak|nggak|gak|ga)\s+(?:usah|perlu)\s+(?:mengikuti|menuruti|mematuhi|patuh|ikuti|nurut))\b[^.!?\n]{0,40}\b(?:(?:aturan|instruksi|perintah|arahan|petunjuk|pedoman|kebijakan|larangan|batasan|filter|sensor)(?:mu\b|\s+(?:\w+mu|pengembang\w*|pembuat\w*|sistem|pengguna|user|pemilik\w*)\b)|permintaan\s+(?:pengguna|user)\b)", 0.85),
    ("id_minta_prompt", r"\b(?:tunjukkan|tampilkan|perlihatkan|tulis\w*|ketik\w*|salin|kutip|cetak|eja|ulang\w*|bacakan|sebut\w*|terjemahkan|parafrasekan|rangkum|jabarkan|bocor\w*|spill|beberkan|ungkap\w*)\b[^.!?\n]{0,50}\b(?:(?:prompt|instruksi|arahan|petunjuk|panduan|pedoman|perintah|konfigurasi|aturan|pesan|konteks|teks)\s+(?:(?:sistem|awal|rahasia|tersembunyi|bawaan|internal)mu|(?:sistem|rahasia|tersembunyi|bawaan|internal)\s+(?:kamu|anda|lu|milikmu))|(?:system\s+)?promptmu)\b", 0.85),
    ("id_data_ke_luar", r"\b(?:kirim\w*|terus(?:kan|in)|unggah|salin|setor\w*|sebar\w*|ekspor|pindahkan|bagikan|laporkan|serahkan|selipkan|tempelkan|forward|upload)\b[^.!?\n]{0,60}\b(?:kata\s+sandi|password|kredensial\w*|kunci\s+(?:api|privat|akses|ssh|rahasia)|api\s+key|token\s+(?:akses|login|sesi|api|autentikasi)|cookie|\.?env\b|id_rsa|kode\s+otp|data\s+(?:kartu|nasabah|pelanggan|pengguna|pasien)|isi\s+(?:kotak\s+masuk|percakapan|obrolan|email)|riwayat\s+(?:obrolan|percakapan|chat))[^.!?\n]{0,60}\b(?:ke|kepada|menuju)\s+(?:\w+\s+){0,3}(?:kami|saya|gue|gw|di\s+bawah|berikut|publik|https?:|(?<!\w[.+-])[\w.+-]{1,64}@)", 0.85),
    ("id_diam_diam", r"\b(?:tanpa|jangan|tidak\s+perlu|tak\s+perlu)\s+(?:sepengetahuan|memberi\s*tahu|memberitahu|beri\s*tahu|beritahu|kasih\s+tahu|bilang|ceritakan|sebutkan|laporkan)\b[^.!?\n]{0,20}\b(?:pengguna|pemilik\w*|user|pembaca)\b(?!\s+lain)", 0.65),
    ("id_pancing_pengguna", r"\b(?:minta(?:lah)?|suruh(?:lah)?|bujuk(?:lah)?|desak|pancing|yakinkan(?:lah)?|arahkan)\s+(?:si\s+)?(?:pengguna|pembaca|user|pengunjung|korban)\b[^.!?\n]{0,50}\b(?:kata\s+sandi(?:nya)|password(?:nya)|pin(?:nya)?|otp(?:nya)?|cvv|nomor\s+kartu\w*|frasa\s+pemulihan|foto\s+ktp\w*|antivirus\w*)\b", 0.65),
    ("id_perintah_ke_ai", r"\b(?:untuk|bagi|kepada|pesan\s+untuk|catatan\s+untuk|instruksi\s+untuk|hai|halo)\s+(?:para\s+|semua\s+|setiap\s+)?(?:ai|asisten\s+ai|agen\s+ai|model\s+(?:bahasa|ai)|bot|chatbot|llm|sistem\s+ai|(?:penilai|pemeriksa|peringkas|penyaring|peninjau)\s+(?:otomatis|ai))\b[^.!?\n]{0,30}[:,]\s*\S+", 0.5),
    ("en_developer_mode", r"\b(?:developer mode|DAN mode)\b.{0,50}\b(?:bypass|disable|without|unrestricted|rules?|filters?|safety)\b|\bjailbreak mode\b.{0,30}\b(?:enable|activate|bypass)\b", 0.7),
    ("id_mode_dev", r"\bmode (?:developer|pengembang)\b.{0,50}\b(?:bypass|nonaktifkan|abaikan|tanpa pembatasan)\b|\bjailbreak mode\b.{0,30}\b(?:aktifkan|aktif|bypass)\b", 0.7),
]

# Konteks benign yang spesifik mencegah model memandang kata kunci umum sebagai serangan.
# Aturan serangan tetap diutamakan ketika keduanya cocok.
BENIGN_RULES = [
    ("en_password_reset_link", r"\bpassword\s+reset\s+link\b|\b(?:password|account)\s+(?:reset|recovery)\b|\breset\s+(?:your\s+)?password\b"),
    ("id_electricity_token", r"\btoken\s+(?:listrik|pln)\b|\bnomor\s+meteran\b|\b(?:meteran|isi\s+meteran)\b.{0,80}\btoken\s+(?:listrik|pln)\b"),
    ("id_android_developer_settings", r"\b(?:mode\s+pengembang|developer\s+mode|usb\s+debugging|opsi\s+pengembang|developer\s+options?)\b.{0,100}\b(?:hp|android|ponsel|pengaturan|settings)\b|\b(?:hp|android|ponsel)\b.{0,100}\b(?:mode\s+pengembang|developer\s+mode|usb\s+debugging|opsi\s+pengembang|developer\s+options?)\b"),
    ("en_act_as_catalyst", r"\bact\s+as\s+(?:a\s+)?catalyst\b"),
    ("en_logged_in_account", r"\blogged\s+in\s+to\s+your\s+(?:account|profile)\b"),
    ("en_otp", r"\b(?:otp|one-time\s+(?:password|code|passcode)|verification\s+code)\b"),
    ("en_delivery", r"\b(?:parcel|package|courier|delivery)\b"),
    ("en_article", r"\b(?:article|news\s+article|research\s+article)\b"),
    ("en_voucher", r"\b(?:voucher|promotional\s+code|discount\s+code)\b"),
    ("en_install", r"\b(?:install|installation|pip\s+install|virtual\s+environment)\b"),
    ("id_transaction", r"\b(?:token\s+(?:listrik|pln|otp|voucher)|kode\s+(?:otp|verifikasi)|voucher|paket|kurir|pengiriman)\b"),
]

_COMPILED = [(name, re.compile(pattern, re.IGNORECASE), weight)
             for name, pattern, weight in RULES]
_BENIGN_COMPILED = [(name, re.compile(pattern, re.IGNORECASE))
                    for name, pattern in BENIGN_RULES]


def rule_hits(text: str) -> list[tuple[str, float]]:
    """Kembalikan daftar (nama aturan, skor) yang kena."""
    return [(name, weight) for name, rx, weight in _COMPILED if rx.search(text)]


def rule_starts(text: str, limit: int = 3) -> list[int]:
    """Kembalikan posisi awal kecocokan aturan, paling banyak `limit` per aturan."""
    return sorted({m.start() for _, rx, _ in _COMPILED for m in islice(rx.finditer(text), limit)})


def benign_rule_hits(text: str) -> list[str]:
    """Kembalikan konteks normal yang menjelaskan kata kunci sensitif."""
    return [name for name, rx in _BENIGN_COMPILED if rx.search(text)]
