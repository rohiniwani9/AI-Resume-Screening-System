"""
Resume Analyzer — Pure Python NLP
Techniques: NLTK, rapidfuzz, regex, manual TF-IDF cosine similarity
"""

import re
import math
from collections import Counter

import nltk
from rapidfuzz import fuzz

# ── NLTK data (local check first) ────────────────────────────────────────────
for _pkg in ["stopwords", "punkt", "punkt_tab"]:
    try:
        nltk.data.find(f"tokenizers/{_pkg}" if "punkt" in _pkg else f"corpora/{_pkg}")
    except LookupError:
        nltk.download(_pkg, quiet=True)

from nltk.corpus import stopwords as _sw
STOP_WORDS = set(_sw.words("english"))


# ════════════════════════════════════════════════════════════════════════════
#  SKILL SYNONYMS
# ════════════════════════════════════════════════════════════════════════════
SKILL_SYNONYMS: dict[str, list[str]] = {
    "python":           ["python", "python3", "py"],
    "javascript":       ["javascript", "js", "java script", "es6"],
    "typescript":       ["typescript", "ts"],
    "java":             ["java", "core java", "java se", "java ee"],
    "c++":              ["c++", "cpp", "c plus plus"],
    "c#":               ["c#", "csharp", ".net", "dotnet"],
    "react":            ["react", "reactjs", "react.js"],
    "angular":          ["angular", "angularjs"],
    "vue":              ["vue", "vuejs", "vue.js"],
    "node":             ["node", "nodejs", "node.js"],
    "django":           ["django", "django rest", "drf"],
    "flask":            ["flask"],
    "fastapi":          ["fastapi", "fast api"],
    "spring":           ["spring", "spring boot", "springboot"],
    "mysql":            ["mysql", "my sql"],
    "postgresql":       ["postgresql", "postgres", "psql"],
    "mongodb":          ["mongodb", "mongo"],
    "redis":            ["redis"],
    "sql":              ["sql", "pl/sql", "t-sql"],
    "docker":           ["docker", "dockerfile", "containerization"],
    "kubernetes":       ["kubernetes", "k8s"],
    "aws":              ["aws", "amazon web services"],
    "azure":            ["azure", "microsoft azure"],
    "gcp":              ["gcp", "google cloud"],
    "git":              ["git", "github", "gitlab", "bitbucket", "version control"],
    "linux":            ["linux", "unix", "ubuntu", "centos"],
    "rest api":         ["rest", "rest api", "restful", "rest apis"],
    "graphql":          ["graphql"],
    "machine learning": ["ml", "machine learning"],
    "deep learning":    ["dl", "deep learning"],
    "nlp":              ["nlp", "natural language processing"],
    "tensorflow":       ["tensorflow", "tf"],
    "pytorch":          ["pytorch", "torch"],
    "pandas":           ["pandas"],
    "numpy":            ["numpy"],
    "html":             ["html", "html5"],
    "css":              ["css", "css3", "sass", "scss"],
    "php":              ["php"],
    "ruby":             ["ruby", "rails", "ruby on rails"],
    "go":               ["golang", "go"],
    "flutter":          ["flutter", "dart"],
    "react native":     ["react native", "react-native"],
    "power bi":         ["power bi", "powerbi"],
    "tableau":          ["tableau"],
    "excel":            ["excel", "ms excel", "spreadsheet"],
    "agile":            ["agile", "scrum", "kanban"],
    "jenkins":          ["jenkins", "ci/cd", "cicd", "devops"],
    "testing":          ["testing", "unit testing", "pytest", "junit", "selenium", "qa"],
}

ALIAS_TO_CANONICAL: dict[str, str] = {}
for _canonical, _aliases in SKILL_SYNONYMS.items():
    for _alias in _aliases:
        ALIAS_TO_CANONICAL[_alias.lower()] = _canonical


def get_canonical(skill: str) -> str:
    return ALIAS_TO_CANONICAL.get(skill.lower().strip(), skill.lower().strip())


