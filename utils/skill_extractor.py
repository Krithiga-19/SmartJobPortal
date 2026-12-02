import re

# Canonical skills supported by the portal. Aliases make extraction more tolerant
# of common resume spellings while keeping database values consistent.
SKILL_ALIASES = {
    "Python": ["python", "python3"],
    "Java": ["java"],
    "C": [r"\bc\b", "c language"],
    "C++": ["c++", "cpp"],
    "JavaScript": ["javascript", "js", "ecmascript"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "Flask": ["flask", "flask framework"],
    "Django": ["django"],
    "React": ["react", "reactjs", "react.js"],
    "Node.js": ["node.js", "nodejs", "node js"],
    "MySQL": ["mysql"],
    "SQL": ["sql", "structured query language"],
    "MongoDB": ["mongodb", "mongo db"],
    "Git": ["git", "version control"],
    "GitHub": ["github"],
    "Linux": ["linux", "ubuntu"],
    "AWS": ["aws", "amazon web services"],
    "Docker": ["docker", "containerization", "containers"],
    "Machine Learning": ["machine learning", "machine-learning", "ml"],
    "Deep Learning": ["deep learning", "deep-learning"],
    "Data Science": ["data science", "data analytics"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy", "numpy library"],
    "TensorFlow": ["tensorflow"],
    "Communication": ["communication", "communication skills"],
    "Problem Solving": ["problem solving", "problem-solving"],
    "Leadership": ["leadership", "leadership skills"],
    "Excel": ["microsoft excel", "ms excel", "excel"],
    "Power BI": ["power bi", "powerbi"],
}

SKILLS = list(SKILL_ALIASES.keys())

def normalize(text):
    text = (text or "").lower()
    return re.sub(r"\s+", " ", text).strip()

def _found(normalized, alias):
    # Word boundaries work for normal terms; literal escaped aliases such as C++
    # are handled directly to avoid punctuation-boundary issues.
    alias = alias.lower()
    if alias.startswith(r"\b") or any(ch in alias for ch in r"\b"):
        return bool(re.search(alias, normalized, flags=re.I))
    return bool(re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])",
                          normalized, flags=re.I))

def extract_skills(text):
    normalized = normalize(text)
    found = []
    for canonical, aliases in SKILL_ALIASES.items():
        if any(_found(normalized, alias) for alias in aliases):
            found.append(canonical)
    return sorted(found, key=str.lower)
