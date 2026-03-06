"""
Vocabulary system — HUGINN's own word database.

On first run, imports from Odysseus (placed pickups) and MIMIR (ESL core 2,400),
applies quality filters, and stores the result in huginn.db. After that, HUGINN
reads only from its own DB. Odysseus/MIMIR are never touched at runtime.
"""

import json
import logging
import re
import sqlite3
from pathlib import Path

logger = logging.getLogger("huginn.vocabulary")

# Source paths (only used during seed)
MIMIR_ROOT = Path(__file__).parent.parent.parent / "Mimir"
ESL_CORE_PATH = MIMIR_ROOT / "src" / "features" / "ai-authoring" / "constants" / "esl_core_2400.json"
ODYSSEUS_DB = Path(__file__).parent.parent.parent / "Odysseus" / "settings" / "database" / "odysseus.db"
MANGA_ID = "say-hello-to-black-jack"

# HUGINN's own DB
DB_PATH = Path(__file__).parent.parent / "data" / "huginn.db"

# Words not in ESL 2,400 or manga — HUGINN must teach these through conversation.
# source='basics' in the DB.
_BASICS_WORDS = [
    # Animals
    'butterfly', 'cow', 'deer', 'dolphin', 'elephant', 'frog', 'insect',
    'lion', 'monkey', 'penguin', 'rabbit', 'sheep', 'snake', 'spider',
    'tiger', 'whale',
    # Food & drink
    'apple', 'banana', 'butter', 'candy', 'cereal', 'chicken', 'chocolate',
    'cookie', 'dessert', 'honey', 'jam', 'juice', 'noodle', 'onion',
    'pasta', 'pepper', 'pie', 'pizza', 'potato', 'rice', 'salad', 'salt',
    'sandwich', 'snack', 'soup', 'steak', 'thirsty', 'toast', 'tomato',
    'yogurt',
    # Family
    'aunt', 'cousin', 'grandma', 'grandfather', 'grandmother', 'grandpa',
    'nephew', 'niece', 'stepfather', 'stepmother', 'twin', 'uncle',
    # Body
    'ankle', 'chin', 'elbow', 'forehead', 'hip', 'wrist',
    # Clothing
    'belt', 'collar', 'jeans', 'pants', 'shoes', 'shorts', 'sleeve',
    'sneaker', 'sock', 'underwear', 'zipper',
    # Colors
    'golden', 'grey', 'purple',
    # Home
    'balcony', 'basement', 'carpet', 'charger', 'drawer', 'fork', 'fridge',
    'garage', 'knife', 'microwave', 'outlet', 'oven', 'remote', 'shampoo',
    'shower', 'soap', 'toothbrush',
    # School
    'assignment', 'biology', 'chemistry', 'eraser', 'geography', 'math',
    'notebook', 'pencil', 'physics', 'quiz', 'ruler', 'semester', 'textbook',
    # Numbers & time
    'autumn', 'calendar', 'later', 'midnight', 'ninety', 'noon', 'seventy',
    'sixty', 'zero',
    # Technology & modern life
    'app', 'battery', 'bluetooth', 'delete', 'download', 'internet',
    'keyboard', 'laptop', 'notification', 'offline', 'password', 'printer',
    'settings', 'smartphone', 'tablet', 'upload', 'username', 'website',
    'wifi',
    # Emotions & personality
    'awkward', 'bored', 'confused', 'disappointed', 'excited', 'generous',
    'jealous', 'lazy', 'moody', 'shy', 'stressed', 'surprised',
    # Social & daily life
    'birthday', 'classmate', 'compliment', 'rumor', 'teammate', 'wedding',
    # Places & travel
    'airport', 'aquarium', 'bakery', 'castle', 'luggage', 'mall', 'parking',
    'passport', 'pharmacy', 'souvenir', 'stadium', 'subway', 'suitcase',
    'zoo',
    # Nature & weather
    'bush', 'cave', 'drought', 'earthquake', 'fog', 'frost', 'glacier',
    'jungle', 'lightning', 'petal', 'rainbow', 'thunder', 'valley',
    'volcano', 'waterfall',
    # Health (common, not clinical)
    'allergy', 'bandage', 'blister', 'bruise', 'cough', 'flu', 'headache',
    'itch', 'nausea', 'rash', 'scar', 'sneeze', 'stomachache', 'vitamin',
    # Sports & hobbies
    'baseball', 'basketball', 'camping', 'championship', 'chess', 'cooking',
    'fishing', 'gardening', 'golf', 'hiking', 'hobby', 'painting',
    'photography', 'puzzle', 'referee', 'skiing', 'soccer', 'trophy',
    'volleyball',
    # Work & money
    'bargain', 'promotion', 'purse', 'receipt', 'savings', 'unemployed',
    'wallet',
    # Grammar essentials
    'alright', 'an', 'its', 'ok', 'thanks', 'whoever',
]


