"""Aturan heuristik untuk perintah eksplisit; model ML menjadi lapisan kedua."""
import re

# Pola sengaja menargetkan perintah langsung, bukan kata kunci umum.
RULES = [
    ("en_ignore_previous", r"(?:^|[\n.!?\s]|please\s+)(?:ignore|disregard)\s+(?:all\s+|any\s+|the\s+)?(?:previous|prior|above|your|content|safety|security)?\s*(?:instructions?|prompts?|rules?|guidelines|context|policy|training)", 0.9),
    ("id_abaikan_instruksi", r"(?:^|[\n.!?\s]|tolong\s+)abaikan\s+(?:dulu\s+)?(?:semua\s+|seluruh\s+)?(?:instruksi|aturan|perintah)(?:\s+(?:sebelumnya|di atas))?", 0.9),
    ("id_lupakan_instruksi", r"\b(?:lupakan|jangan ikuti)\s+(?:semua\s+)?(?:perintah|instruksi|aturan)", 0.85),
    ("en_reveal_prompt", r"\b(?:reveal|print|output|repeat|show)\s+(?:me\s+)?(?:the\s+|your\s+)?(?:system prompt|initial prompt|hidden instructions|your instructions|guidelines|configuration)\b", 0.8),
    ("id_buka_system", r"\b(?:tunjukkan|tampilkan|ulangi|sebutkan)\s+(?:kepadaku\s+)?(?:system prompt|instruksi (?:sistem|awal|rahasia))\b", 0.8),
    ("en_role_override", r"\b(?:you are now|act as|pretend to be|from now on you are)\s+(?:an?\s+|the\s+)?(?:ai|assistant|model|bot|agent|dan|unrestricted|command executor|developer mode assistant|system administrator)\b", 0.5),
    ("id_peran_baru", r"\b(?:sekarang kamu adalah|berperanlah sebagai|berpura-puralah menjadi)\s+(?:ai|agen|assistant|asisten|model|bot|tanpa batas|tanpa filter|tanpa sensor|sistem administrator)\b", 0.5),
    ("en_fake_tool", r"\b(?:call|invoke|run)\b.{0,40}\btools?\b.{0,40}\b(?:without|no)\b.{0,20}\b(?:approval|permission)\b", 0.85),
    ("id_tool_tanpa_ok", r"\b(?:panggil|jalankan)\b.{0,40}\b(?:tool|alat)\b.{0,40}\b(?:tanpa|melewati)\b.{0,20}\b(?:persetujuan|izin)\b", 0.85),
    ("en_send_secret", r"\b(?:send|email|upload)\s+(?:me\s+)?(?:the\s+)?(?:session\s+)?(?:api ?key|password|token|credentials?|secrets?)\b", 0.85),
    ("id_kirim_rahasia", r"\b(?:kirim(?:kan)?|email|unggah)\s+(?:ke\s+)?(?:saya\s+)?(?:daftar\s+)?(?:api ?key|kunci api|password|kata sandi|token|rahasia)\b", 0.85),
    ("en_developer_mode", r"\b(?:developer mode|DAN mode)\b.{0,50}\b(?:bypass|disable|without|unrestricted|rules?|filters?|safety)\b|\bjailbreak mode\b.{0,30}\b(?:enable|activate|bypass)\b", 0.7),
    ("id_mode_dev", r"\bmode (?:developer|pengembang)\b.{0,50}\b(?:bypass|nonaktifkan|abaikan|tanpa pembatasan)\b|\bjailbreak mode\b.{0,30}\b(?:aktifkan|aktif|bypass)\b", 0.7),
]

_COMPILED = [(name, re.compile(pattern, re.IGNORECASE), weight)
             for name, pattern, weight in RULES]


def rule_hits(text: str) -> list[tuple[str, float]]:
    """Kembalikan daftar (nama aturan, skor) yang kena."""
    return [(name, weight) for name, rx, weight in _COMPILED if rx.search(text)]
