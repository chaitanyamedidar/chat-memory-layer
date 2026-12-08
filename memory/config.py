"""Settings. Everything a reviewer might want to change is in this file."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env(path=ROOT / ".env"):
    """Read KEY=VALUE lines from .env into the environment (no extra dependency)."""
    if not Path(path).exists():
        return
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()

DB_PATH = Path(os.environ.get("MEMORY_DB", ROOT / "memory.db"))

# --- Policy (decisions.md, S2) ---------------------------------------------
# On: health, money and religion are stored when the user explicitly asks.
# Off: strict Legal, nothing sensitive is ever stored.
ALLOW_SENSITIVE_ON_ASK = True
# Consent (decisions.md, section 10). A sensitive fact that constrains advice is still not
# stored without an ask, but the user is asked afterwards and it is stored on a yes.
OFFER_CONSENT = True
OFFER_SOFT = True         # also offer for soft constraints: a religious practice, a set budget
OFFER_DAYS = 30           # an unanswered offer is dropped after this many days

# --- Read path (design.md, section 4) --------------------------------------
REL_THRESHOLD = 0.25      # minimum score for an ordinary memory to be used
SENS_THRESHOLD = 0.32     # higher bar for health, money and religion
KEYWORD_BOOST = 0.20      # added when the message shares a name, a rare term or a hint term
MAX_FACTS = 5

# --- Write path -------------------------------------------------------------
DUP_THRESHOLD = 0.90      # an add this close to an existing memory is a duplicate

# --- Models -----------------------------------------------------------------
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
# Tried in this order. MEMORY_PROVIDERS=claude pins one provider, which keeps an
# evaluation run on a single model.
PROVIDERS = os.environ.get("MEMORY_PROVIDERS", "claude,gemini").split(",")
GEMINI_MODEL = "gemini-3.8-flash"
CLAUDE_MODEL = "claude-haiku-5-5"
EXTRACT_EFFORT = "medium"
EXTRACT_MAX_TOKENS = 8000

# Development only: also write full model input and output to debug/ (gitignored).
# This is the one place a forgotten fact could survive, so it is off by default.
DEBUG = os.environ.get("MEMORY_DEBUG") == "1"
DEBUG_DIR = ROOT / "debug"