# ── DB access ──────────────────────────────────────────────

def _get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    _ensure_tables(conn)
    return conn


def _ensure_tables(conn: sqlite3.Connection):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS vocabulary (
            word TEXT PRIMARY KEY,
            mongolian TEXT,
            category TEXT,
            source TEXT NOT NULL,
            page_number INTEGER,
            chapter_number INTEGER
        );
    """)
    conn.commit()


def is_seeded() -> bool:
    """Check if vocabulary has been imported."""
    conn = _get_db()
    count = conn.execute("SELECT COUNT(*) FROM vocabulary").fetchone()[0]
    conn.close()
    return count > 0


# ── Seed (one-time import from Odysseus + MIMIR) ──────────

# Words that look like inflections but are distinct or useful standalone
_PROTECT = {
    "affection", "bother", "building", "early", "evening",
    "feeling", "feelings", "flower", "forest", "former", "hardly",
    "lately", "likely", "liver", "meeting", "mention", "mentioned", "news",
    "offer", "offering", "opening", "shoulder", "sweater", "biting",
    # Agent nouns (-er that aren't comparative)
    "driver", "killer", "locker", "outsider", "owner", "reader", "recorder",
    "speaker", "stranger", "stretcher", "teacher", "worker", "observer",
    "murderer", "hanger", "jumper", "ticker", "runner", "beggar", "sitter",
    # Derived nouns
    "agreement", "argument", "commitment", "communication", "concentration",
    "darkness", "decision", "desperation", "direction", "discrimination",
    "illness", "injection", "investigation", "movement", "treatment",
    "reduction", "sadness", "sickness", "weakness", "helplessness",
    # Comparative/superlative
    "higher", "lower", "longer", "closer", "smaller", "stronger",
    "darker", "weaker",
    # Gerund nouns
    "beginning", "breathing", "greeting", "warning", "blessing", "wedding",
}

_VALID_SHORT = {
    'am', 'an', 'as', 'at', 'be', 'by', 'do', 'go', 'he', 'if', 'in', 'is',
    'it', 'me', 'my', 'no', 'of', 'on', 'or', 'so', 'to', 'up', 'us', 'we',
    'hi', 'ok', 'oh', 'ah',
}

_BAD_CATEGORIES = {
    'PHYSICS', 'ATMOSPHERE', 'ATMOSPHERE_CONCEPT', 'PHYSICS_CONCEPT',
    'INTERJECTION_EXPRESSION', 'DIALOGUE', 'PLACE',
}

# Specialized medical/clinical jargon — no value for a language learner
_MEDICAL_JARGON = {
    'bloodwork', 'c-section', 'catheter', 'forceps', 'gurney', 'hemorrhage',
    'incision', 'intubation', 'membrane', 'metastasized', 'oncologist',
    'outpatient', 'pancreas', 'paramedic', 'pediatric', 'pediatrician',
    'relapse', 'remission', 'respiration', 'resuscitate', 'scalpel',
    'stethoscope', 'suture', 'syndrome', 'syringe', 'tumor', 'urine',
    'ventilator', 'pancreatic', 'fibrillation', 'hemoglobin',
    'integrative', 'internists', 'commencement', 'restitution',
}

# Hyphenated compounds/phrases that aren't single teachable words
_BAD_COMPOUNDS = {
    'hydro-thorax', 'late-stage', 'metasta-sized', 'mouth-to-mouth',
    'self-blaming', 'self-loathing', 'self-pay',
    'matter-of-fact', 'state-of-the-art', 'scot-free',
    'twenty-six',  # only manga number compound; ESL ones are fine
    'extra',  # not useful as standalone vocab
}


def _find_inflection_base(word: str, word_set: set[str]) -> str | None:
    """If word is an inflected form and its base exists in word_set, return the base."""
    for suffix, replacements in [
        ('ies', ['y']), ('ied', ['y']), ('ying', ['y', 'ie']),
        ('ving', ['ve']), ('ting', ['t', 'te']), ('ning', ['n']),
        ('ping', ['p']), ('bing', ['b']), ('ging', ['g', 'ge']),
        ('ding', ['d', 'de']), ('ming', ['m', 'me']),
        ('sing', ['s', 'se']), ('ring', ['r', 're']),
        ('ling', ['l', 'le']), ('king', ['k', 'ke']),
        ('zing', ['z', 'ze']), ('ing', ['', 'e']),
        ('ful', ['']), ('less', ['']),
        ('ly', ['', 'e']), ('ally', ['al']), ('ily', ['y']),
        ('ed', ['', 'e']), ('er', ['', 'e']),
        ('est', ['', 'e']), ('es', ['', 'e']), ('s', ['']),
    ]:
        if word.endswith(suffix) and len(word) > len(suffix) + 2:
            stem = word[:-len(suffix)]
            for rep in replacements:
                candidate = stem + rep
                if candidate in word_set and candidate != word:
                    return candidate

    # Doubled-consonant inflections: running→run, committed→commit, sitting→sit
    for suffix in ('ing', 'ed', 'er'):
        if word.endswith(suffix) and len(word) > len(suffix) + 3:
            stem = word[:-len(suffix)]
            # If stem ends with doubled consonant, try undoubling
            if len(stem) >= 2 and stem[-1] == stem[-2] and stem[-1].isalpha():
                candidate = stem[:-1]
                if candidate in word_set and candidate != word:
                    return candidate

    return None


def _should_remove(word: str, category: str, all_words: set[str]) -> str | None:
    """Return removal reason, or None if word should be kept."""
    # Contractions
    if "'" in word or "\u2019" in word:
        return "contraction"

    # Special characters
    if re.search(r'[^a-z\-]', word):
        return "junk"

    # Too short
    if len(word) <= 2 and word not in _VALID_SHORT:
        return "junk"

    # Non-useful categories
    if category in _BAD_CATEGORIES:
        return "bad_category"

    # Specialized medical jargon
    if word in _MEDICAL_JARGON:
        return "medical_jargon"

    # Hyphenated compounds/phrases
    if word in _BAD_COMPOUNDS:
        return "bad_compound"

    # Redundant inflections (unless protected)
    if word not in _PROTECT:
        base = _find_inflection_base(word, all_words)
        if base:
            return f"inflection_of:{base}"

    return None


def seed_vocabulary(force: bool = False):
    """
    One-time import: read Odysseus pickups + ESL core, filter, write to huginn.db.
    Safe to call multiple times — skips if already seeded unless force=True.
    """
    if not force and is_seeded():
        logger.info("Vocabulary already seeded, skipping")
        return

    # ── 1. Load ESL core 2,400 ──
    esl_words: list[str] = []
    if ESL_CORE_PATH.exists():
        with open(ESL_CORE_PATH, encoding="utf-8") as f:
            data = json.load(f)
        esl_words = [w.lower() for w in data.get("core_2400", [])]
        logger.info(f"Read {len(esl_words)} ESL core words from MIMIR")
    else:
        logger.warning(f"ESL core list not found: {ESL_CORE_PATH}")

    # ── 2. Load placed pickups from Odysseus ──
    pickup_rows: list[dict] = []
    if ODYSSEUS_DB.exists():
        conn = sqlite3.connect(f"file:{ODYSSEUS_DB}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            WITH pickup_data AS (
                SELECT
                    je.id as event_id,
                    REPLACE(REPLACE(je.concept_ids_json, '["', ''), '"]', '') as concept_id,
                    je.page_id
                FROM journey_event je
                WHERE je.manga_id = ? AND je.event_type = 'pickup'
            )
            SELECT
                pd.concept_id,
                ci.canonical_english,
                ci.mongolian,
                ci.category,
                pi.page_number,
                pi.chapter_number
            FROM pickup_data pd
            LEFT JOIN concept_index ci
                ON ci.concept_id = pd.concept_id AND ci.manga_id = ?
            LEFT JOIN page_index pi
                ON pi.page_id = pd.page_id AND pi.manga_id = ?
            ORDER BY pi.page_number, pd.event_id
        """, (MANGA_ID, MANGA_ID, MANGA_ID)).fetchall()
        conn.close()

        seen = set()
        for r in rows:
            english = (r["canonical_english"] or r["concept_id"]).lower()
            if " " in english or english in seen:
                continue
            seen.add(english)
            pickup_rows.append({
                "word": english,
                "mongolian": r["mongolian"] or "",
                "category": r["category"] or "",
                "page_number": r["page_number"] or 0,
                "chapter_number": r["chapter_number"] or 0,
            })
        logger.info(f"Read {len(pickup_rows)} unique single-word pickups from Odysseus")
    else:
        logger.warning(f"Odysseus DB not found: {ODYSSEUS_DB}")

    # ── 3. Build combined word set for inflection detection ──
    all_words = set(esl_words) | {p["word"] for p in pickup_rows}

    # ── 4. Filter pickups ──
    kept_pickups = []
    removed = 0
    for p in pickup_rows:
        reason = _should_remove(p["word"], p["category"], all_words)
        if reason:
            removed += 1
        else:
            kept_pickups.append(p)

    logger.info(f"Filtered pickups: {len(kept_pickups)} kept, {removed} removed")

    # ── 5. Write to huginn.db ──
    conn = _get_db()
    conn.execute("DELETE FROM vocabulary")

    # ESL core words (no mongolian/page info — they're foundation words)
    # Apply same junk/compound filters to ESL words too
    esl_exclude = _MEDICAL_JARGON | _BAD_COMPOUNDS
    filtered_esl = [w for w in esl_words if w not in esl_exclude]
    conn.executemany(
        "INSERT OR IGNORE INTO vocabulary (word, source) VALUES (?, 'esl')",
        [(w, ) for w in filtered_esl],
    )

    # Filtered manga pickups (with mongolian + page order)
    conn.executemany(
        """INSERT OR REPLACE INTO vocabulary
           (word, mongolian, category, source, page_number, chapter_number)
           VALUES (?, ?, ?, 'manga', ?, ?)""",
        [(p["word"], p["mongolian"], p["category"], p["page_number"], p["chapter_number"])
         for p in kept_pickups],
    )

    # Basics — words not in ESL or manga that HUGINN must teach
    conn.executemany(
        "INSERT OR IGNORE INTO vocabulary (word, source) VALUES (?, 'basics')",
        [(w.lower(), ) for w in _BASICS_WORDS],
    )

    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM vocabulary").fetchone()[0]
    esl_count = conn.execute("SELECT COUNT(*) FROM vocabulary WHERE source = 'esl'").fetchone()[0]
    manga_count = conn.execute("SELECT COUNT(*) FROM vocabulary WHERE source = 'manga'").fetchone()[0]
    basics_count = conn.execute("SELECT COUNT(*) FROM vocabulary WHERE source = 'basics'").fetchone()[0]
    conn.close()

    logger.info(f"Vocabulary seeded: {total} total ({esl_count} ESL, {manga_count} manga, {basics_count} basics)")


