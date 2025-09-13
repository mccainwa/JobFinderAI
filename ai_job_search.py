"""
AI-Powered Job Search and Matching System
Analyzes resume and suggests relevant job opportunities
"""

import asyncio
import re
from typing import Dict, List, Any, Tuple, Optional
from datetime import datetime, timezone
import hashlib

from core.utils import read_resume_text
from core.database import get_session
from core.models import Job, Profile, ApplicationReport
from scrape.orchestrator import run_discovery
from scrape.hydrate import hydrate_job_link
from scrape.dispatch import classify_ats
from match.rank import rank_jobs


async def analyze_resume_with_ai(resume_text: str, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Use AI to analyze resume and extract job titles, skills, and keywords"""
    provider = cfg.get("ai", {}).get("provider", "ollama")
    model = cfg.get("ai", {}).get("model", "llama3")
    
    analysis_prompt = f"""
    Analyze this resume and extract the following information in JSON format:
    
    1. suggested_job_titles: List of 8-12 relevant job titles this person should apply for
    2. technical_skills: List of technical skills mentioned
    3. soft_skills: List of soft skills and competencies
    4. industries: List of relevant industries
    5. experience_level: "entry", "mid", "senior", or "executive"
    6. preferred_keywords: List of keywords that should be prioritized in job searches
    7. career_summary: Brief 2-sentence summary of their background
    
    Resume:
    {resume_text[:3000]}
    
    Return only valid JSON without any markdown formatting.
    """
    
    if provider == "ollama":
        from generate.answers import _ollama_generate
        try:
            response = await _ollama_generate(model, analysis_prompt)
            # Try to extract JSON from response
            import json
            # Look for JSON in the response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                # Fallback parsing
                return _parse_ai_response_fallback(response)
        except Exception as e:
            print(f"AI analysis failed: {e}")
            return _get_fallback_analysis(resume_text)
    else:
        # OpenAI implementation
        import os

        try:
            import openai
        except ImportError:
            print("OpenAI library not installed. Using fallback analysis.")
            return _get_fallback_analysis(resume_text)

        api_key = os.getenv(cfg.get("ai", {}).get("openai_api_key_env", "OPENAI_API_KEY"))
        if not api_key:
            return _get_fallback_analysis(resume_text)

        try:
            client = openai.OpenAI(api_key=api_key)
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You are an expert career advisor and resume analyzer. Return only valid JSON."},
                    {"role": "user", "content": analysis_prompt}
                ],
                temperature=0.3
            )

            import json
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            print(f"OpenAI analysis failed: {e}")
            return _get_fallback_analysis(resume_text)


def _parse_ai_response_fallback(response: str) -> Dict[str, Any]:
    """Fallback parser for AI responses that aren't perfect JSON"""
    # Extract common patterns from AI responses
    job_titles = []
    skills = []
    
    # Look for job titles
    title_patterns = [
        r"job.?titles?[:\s]*(.+?)(?:\n|$)",
        r"suggested.?titles?[:\s]*(.+?)(?:\n|$)",
        r"positions?[:\s]*(.+?)(?:\n|$)"
    ]
    
    for pattern in title_patterns:
        matches = re.findall(pattern, response, re.IGNORECASE)
        for match in matches:
            titles = [t.strip().strip('"-,') for t in match.split(',')]
            job_titles.extend([t for t in titles if t and len(t) > 3])
    
    # Look for skills
    skill_patterns = [
        r"skills?[:\s]*(.+?)(?:\n|$)",
        r"technologies?[:\s]*(.+?)(?:\n|$)",
        r"keywords?[:\s]*(.+?)(?:\n|$)"
    ]
    
    for pattern in skill_patterns:
        matches = re.findall(pattern, response, re.IGNORECASE)
        for match in matches:
            found_skills = [s.strip().strip('"-,') for s in match.split(',')]
            skills.extend([s for s in found_skills if s and len(s) > 2])
    
    return {
        "suggested_job_titles": job_titles[:10] if job_titles else ["Data Scientist", "Software Engineer"],
        "technical_skills": skills[:15] if skills else ["Python", "SQL"],
        "soft_skills": ["Communication", "Problem Solving", "Teamwork"],
        "industries": ["Technology", "Healthcare", "Finance"],
        "experience_level": "mid",
        "preferred_keywords": skills[:10] if skills else ["Python", "SQL", "AWS"],
        "career_summary": "Experienced professional with strong technical background."
    }


def _get_fallback_analysis(resume_text: str) -> Dict[str, Any]:
    """Fallback analysis when AI fails"""
    # Simple keyword extraction
    common_skills = ["Python", "SQL", "JavaScript", "Java", "AWS", "Docker", "React", "Node.js", "Machine Learning", "Data Science"]
    found_skills = [skill for skill in common_skills if skill.lower() in resume_text.lower()]
    
    return {
        "suggested_job_titles": [
            "Software Engineer", "Data Scientist", "Full Stack Developer", 
            "Machine Learning Engineer", "DevOps Engineer", "Product Manager"
        ],
        "technical_skills": found_skills or ["Python", "SQL"],
        "soft_skills": ["Communication", "Problem Solving", "Leadership"],
        "industries": ["Technology", "Finance", "Healthcare"],
        "experience_level": "mid",
        "preferred_keywords": found_skills or ["Python", "SQL", "AWS"],
        "career_summary": "Professional with diverse technical experience."
    }


async def smart_job_discovery(cfg: Dict[str, Any], max_jobs: int = 50) -> Tuple[List[Dict], Dict]:
    """Discover jobs using AI-enhanced search parameters and multiple strategies"""
    # Get or create resume analysis
    resume_path = cfg.get("docs", {}).get("resume_current", "data/resume/current.pdf")
    resume_text = read_resume_text(resume_path)

    # Get AI analysis
    analysis = await analyze_resume_with_ai(resume_text, cfg)

    # Update profile with AI suggestions
    with get_session() as session:
        profile = session.get(Profile, 1)
        if profile:
            profile.resume_analysis = analysis
            profile.suggested_job_titles = analysis.get("suggested_job_titles", [])
            profile.suggested_keywords = analysis.get("preferred_keywords", [])
            profile.last_updated = datetime.utcnow()
            session.add(profile)
            session.commit()

    # Build enhanced preferences for discovery
    enhanced_prefs = dict(cfg.get("preferences", {}))
    enhanced_prefs["roles"] = analysis.get("suggested_job_titles", [])[:8]
    enhanced_prefs["keywords_nice"] = analysis.get("preferred_keywords", [])[:15]
    enhanced_prefs["keywords_required"] = analysis.get("technical_skills", [])[:5]

    # Use the new enhanced job search engine
    from job_search_engine import enhanced_job_search, create_search_params_from_resume

    search_params = create_search_params_from_resume(resume_text, enhanced_prefs)

    try:
        # Try the new enhanced search first
        jobs, search_meta = await enhanced_job_search(cfg, search_params)

        # Convert to expected format and add basic job descriptions
        formatted_jobs = []
        for job in jobs:
            # Create a basic job description from available information
            jd_text = job.get("description", "")
            if not jd_text.strip():
                # Create a synthetic job description for ranking
                jd_text = f"Position: {job.get('title', '')} at {job.get('company', '')}. "
                jd_text += f"Location: {job.get('location', '')}. "
                if job.get("requirements"):
                    jd_text += f"Requirements: {job.get('requirements', '')}. "
                if job.get("skills"):
                    jd_text += f"Skills: {', '.join(job.get('skills', []))}. "
                jd_text += f"Source: {job.get('source', 'job_board')}."

            formatted_job = {
                "title": job.get("title", ""),
                "company": job.get("company", ""),
                "url": job.get("url", ""),
                "location": job.get("location", ""),
                "jd_text": jd_text,  # Now has content for ranking
                "source": job.get("source", "enhanced_search"),
                "ai_suggested": True,
                "ats_type": job.get("ats_type", ""),
                "created_at": datetime.now(timezone.utc)
            }
            formatted_jobs.append(formatted_job)

        # Limit results before ranking
        formatted_jobs = formatted_jobs[:max_jobs]

        # Now rank the jobs with proper job descriptions
        print(f"🔍 Ranking {len(formatted_jobs)} discovered jobs...")
        ranked_jobs = rank_and_prioritize_jobs(formatted_jobs, resume_text, enhanced_prefs)

        print(f"✅ Ranked jobs - Top 3 scores:")
        for i, job in enumerate(ranked_jobs[:3]):
            score = job.get("score", 0)
            print(f"  {i+1}. {job.get('title', 'N/A')} at {job.get('company', 'N/A')} - Score: {score:.2f}")

        formatted_jobs = ranked_jobs

        return formatted_jobs, {
            "analysis": analysis,
            "search_meta": search_meta,
            "enhanced_prefs": enhanced_prefs,
            "search_strategy": "enhanced_multi_source"
        }

    except Exception as e:
        print(f"Enhanced search failed, falling back to original: {e}")

        # Fallback to original discovery if available
        try:
            from scrape.orchestrator import run_discovery

            discovery_cfg = dict(cfg)
            discovery_cfg["discovery"]["max_results_total"] = max_jobs

            jobs, meta = await run_discovery(discovery_cfg, enhanced_prefs, breadth="broad")

            # Mark jobs as AI-suggested
            for job in jobs:
                job["ai_suggested"] = True
                job["source"] = job.get("source", "ai_discovery")

            return jobs, {
                "analysis": analysis,
                "discovery_meta": meta,
                "enhanced_prefs": enhanced_prefs,
                "search_strategy": "original_discovery"
            }

        except Exception as fallback_error:
            print(f"Original discovery also failed: {fallback_error}")

            # Return empty results with analysis
            return [], {
                "analysis": analysis,
                "enhanced_prefs": enhanced_prefs,
                "search_strategy": "failed",
                "error": str(e)
            }


async def process_job_urls(urls: List[str], cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Process a list of job URLs and extract job information"""
    jobs = []
    
    for url in urls:
        try:
            # Hydrate job details
            job_data = await hydrate_job_link(url)
            if not job_data or not job_data.get("jd_text"):
                continue
            
            # Classify ATS
            source = classify_ats(url) or "manual_import"
            
            # Build job record
            job = {
                "title": job_data.get("title", ""),
                "company": job_data.get("company", ""),
                "url": url,
                "location": job_data.get("location"),
                "jd_text": job_data.get("jd_text", ""),
                "source": source,
                "ai_suggested": False,
                "status": "discovered",
                "created_at": datetime.utcnow()
            }
            
            jobs.append(job)
            
        except Exception as e:
            print(f"Failed to process URL {url}: {e}")
            continue
    
    return jobs


def rank_and_prioritize_jobs(jobs: List[Dict], resume_text: str, preferences: Dict) -> List[Dict]:
    """Rank jobs and assign priorities based on AI scoring"""
    if not jobs:
        return []

    print(f"🔍 Ranking {len(jobs)} jobs...")

    # Ensure jobs have unique identifiers for ranking
    for i, job in enumerate(jobs):
        if not job.get("id"):
            # Create a unique ID based on URL or title+company
            job_id = job.get("url", f"{job.get('title', '')}_{job.get('company', '')}_{i}")
            job["id"] = job_id

    # Prepare jobs for ranking with better job descriptions
    job_rows = []
    for job in jobs:
        # Use title and company as job description if jd_text is empty
        jd_text = job.get("jd_text", "")
        if not jd_text.strip():
            jd_text = f"Job Title: {job.get('title', '')}. Company: {job.get('company', '')}. Location: {job.get('location', '')}."

        job_rows.append({
            "id": job["id"],
            "jd_text": jd_text,
            "title": job.get("title", ""),
            "company": job.get("company", ""),
            "source": job.get("source", ""),
            "location": job.get("location", "")
        })

    try:
        # Rank jobs using the ranking system
        ranked = rank_jobs(job_rows, resume_text, preferences, top_k_per_source=100, top_m_global=len(jobs))

        # Create lookup for scores
        score_lookup = {r["id"]: r["score"] for r in ranked if r.get("id")}

        print(f"✅ Scored {len(score_lookup)} jobs")

        # Update jobs with scores and priorities
        for job in jobs:
            job_id = job.get("id")
            if job_id in score_lookup:
                score = score_lookup[job_id]
                job["score"] = score

                # Assign priority based on score
                if score >= 0.8:
                    job["priority"] = 3  # High priority
                elif score >= 0.6:
                    job["priority"] = 2  # Medium priority
                else:
                    job["priority"] = 1  # Low priority
            else:
                # Fallback scoring based on title/company matching
                job["score"] = calculate_fallback_score(job, resume_text, preferences)
                job["priority"] = 2 if job["score"] > 0.5 else 1

        # Sort by score descending
        jobs.sort(key=lambda x: x.get("score", 0), reverse=True)

        # Log top scores
        top_jobs = jobs[:3]
        for i, job in enumerate(top_jobs):
            print(f"  {i+1}. {job.get('title', 'N/A')} at {job.get('company', 'N/A')} - Score: {job.get('score', 0):.2f}")

        return jobs

    except Exception as e:
        print(f"⚠️ Ranking failed, using fallback scoring: {e}")

        # Fallback: Use simple scoring based on title/company matching
        for job in jobs:
            job["score"] = calculate_fallback_score(job, resume_text, preferences)
            job["priority"] = 3 if job["score"] >= 0.8 else (2 if job["score"] >= 0.6 else 1)

        # Sort by score descending
        jobs.sort(key=lambda x: x.get("score", 0), reverse=True)

        return jobs


def calculate_fallback_score(job: Dict, resume_text: str, preferences: Dict) -> float:
    """Calculate a fallback score when main ranking fails"""
    score = 0.0

    title = job.get("title", "").lower()
    company = job.get("company", "").lower()
    location = job.get("location", "").lower()

    # Score based on preferred job titles
    preferred_roles = preferences.get("roles", [])
    for role in preferred_roles:
        if role.lower() in title:
            score += 0.3
            break

    # Score based on keywords in title
    keywords = preferences.get("keywords_nice", []) + preferences.get("keywords_required", [])
    for keyword in keywords:
        if keyword.lower() in title:
            score += 0.2

    # Score based on location preferences
    preferred_locations = preferences.get("locations", [])
    for loc in preferred_locations:
        if loc.lower() in location or "remote" in location:
            score += 0.2
            break

    # Score based on company preferences
    target_companies = preferences.get("target_companies", [])
    for target_company in target_companies:
        if target_company.lower() in company:
            score += 0.3
            break

    # Bonus for certain keywords in title
    high_value_keywords = ["senior", "lead", "principal", "staff", "architect", "manager"]
    for keyword in high_value_keywords:
        if keyword in title:
            score += 0.1

    # Cap the score at 1.0
    return min(score, 1.0)


def get_job_statistics() -> Dict[str, int]:
    """Get current job statistics for dashboard"""
    with get_session() as session:
        from sqlmodel import select, func

        # Count jobs by status
        completed_result = session.exec(
            select(func.count(Job.id)).where(Job.status == "completed")
        )
        completed = completed_result.one() or 0

        pending_result = session.exec(
            select(func.count(Job.id)).where(Job.status.in_(["queued", "processing"]))
        )
        pending = pending_result.one() or 0

        failed_result = session.exec(
            select(func.count(Job.id)).where(Job.status == "failed")
        )
        failed = failed_result.one() or 0

        total_result = session.exec(select(func.count(Job.id)))
        total = total_result.one() or 0

        return {
            "completed": completed,
            "pending": pending,
            "failed": failed,
            "total": total,
            "discovered": total - completed - pending - failed
        }


async def auto_queue_high_priority_jobs(cfg: Dict[str, Any]) -> int:
    """Automatically queue high-priority jobs for application"""
    threshold = float(cfg.get("preferences", {}).get("apply_threshold", 0.7))
    
    with get_session() as session:
        from sqlmodel import select
        
        # Get high-scoring jobs that aren't queued yet
        jobs = session.exec(
            select(Job).where(
                Job.status == "discovered",
                Job.score >= threshold
            ).order_by(Job.score.desc())
        ).all()
        
        queued_count = 0
        max_batch = int(cfg.get("preferences", {}).get("max_apply_batch", 5))
        
        for job in jobs[:max_batch]:
            job.status = "queued"
            job.updated_at = datetime.utcnow()
            session.add(job)
            queued_count += 1
        
        session.commit()
        
    return queued_count
