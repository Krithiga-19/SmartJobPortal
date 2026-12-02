import re

# Common aliases used for both skill and education matching.
SYNONYMS = {
    "js": "javascript",
    "reactjs": "react",
    "react.js": "react",
    "nodejs": "node.js",
    "node js": "node.js",
    "cpp": "c++",
    "ml": "machine learning",
    "powerbi": "power bi",
    "aws cloud": "aws",
    "amazon web services": "aws",
}

DEGREE_ALIASES = {
    "btech": "b.tech",
    "b tech": "b.tech",
    "b.e": "b.e",
    "be": "b.e",
    "bachelor of engineering": "b.e",
    "bachelor of technology": "b.tech",
    "mtech": "m.tech",
    "m tech": "m.tech",
    "master of technology": "m.tech",
    "me": "m.e",
    "m.e": "m.e",
    "master of engineering": "m.e",
    "mca": "mca",
    "master of computer applications": "mca",
    "bca": "bca",
    "master": "master",
    "bachelor": "bachelor",
}

def normalize_skill(skill):
    value = re.sub(r"\s+", " ", (skill or "").strip().lower())
    return SYNONYMS.get(value, value)

def _normalize_education(text):
    value = re.sub(r"[^a-z0-9.+/# -]", " ", (text or "").lower())
    value = re.sub(r"\s+", " ", value).strip()
    # Replace longer phrases first.
    for alias, canonical in sorted(DEGREE_ALIASES.items(), key=lambda x: -len(x[0])):
        value = re.sub(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", canonical, value)
    return value

def calculate_education_match(candidate_education, required_education):
    """Return an education match percentage from 0 to 100.

    A blank job requirement means education is not used for scoring.
    Degree-level matches (e.g. M.Tech against an M.Tech requirement) are
    considered strong evidence. Otherwise, meaningful education keywords are
    compared.
    """
    required = _normalize_education(required_education)
    candidate = _normalize_education(candidate_education)

    if not required:
        return 100
    if not candidate:
        return 0

    # Recognize degree tokens and support alternatives such as:
    # "B.Tech / B.E / M.Tech / MCA".
    degrees = ["b.tech", "b.e", "m.tech", "m.e", "mca", "bca", "master", "bachelor"]
    required_degrees = {d for d in degrees if re.search(r"(?<!\w)" + re.escape(d) + r"(?!\w)", required)}
    candidate_degrees = {d for d in degrees if re.search(r"(?<!\w)" + re.escape(d) + r"(?!\w)", candidate)}

    if required_degrees and candidate_degrees & required_degrees:
        return 100

    # If no degree is shared, compare meaningful subject/education words.
    stop = {"and", "or", "in", "of", "the", "with", "a", "an", "degree", "graduate", "graduation"}
    req_words = {w for w in re.findall(r"[a-z][a-z0-9.+-]*", required) if w not in stop and len(w) > 2}
    cand_words = {w for w in re.findall(r"[a-z][a-z0-9.+-]*", candidate) if w not in stop and len(w) > 2}
    overlap = req_words & cand_words
    if not req_words:
        return 100
    return round((len(overlap) / len(req_words)) * 100)

def calculate_match(candidate_skills, required_skills,
                    candidate_education="", required_education="",
                    skill_weight=0.70, education_weight=0.30):
    """Calculate a weighted job match using skills (70%) and education (30%).

    Returns:
        score, matched_skills, missing_skills, skill_score, education_score
    """
    candidate = {normalize_skill(s) for s in candidate_skills if normalize_skill(s)}
    required = {normalize_skill(s) for s in required_skills if normalize_skill(s)}

    if required:
        matched_keys = candidate & required
        missing_keys = required - candidate
        candidate_lookup = {normalize_skill(s): s for s in candidate_skills}
        required_lookup = {normalize_skill(s): s for s in required_skills}
        matched = sorted(
            [candidate_lookup.get(k, k.title()) for k in matched_keys],
            key=str.lower
        )
        missing = sorted(
            [required_lookup.get(k, k.title()) for k in missing_keys],
            key=str.lower
        )
        skill_score = round((len(matched_keys) / len(required)) * 100)
    else:
        matched, missing, skill_score = [], [], 100

    education_required = bool((required_education or "").strip())
    education_score = calculate_education_match(candidate_education, required_education)

    # If a job has no education requirement, don't penalize it.
    if not education_required:
        score = skill_score
    else:
        score = round((skill_weight * skill_score) + (education_weight * education_score))

    return score, matched, missing, skill_score, education_score