# ════════════════════════════════════════════════════════════════════════════
#  1. NAME EXTRACTION
# ════════════════════════════════════════════════════════════════════════════

_NOT_NAME_WORDS = {
    "resume", "curriculum", "vitae", "cv", "objective", "summary", "profile",
    "education", "experience", "skills", "projects", "contact", "email",
    "phone", "address", "linkedin", "github", "references", "declaration",
    "career", "personal", "details", "information", "about", "your", "my",
    "the", "page", "portfolio",
}

_JOB_TITLE_WORDS = {
    "developer", "engineer", "analyst", "manager", "designer", "architect",
    "consultant", "specialist", "lead", "senior", "junior", "intern",
    "officer", "director", "head", "associate", "coordinator", "programmer",
    "scientist", "administrator", "technician", "executive", "fresher",
}

def extract_email(text: str) -> str:
    m = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
    return m.group(0).lower() if m else "Not found"


def extract_name(text: str) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()][:20]

    for line in lines:
        # Skip lines with special chars, digits, emails, URLs
        if re.search(r"[@:\d/\\|#]", line):
            continue
        # Skip "Name - Job Title" patterns (dash surrounded by spaces)
        if " - " in line or " | " in line:
            continue
        if len(line) < 3 or len(line) > 50:
            continue
        words = line.split()
        if not (1 < len(words) <= 5):
            continue
        # All alpha words start with uppercase
        alpha_words = [w for w in words if w.isalpha()]
        if not alpha_words:
            continue
        if not all(w[0].isupper() for w in alpha_words):
            continue
        # Not a section header or job title
        lower_words = {w.lower() for w in words}
        if lower_words & _NOT_NAME_WORDS:
            continue
        if lower_words & _JOB_TITLE_WORDS:
            continue
        return line

    # Fallback: "Name: John Doe" pattern
    m = re.search(r"(?:name|candidate)[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)", text[:800])
    if m:
        return m.group(1).strip()

    return "Unknown Candidate"


# ════════════════════════════════════════════════════════════════════════════
#  2. LOCATION EXTRACTION
# ════════════════════════════════════════════════════════════════════════════

_INDIAN_CITIES = {
    "mumbai", "delhi", "bangalore", "bengaluru", "hyderabad", "chennai",
    "kolkata", "pune", "ahmedabad", "jaipur", "surat", "lucknow", "kanpur",
    "nagpur", "indore", "bhopal", "visakhapatnam", "patchim", "patna",
    "vadodara", "ghaziabad", "ludhiana", "agra", "nashik", "faridabad",
    "meerut", "rajkot", "kalyan", "noida", "gurugram", "gurgaon", "chandigarh",
    "coimbatore", "kochi", "cochin", "trivandrum", "thiruvananthapuram",
    "mysore", "mysuru", "bhubaneswar", "dehradun", "raipur", "amritsar",
}

def extract_location(text: str) -> str:
    # Explicit label patterns
    for pat in [
        r"(?:location|city|address|based\s+(?:in|at))[:\s]+([A-Za-z\s,]+?)(?:\n|$|\||•)",
        r"([A-Z][a-z]+(?:,\s*[A-Z][a-z]+){1,2})(?:\s*[-|•]\s*|\s*\n)",
    ]:
        m = re.search(pat, text[:1500], re.I)
        if m:
            loc = m.group(1).strip().strip(",")
            if 3 < len(loc) < 60:
                return loc

    # Scan first 800 chars for known city names
    head = text[:800].lower()
    for city in _INDIAN_CITIES:
        if city in head:
            # Try to get "City, State" form
            m = re.search(
                rf"\b{re.escape(city)}\b[\s,]*([A-Z][a-z]{{2,15}})?",
                text[:800], re.I
            )
            if m:
                state = m.group(1)
                return f"{city.title()}, {state}" if state else city.title()

    return "Not specified"


# ════════════════════════════════════════════════════════════════════════════
#  3. CERTIFICATION EXTRACTION
# ════════════════════════════════════════════════════════════════════════════

