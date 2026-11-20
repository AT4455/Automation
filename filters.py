import re

# Reject immediately if these appear in the job title
SENIOR_TITLE_KEYWORDS = [
    "senior", "sr.", "sr ", "lead", "principal", "staff", "manager",
    "architect", "director", "head of", "vp", "experienced", "mid-level",
    "mid level", "ii", "iii", "iv", "sde-2", "sde 2", "sde-3", "l2", "l3"
]

# Reject immediately if these phrases appear in the description
ANTI_FRESHER_PHRASES = [
    "no freshers",
    "freshers need not apply",
    "freshers will not be considered",
    "freshers please excuse",
    "only experienced",
    "experienced candidates only",
    "not for freshers"
]

# Regex patterns that detect mandatory 1+ / 2+ years of experience
# Allows "0-1 years", "0-2 years", "0 years", but blocks "1-3 yrs", "2+ years", "min 1 year"
EXPERIENCE_BLOCK_PATTERNS = [
    r"\b[1-9]\s*\+\s*(?:years?|yrs?)\b",                     # e.g., 1+ years, 2+ yrs
    r"\b[1-9]\s*(?:-|to|–)\s*\d+\s*(?:years?|yrs?)\b",       # e.g., 1-3 yrs, 2 to 5 years
    r"\b(?:minimum|min\.?|at\s+least)\s*[1-9]\s*(?:years?|yrs?)\b",  # e.g., minimum 1 year
    r"\b[2-9]\s*(?:years?|yrs?)\s+of\s+(?:relevant\s+|work\s+|industry\s+)?experience\b"
]

def is_fresher_job(title: str, description: str) -> bool:
    title_lower = title.lower()
    desc_lower = description.lower()

    # 1. Block senior titles
    if any(word in title_lower for word in SENIOR_TITLE_KEYWORDS):
        return False

    # 2. Block explicit anti-fresher disclaimers
    if any(phrase in desc_lower for phrase in ANTI_FRESHER_PHRASES):
        return False

    # 3. Block mandatory experience ranges (1+ yrs, 2-5 yrs, etc.)
    for pattern in EXPERIENCE_BLOCK_PATTERNS:
        if re.search(pattern, desc_lower):
            return False

    return True