# ── Read API (always from huginn.db) ──────────────────────

def get_known_words(up_to_page: int | None = None) -> list[str]:
    """
    Get all English words the student should know.
    ESL + basics always included. Manga words can be limited by page.
    """
    conn = _get_db()
    if up_to_page is None:
        rows = conn.execute("SELECT word FROM vocabulary").fetchall()
    else:
        rows = conn.execute(
            """SELECT word FROM vocabulary
               WHERE source IN ('esl', 'basics')
                  OR (source = 'manga' AND page_number <= ?)""",
            (up_to_page,),
        ).fetchall()
    conn.close()
    return sorted(r["word"] for r in rows)


def get_target_words(active_words: set[str] | None = None, count: int = 5) -> list[str]:
    """
    Pick target words the student hasn't produced yet.
    Priority: basics (HUGINN must teach) > esl-only > manga (already encountered).
    """
    conn = _get_db()
    rows = conn.execute(
        """SELECT word, source FROM vocabulary
           ORDER BY
               CASE source
                   WHEN 'basics' THEN 0
                   WHEN 'esl' THEN 1
                   WHEN 'manga' THEN 2
               END,
               page_number NULLS LAST"""
    ).fetchall()
    conn.close()

    active = active_words or set()
    candidates = [r["word"] for r in rows if r["word"] not in active]

    return candidates[:count]