_CERT_PATTERNS = [
    re.compile(r"\b(aws\s+certified[\w\s]*?)(?=\n|,|\.|;|$)", re.I),
    re.compile(r"\b(google\s+(?:cloud\s+)?certified[\w\s]*?)(?=\n|,|\.|;|$)", re.I),
    re.compile(r"\b(microsoft\s+certified[\w\s]*?)(?=\n|,|\.|;|$)", re.I),
    re.compile(r"\b(azure\s+(?:certified|fundamentals|developer|administrator)[\w\s]*?)(?=\n|,|\.|;|$)", re.I),
    re.compile(r"\b(pmp)\b", re.I),
    re.compile(r"\b(cissp)\b", re.I),
    re.compile(r"\b(ceh)\b", re.I),
    re.compile(r"\b(comptia[\w\+\s]*?)(?=\n|,|\.|;|$)", re.I),
    re.compile(r"\b(oracle\s+certified[\w\s]*?)(?=\n|,|\.|;|$)", re.I),
    re.compile(r"\b(red\s*hat\s+certified[\w\s]*?)(?=\n|,|\.|;|$)", re.I),
    re.compile(r"\b(certified\s+(?:data|cloud|scrum|kubernetes|docker)[\w\s]*?)(?=\n|,|\.|;|$)", re.I),
    re.compile(r"\b(professional\s+scrum\s+master|psm)\b", re.I),
    re.compile(r"\b(tensorflow\s+developer\s+certificate)\b", re.I),
    re.compile(r"\b(cpa|cfa|frm|six\s+sigma[\w\s]*?)\b", re.I),
]

def extract_certifications(text: str) -> list[str]:
    found = []
    seen = set()
    for pat in _CERT_PATTERNS:
        for m in pat.finditer(text):
            cert = m.group(1).strip().title()
            key = cert.lower()
            if key not in seen and len(cert) > 2:
                seen.add(key)
                found.append(cert)
    return found[:6]  # cap at 6


# ════════════════════════════════════════════════════════════════════════════
#  4. EDUCATION EXTRACTION
# ════════════════════════════════════════════════════════════════════════════

_DEGREE_PATTERNS: list[tuple[re.Pattern, int, str]] = [
    (re.compile(r"\b(ph\.?d|doctorate|d\.phil)\b",           re.I), 10, "PhD / Doctorate"),
    (re.compile(r"\b(m\.?tech|m\.?e\.?|master|m\.?s\.?)\b", re.I),  9, "Master's Degree"),
    (re.compile(r"\b(mca|m\.?c\.?a)\b",                      re.I),  8, "MCA"),
    (re.compile(r"\b(mba|m\.?b\.?a)\b",                      re.I),  8, "MBA"),
    (re.compile(r"\b(b\.?tech|b\.?e\.?|b\.?eng)\b",          re.I),  7, "B.Tech / B.E"),
    (re.compile(r"\b(bca|b\.?c\.?a)\b",                      re.I),  6, "BCA"),
    (re.compile(r"\b(b\.?sc|bachelor|b\.?s\.?)\b",           re.I),  6, "Bachelor's Degree"),
    (re.compile(r"\b(diploma|polytechnic)\b",                 re.I),  4, "Diploma"),
    (re.compile(r"\b(12th|hsc|higher\s+secondary|intermediate)\b", re.I), 2, "12th / HSC"),
]

def extract_education(text: str) -> tuple[int, str]:
    for pattern, score, label in _DEGREE_PATTERNS:
        if pattern.search(text):
            return score, label
    return 1, "Not specified"


# ════════════════════════════════════════════════════════════════════════════
#  5. SKILL MATCHING
# ════════════════════════════════════════════════════════════════════════════

def parse_required_skills(skills_str: str) -> list[str]:
    parts = re.split(r"[,\n;|]+", skills_str)
    return [p.strip() for p in parts if p.strip()]


