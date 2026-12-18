import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SKILLS = {
    "python", "java", "javascript", "typescript", "c++", "sql", "html", "css",
    "react", "next.js", "node.js", "fastapi", "django", "flask", "spring boot",
    "machine learning", "deep learning", "natural language processing", "nlp",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "opencv",
    "data structures", "algorithms", "git", "github", "docker", "aws",
    "postgresql", "mysql", "mongodb", "rest api", "linux", "excel", "power bi",
    "c#", ".net", "asp.net", "angular", "vue", "svelte", "express.js",
    "graphql", "redis", "elasticsearch", "kubernetes", "terraform", "azure",
    "gcp", "jenkins", "gitlab", "jira", "ci/cd", "data science",
    "data analysis", "data visualization", "pyspark", "apache spark",
    "databricks", "snowflake", "tableau", "generative ai", "large language model",
    "llm", "prompt engineering", "kafka", "agile", "scrum", "communication",
    "leadership", "problem solving", "teamwork"
}

def extract_text(file_bytes: bytes, filename: str) -> str:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext == "pdf":
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    if ext == "docx":
        from docx import Document
        import io
        doc = Document(io.BytesIO(file_bytes))
        return "\n".join(p.text for p in doc.paragraphs)
    if ext == "txt":
        return file_bytes.decode("utf-8", errors="ignore")
    raise ValueError("Upload a PDF, DOCX or TXT file.")

def find_skills(text: str) -> list[str]:
    low = text.lower()
    return sorted(skill for skill in SKILLS if re.search(r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])", low))

def analyze(text: str, target_role: str = "") -> dict:
    low = text.lower()
    skills = find_skills(text)
    sections = {
        "Contact details": bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)),
        "Skills section": "skill" in low or bool(skills),
        "Experience or projects": any(x in low for x in ["experience", "project", "internship"]),
        "Education": any(x in low for x in ["education", "university", "college", "bachelor"]),
        "Achievements": any(x in low for x in ["achievement", "award", "certification", "certified"])
    }
    length_score = min(15, max(0, len(text.split()) // 20))
    section_score = sum(sections.values()) * 10
    skill_score = min(25, len(skills) * 3)
    action_score = 10 if any(w in low for w in ["built", "developed", "implemented", "improved", "designed"]) else 0
    score = min(100, length_score + section_score + skill_score + action_score)
    suggestions = []
    if not sections["Contact details"]: suggestions.append("Add a professional email address and relevant contact details.")
    if not sections["Skills section"]: suggestions.append("Add a concise skills section tailored to the target role.")
    if not sections["Experience or projects"]: suggestions.append("Include projects, internships or practical experience with your contribution.")
    if not sections["Education"]: suggestions.append("Add your education, degree and expected graduation date.")
    if not sections["Achievements"]: suggestions.append("Include relevant certifications, awards or measurable achievements.")
    if len(text.split()) < 120: suggestions.append("Add more relevant detail; your resume appears very brief.")
    if not any(w in low for w in ["built", "developed", "implemented", "improved", "designed"]):
        suggestions.append("Use action verbs and quantify outcomes where possible.")
    roadmap = [
        {"week": "Week 1", "title": "Strengthen foundations", "tasks": ["Review role requirements", "Choose 2 priority skills", "Create a focused weekly study plan"]},
        {"week": "Week 2", "title": "Build evidence", "tasks": ["Complete one guided project", "Publish clean code to GitHub", "Write a clear project README"]},
        {"week": "Week 3", "title": "Practice and improve", "tasks": ["Solve role-relevant problems", "Practice explaining your project", "Update resume with measurable outcomes"]},
        {"week": "Week 4", "title": "Prepare applications", "tasks": ["Tailor resume to 3 job descriptions", "Practice a mock interview", "Track applications and feedback"]}
    ]
    return {"score": score, "skills": skills, "sections": sections, "suggestions": suggestions,
            "word_count": len(text.split()), "target_role": target_role or "Not specified", "roadmap": roadmap}

def match_job(resume: str, job: str) -> dict:
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    documents = [resume, job]
    tokenize = vectorizer.build_analyzer()
    has_text_terms = any(tokenize(document) for document in documents)
    if has_text_terms:
        matrix = vectorizer.fit_transform(documents)
        text_similarity = round(
            float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0]) * 100
        )
    else:
        text_similarity = 0

    resume_skills, job_skills = set(find_skills(resume)), set(find_skills(job))
    matching_skills = resume_skills & job_skills
    missing_skills = job_skills - resume_skills
    skill_match_score = (
        round(len(matching_skills) / len(job_skills) * 100) if job_skills else None
    )

    if skill_match_score is None:
        match_score = text_similarity
        note = (
            "No supported job skills were detected. The estimate uses text similarity "
            "only and is not an employer ATS score."
        )
    else:
        match_score = round(skill_match_score * 0.7 + text_similarity * 0.3)
        note = (
            "Estimated fit combines detected job-skill coverage (70%) and text "
            "similarity (30%). It is not an employer ATS score."
        )

    if not has_text_terms:
        note += " No meaningful text terms were available for the similarity component."

    return {
        "match_score": match_score,
        "skill_match_score": skill_match_score,
        "text_similarity": text_similarity,
        "matching_skills": sorted(matching_skills),
        "missing_skills": sorted(missing_skills),
        "note": note,
    }