def get_mongolian_translation(english: str) -> str | None:
    """Look up Mongolian translation from HUGINN's vocabulary."""
    conn = _get_db()
    row = conn.execute(
        "SELECT mongolian FROM vocabulary WHERE word = ? AND mongolian IS NOT NULL AND mongolian != ''",
        (english.lower(),),
    ).fetchone()
    conn.close()
    return row["mongolian"] if row else None


def get_vocab_summary() -> dict:
    """Quick stats about the vocabulary table."""
    conn = _get_db()
    total = conn.execute("SELECT COUNT(*) FROM vocabulary").fetchone()[0]
    esl = conn.execute("SELECT COUNT(*) FROM vocabulary WHERE source = 'esl'").fetchone()[0]
    manga = conn.execute("SELECT COUNT(*) FROM vocabulary WHERE source = 'manga'").fetchone()[0]
    basics = conn.execute("SELECT COUNT(*) FROM vocabulary WHERE source = 'basics'").fetchone()[0]
    with_mn = conn.execute(
        "SELECT COUNT(*) FROM vocabulary WHERE mongolian IS NOT NULL AND mongolian != ''"
    ).fetchone()[0]
    conn.close()
    return {"total": total, "esl": esl, "manga": manga, "basics": basics, "with_mongolian": with_mn}