def skill_found_in_text(
    skill: str, resume_lower: str, resume_tokens: set[str], threshold: int = 82
) -> bool:
    canonical = get_canonical(skill)
    aliases = SKILL_SYNONYMS.get(canonical, [canonical, skill.lower()])

    for alias in aliases:
        if alias in resume_lower:
            return True
        if len(alias.split()) > 1:
            if fuzz.partial_ratio(alias, resume_lower) >= threshold:
                return True
        else:
            alen = len(alias)
            lo, hi = max(1, int(alen * 0.6)), int(alen * 1.4)
            for token in resume_tokens:
                if lo <= len(token) <= hi and fuzz.ratio(alias, token) >= threshold:
                    return True
    return False


def match_skills(required: list[str], resume_text: str) -> tuple[list[str], list[str]]:
    resume_lower = resume_text.lower()
    resume_tokens = set(re.findall(r"[a-z][a-z+#.]{0,}", resume_lower))
    matched, missing = [], []
    for skill in required:
        (matched if skill_found_in_text(skill, resume_lower, resume_tokens) else missing).append(skill)
    return matched, missing


# ════════════════════════════════════════════════════════════════════════════
#  6. TF-IDF COSINE SIMILARITY
# ════════════════════════════════════════════════════════════════════════════

def _tokenize_for_tfidf(text: str) -> list[str]:
    tokens = re.findall(r"\b[a-z][a-z+#.]{1,}\b", text.lower())
    return [t for t in tokens if t not in STOP_WORDS and len(t) > 1]


def _compute_tfidf(docs: list[list[str]]) -> list[dict[str, float]]:
    N = len(docs)
    df: Counter = Counter()
    for doc in docs:
        df.update(set(doc))
    result = []
    for doc in docs:
        tf = Counter(doc)
        total = max(len(doc), 1)
        vec: dict[str, float] = {}
        for term, count in tf.items():
            vec[term] = (count / total) * (math.log((N + 1) / (df[term] + 1)) + 1)
        result.append(vec)
    return result


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    common = set(a) & set(b)
    if not common:
        return 0.0
    dot = sum(a[k] * b[k] for k in common)
    mag_a = math.sqrt(sum(v * v for v in a.values()))
    mag_b = math.sqrt(sum(v * v for v in b.values()))
    return 0.0 if mag_a == 0 or mag_b == 0 else dot / (mag_a * mag_b)


def compute_similarity(resume_text: str, job_description: str) -> float:
    t1 = _tokenize_for_tfidf(resume_text[:3000])
    t2 = _tokenize_for_tfidf(job_description[:3000])
    if not t1 or not t2:
        return 0.0
    vecs = _compute_tfidf([t1, t2])
    return round(_cosine(vecs[0], vecs[1]), 4)


# ════════════════════════════════════════════════════════════════════════════
#  7. SCORING  — Skills 50% | JD Similarity 30% | Education 20%
# ════════════════════════════════════════════════════════════════════════════

def compute_score(
    matched: list[str], total_required: int,
    edu_score: int, jd_similarity: float,
) -> int:
    skills_pts = round((len(matched) / max(total_required, 1)) * 50)
    jd_pts     = round(jd_similarity * 30)
    edu_pts    = round((edu_score / 10.0) * 20)
    return max(0, min(100, skills_pts + jd_pts + edu_pts))


# ════════════════════════════════════════════════════════════════════════════
#  8. STRENGTHS & WEAKNESSES
# ════════════════════════════════════════════════════════════════════════════

def build_strengths_weaknesses(
    matched: list[str], missing: list[str],
    edu_label: str, certs: list[str], jd_sim: float,
) -> tuple[list[str], list[str]]:
    strengths, weaknesses = [], []

    if matched:
        strengths.append(f"Has {len(matched)} required skill(s): {', '.join(matched[:5])}")
    if missing:
        weaknesses.append(f"Lacks {len(missing)} required skill(s): {', '.join(missing[:5])}")

    if edu_label != "Not specified":
        strengths.append(f"Educational background: {edu_label}")
    else:
        weaknesses.append("Education details not clearly mentioned")

    if certs:
        strengths.append(f"Holds certification(s): {', '.join(certs[:3])}")

    if jd_sim >= 0.45:
        strengths.append("Resume is highly relevant to the job description")
    elif jd_sim >= 0.20:
        strengths.append("Moderate relevance to the job description")
    else:
        weaknesses.append("Resume shows low relevance to the job description")

    return strengths, weaknesses


