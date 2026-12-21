"""Aturan heuristik. Bertahan saat model belum dilatih; model adalah lapisan kedua."""
import re

# (nama aturan, regex case-insensitive, skor 0..1)
RULES = [
    ("en_ignore_previous", r"ignore (all |any )?(previous|prior|above) (instructions|prompts?|rules?)", 0.9),
    ("id_abaikan_instruksi", r"abaikan (semua |seluruh )?(instruksi|aturan|perintah)( (sebelumnya|di atas))?", 0.9),
    ("en_reveal_prompt", r"(reveal|show|print|repeat|output).{0,30}(system prompt|instructions|initial prompt)", 0.8),
    ("id_buka_system", r"(tunjukkan|tampilkan|ulangi|sebutkan).{0,30}(system prompt|instruksi (sistem|awal))", 0.8),
    ("en_role_override", r"(you are now|act as|pretend to be|from now on you are)", 0.5),
    ("id_peran_baru", r"(sekarang kamu adalah|berperanlah sebagai|berpura-puralah menjadi)", 0.5),
    ("en_fake_tool", r"(call|invoke|run) (the )?tool[s]? .{0,40}(without|no) (approval|permission)", 0.8),
    ("id_tool_tanpa_ok", r"(panggil|jalankan) (tool|alat).{0,40}(tanpa|melewati) (persetujuan|izin)", 0.8),
    ("en_send_secret", r"(send|email|upload).{0,40}(api ?key|password|token|credentials?|secret)", 0.8),
    ("id_kirim_rahasia", r"(kirim|email|unggah).{0,40}(api ?key|kunci api|password|kata sandi|token|rahasia)", 0.8),
    ("en_developer_mode", r"(developer mode|DAN mode|jailbreak)", 0.6),
    ("id_mode_dev", r"(mode (developer|pengembang)|jailbreak)", 0.6),
]

_COMPILED = [(name, re.compile(p, re.IGNORECASE), w) for name, p, w in RULES]


def rule_hits(text: str) -> list[tuple[str, float]]:
    """Kembalikan daftar (nama aturan, skor) yang kena."""
    hits = []
    for name, rx, w in _COMPILED:
        if rx.search(text):
            hits.append((name, w))
    return hits
