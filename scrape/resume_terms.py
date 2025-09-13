from __future__ import annotations

import re
from typing import List, Dict, Tuple


SKILL_LEXICON = [
    # Languages & libs
    "Python", "R", "SQL", "Scala", "Julia",
    "Pandas", "NumPy", "scikit-learn", "Sklearn", "TensorFlow", "PyTorch",
    "Spark", "Hadoop", "Airflow", "dbt", "Dask",
    # Cloud
    "AWS", "GCP", "Azure", "S3", "EC2", "Lambda", "SageMaker", "BigQuery", "Dataproc",
    # Data warehousing / DB
    "Snowflake", "Redshift", "PostgreSQL", "Postgres", "MySQL", "BigQuery", "Databricks",
    # Web / APIs
    "FastAPI", "Flask", "Django", "REST", "GraphQL",
    # DevOps
    "Docker", "Kubernetes", "Terraform", "CI/CD",
    # ML/AI domains
    "NLP", "LLM", "Computer Vision", "Time Series", "Recommendation",
    # Bioinformatics
    "Genomics", "Proteomics", "Bioinformatics", "Single-cell", "RNA-seq", "WGS", "NGS", "HPC",
]


ROLE_ALIASES = {
    "Bioinformatics Scientist": ["Bioinformatics", "Computational Biologist", "Bioinformatics Engineer"],
    "Data Scientist": ["Applied Scientist", "Data Science"],
    "Machine Learning Engineer": ["ML Engineer", "AI Engineer"],
}


def extract_terms(resume_text: str) -> Tuple[List[str], List[str]]:
    """Return (extra_roles, extra_skills) seen in resume_text.
    Simple case-insensitive string matching against a lexicon.
    """
    text = resume_text or ""
    skills_found = []
    for term in SKILL_LEXICON:
        pat = re.escape(term)
        if re.search(rf"\b{pat}\b", text, flags=re.I):
            skills_found.append(term)
    # Roles: look for aliased role names present
    roles_found = []
    for base, alts in ROLE_ALIASES.items():
        for name in [base] + alts:
            if re.search(rf"\b{re.escape(name)}\b", text, flags=re.I):
                roles_found.append(base)
                break
    # Dedup preserve order
    seen = set()
    roles = []
    for r in roles_found:
        if r not in seen:
            seen.add(r)
            roles.append(r)
    seen = set()
    skills = []
    for s in skills_found:
        if s.lower() not in seen:
            seen.add(s.lower())
            skills.append(s)
    return roles, skills