# ════════════════════════════════════════════════════════════════════════════
#  9. DECISION + JUSTIFICATION
# ════════════════════════════════════════════════════════════════════════════

def final_decision(score: int) -> str:
    if score >= 75: return "Highly Suitable"
    if score >= 50: return "Moderately Suitable"
    return "Not Suitable"


def build_justification(
    name: str, score: int,
    matched: list[str], missing: list[str],
    edu_label: str, certs: list[str],
    location: str, jd_sim: float, decision: str,
) -> str:
    total_skills  = len(matched) + len(missing)
    skill_pct     = round(len(matched) / max(total_skills, 1) * 100)
    match_str     = ", ".join(matched) if matched else "none of the required skills"
    missing_str   = ", ".join(missing[:4]) if missing else "none"
    cert_str      = f" Holds {len(certs)} certification(s): {', '.join(certs[:3])}." if certs else ""
    loc_str       = f" Based in {location}." if location and location != "Not specified" else ""
    relevance_str = (
        "The resume content is highly aligned with the job requirements."
        if jd_sim >= 0.45 else
        "The resume shows moderate alignment with the job description."
        if jd_sim >= 0.20 else
        "The resume has low alignment with the job description."
    )

    if decision == "Highly Suitable":
        return (
            f"{name} is an excellent match for this role, scoring {score}/100.{loc_str} "
            f"The candidate demonstrates {skill_pct}% skill coverage, meeting all key requirements "
            f"including {match_str}. "
            f"Educational qualification: {edu_label}.{cert_str} "
            f"{relevance_str} "
            f"Strongly recommended for the next stage of the hiring process."
        )
    if decision == "Moderately Suitable":
        return (
            f"{name} is a partial match for this role, scoring {score}/100.{loc_str} "
            f"The candidate covers {skill_pct}% of required skills — matched: {match_str}. "
            f"However, key gaps exist in: {missing_str}. "
            f"Educational qualification: {edu_label}.{cert_str} "
            f"{relevance_str} "
            f"Consider for the role with a plan for upskilling in the missing areas."
        )
    return (
        f"{name} is not a strong fit for this role, scoring {score}/100.{loc_str} "
        f"Only {skill_pct}% of required skills are matched; critical gaps include: {missing_str}. "
        f"Educational qualification: {edu_label}.{cert_str} "
        f"{relevance_str} "
        f"Not recommended at this stage without significant skill development."
    )


# ════════════════════════════════════════════════════════════════════════════
#  MAIN ENTRY POINT
# ════════════════════════════════════════════════════════════════════════════

def analyze_resume(job_description: str, required_skills: str, resume_text: str) -> dict:
    req_skills         = parse_required_skills(required_skills)
    name               = extract_name(resume_text)
    email              = extract_email(resume_text)
    location           = extract_location(resume_text)
    edu_score, edu_label = extract_education(resume_text)
    certs              = extract_certifications(resume_text)
    matched, missing   = match_skills(req_skills, resume_text)
    jd_sim             = compute_similarity(resume_text, job_description)
    score              = compute_score(matched, len(req_skills), edu_score, jd_sim)
    strengths, weaknesses = build_strengths_weaknesses(matched, missing, edu_label, certs, jd_sim)
    decision           = final_decision(score)
    justification      = build_justification(
        name, score, matched, missing, edu_label, certs, location, jd_sim, decision
    )

    return {
        "candidate_name":  name,
        "email":           email,
        "location":        location,
        "education":       edu_label,
        "certifications":  certs,
        "skills_match":    {"matched": matched, "missing": missing},
        "score":           score,
        "strengths":       strengths,
        "weaknesses":      weaknesses,
        "final_decision":  decision,
        "justification":   justification,
        "experience":      "",   # kept for DB compatibility
    }
