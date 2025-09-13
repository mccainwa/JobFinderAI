"""
Enhanced Job Search Engine
Multiple search strategies to find ATS job links without LinkedIn/Indeed APIs
"""

import asyncio
import re
import time
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import httpx
from urllib.parse import urljoin, urlparse, parse_qs
import json

from utils import read_resume_text
from scrape.dispatch import classify_ats
from scrape.hydrate import hydrate_job_link


class JobSearchEngine:
    """Enhanced job search engine with multiple strategies"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.session = httpx.AsyncClient(
            timeout=30.0,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )
    
    async def search_jobs(self, search_params: Dict[str, Any], progress_callback=None) -> List[Dict[str, Any]]:
        """Main search function that combines multiple strategies"""
        all_jobs = []

        if progress_callback:
            progress_callback("Starting job search...")

        # Strategy 1: Google Custom Search for ATS sites (if enabled)
        if self.config.get("discovery", {}).get("use_google_cse", False):
            if progress_callback:
                progress_callback("Searching with Google Custom Search...")
            try:
                google_jobs = await self._google_search_strategy(search_params)
                all_jobs.extend(google_jobs)
                if progress_callback:
                    progress_callback(f"Google search: {len(google_jobs)} jobs found")
            except Exception as e:
                print(f"Google search failed: {e}")

        # Strategy 2: Direct ATS site search (most reliable)
        if progress_callback:
            progress_callback("Searching ATS platforms directly...")
        try:
            ats_jobs = await self._direct_ats_search(search_params)
            all_jobs.extend(ats_jobs)
            if progress_callback:
                progress_callback(f"ATS search: {len(ats_jobs)} jobs found")
        except Exception as e:
            print(f"ATS search failed: {e}")

        # Strategy 3: Company career page search
        if progress_callback:
            progress_callback("Searching company career pages...")
        try:
            company_jobs = await self._company_search_strategy(search_params)
            all_jobs.extend(company_jobs)
            if progress_callback:
                progress_callback(f"Company search: {len(company_jobs)} jobs found")
        except Exception as e:
            print(f"Company search failed: {e}")

        # Strategy 4: Job board aggregator search
        if progress_callback:
            progress_callback("Searching job boards...")
        try:
            aggregator_jobs = await self._job_board_search(search_params)
            all_jobs.extend(aggregator_jobs)
            if progress_callback:
                progress_callback(f"Job board search: {len(aggregator_jobs)} jobs found")
        except Exception as e:
            print(f"Job board search failed: {e}")

        if progress_callback:
            progress_callback(f"Processing {len(all_jobs)} total jobs...")

        # Deduplicate and validate
        unique_jobs = self._deduplicate_jobs(all_jobs)
        if progress_callback:
            progress_callback(f"Removed duplicates: {len(unique_jobs)} unique jobs")

        # Limit validation to avoid timeouts
        max_validate = min(len(unique_jobs), 50)  # Limit validation
        jobs_to_validate = unique_jobs[:max_validate]

        if progress_callback:
            progress_callback(f"Validating {len(jobs_to_validate)} job links...")

        validated_jobs = await self._validate_job_links(jobs_to_validate)

        if progress_callback:
            progress_callback(f"Search complete: {len(validated_jobs)} valid jobs found")

        return validated_jobs
    
    async def _google_search_strategy(self, search_params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search using Google Custom Search API for ATS sites"""
        import os
        
        api_key = os.getenv("GOOGLE_CSE_API_KEY")
        cse_id = os.getenv("GOOGLE_CSE_CX")
        
        if not api_key or not cse_id:
            return []
        
        jobs = []
        job_titles = search_params.get("job_titles", [])
        keywords = search_params.get("keywords", [])
        locations = search_params.get("locations", [])
        
        # ATS domains to target
        ats_domains = [
            "boards.greenhouse.io",
            "jobs.lever.co",
            "jobs.ashbyhq.com",
            "apply.workable.com",
            "myworkdayjobs.com",
            "workdayjobs.com",
            "smartrecruiters.com",
            "icims.com",
            "bamboohr.com",
            "jobvite.com",
            "recruiting.ultipro.com",
            "careers.jobscore.com"
        ]
        
        for title in job_titles[:3]:  # Limit to avoid quota issues
            for domain in ats_domains[:5]:  # Limit domains
                query = f'site:{domain} "{title}"'
                
                if keywords:
                    query += f' {" ".join(keywords[:3])}'
                
                if locations:
                    query += f' {locations[0]}'
                
                try:
                    url = "https://www.googleapis.com/customsearch/v1"
                    params = {
                        "key": api_key,
                        "cx": cse_id,
                        "q": query,
                        "num": 5  # Limit results per query
                    }
                    
                    response = await self.session.get(url, params=params)
                    if response.status_code == 200:
                        data = response.json()
                        
                        for item in data.get("items", []):
                            job_url = item.get("link", "")
                            if self._is_valid_job_url(job_url):
                                jobs.append({
                                    "url": job_url,
                                    "title": item.get("title", ""),
                                    "snippet": item.get("snippet", ""),
                                    "source": "google_cse",
                                    "domain": domain
                                })
                    
                    # Rate limiting
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    print(f"Google search error for {domain}: {e}")
                    continue
        
        return jobs
    
    async def _direct_ats_search(self, search_params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search directly on major ATS platforms"""
        jobs = []
        
        # Greenhouse search
        greenhouse_jobs = await self._search_greenhouse(search_params)
        jobs.extend(greenhouse_jobs)
        
        # Lever search
        lever_jobs = await self._search_lever(search_params)
        jobs.extend(lever_jobs)
        
        # Workday search
        workday_jobs = await self._search_workday(search_params)
        jobs.extend(workday_jobs)
        
        return jobs
    
    async def _search_greenhouse(self, search_params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search Greenhouse job boards"""
        jobs = []
        job_titles = search_params.get("job_titles", [])

        # Popular companies using Greenhouse (expanded list)
        greenhouse_companies = [
            "openai", "anthropic", "stripe", "coinbase", "gitlab", "shopify",
            "doordash", "robinhood", "instacart", "figma", "notion", "discord",
            "canva", "databricks", "snowflake", "palantir", "datadog", "elastic"
        ]

        # Limit to avoid timeouts
        max_companies = min(len(greenhouse_companies), 10)

        for company in greenhouse_companies[:max_companies]:
            try:
                # Greenhouse API endpoint
                url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"
                params = {"content": "true"}

                response = await self.session.get(url, params=params, timeout=10.0)
                if response.status_code == 200:
                    data = response.json()

                    for job in data.get("jobs", []):
                        job_title = job.get("title", "").lower()

                        # Check if job matches any of our target titles
                        title_match = False
                        if job_titles:
                            for target_title in job_titles:
                                if any(keyword.lower() in job_title for keyword in target_title.split()):
                                    title_match = True
                                    break
                        else:
                            title_match = True  # Include all jobs if no specific titles

                        if title_match:
                            jobs.append({
                                "url": job.get("absolute_url", ""),
                                "title": job.get("title", ""),
                                "company": company.title(),
                                "location": job.get("location", {}).get("name", ""),
                                "source": "greenhouse_direct",
                                "job_id": job.get("id")
                            })

                await asyncio.sleep(0.1)  # Reduced delay for speed

            except Exception as e:
                print(f"Greenhouse search error for {company}: {e}")
                continue

        return jobs
    
    async def _search_lever(self, search_params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search Lever job boards"""
        jobs = []
        job_titles = search_params.get("job_titles", [])
        
        # Popular companies using Lever
        lever_companies = [
            "netflix", "uber", "spotify", "zoom", "box", "postmates",
            "coursera", "mixpanel", "segment", "amplitude", "heap"
        ]
        
        for company in lever_companies[:6]:  # Limit companies
            try:
                url = f"https://api.lever.co/v0/postings/{company}"
                params = {"mode": "json"}
                
                response = await self.session.get(url, params=params)
                if response.status_code == 200:
                    data = response.json()
                    
                    for job in data:
                        job_title = job.get("text", "").lower()
                        if any(title.lower() in job_title for title in job_titles):
                            jobs.append({
                                "url": job.get("hostedUrl", ""),
                                "title": job.get("text", ""),
                                "company": company.title(),
                                "location": job.get("categories", {}).get("location", ""),
                                "source": "lever_direct",
                                "job_id": job.get("id")
                            })
                
                await asyncio.sleep(0.2)  # Rate limiting
                
            except Exception as e:
                print(f"Lever search error for {company}: {e}")
                continue
        
        return jobs
    
    async def _search_workday(self, search_params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search Workday job sites"""
        jobs = []
        job_titles = search_params.get("job_titles", [])
        
        # Major companies using Workday
        workday_companies = [
            "amazon", "microsoft", "google", "apple", "meta", "salesforce",
            "oracle", "ibm", "intel", "cisco", "vmware", "servicenow"
        ]
        
        for company in workday_companies[:5]:  # Limit companies
            for title in job_titles[:2]:
                try:
                    # Common Workday URL patterns
                    workday_urls = [
                        f"https://{company}.wd1.myworkdayjobs.com/en-US/{company}_External_Career_Site",
                        f"https://{company}.wd5.myworkdayjobs.com/External",
                        f"https://{company}.wd3.myworkdayjobs.com/External_Career_Site"
                    ]
                    
                    for base_url in workday_urls:
                        # Try to find jobs matching the title
                        search_url = f"{base_url}?q={title.replace(' ', '%20')}"
                        
                        try:
                            response = await self.session.get(search_url)
                            if response.status_code == 200:
                                # Parse Workday response (simplified)
                                content = response.text
                                
                                # Look for job links in the response
                                job_links = re.findall(r'href="([^"]*job[^"]*)"', content)
                                
                                for link in job_links[:3]:  # Limit per company
                                    if link.startswith('/'):
                                        full_url = urljoin(base_url, link)
                                    else:
                                        full_url = link
                                    
                                    jobs.append({
                                        "url": full_url,
                                        "title": title,
                                        "company": company.title(),
                                        "source": "workday_direct",
                                        "location": "Various"
                                    })
                                
                                break  # Found working URL for this company
                        except:
                            continue
                    
                    await asyncio.sleep(0.3)  # Rate limiting
                    
                except Exception as e:
                    print(f"Workday search error for {company}: {e}")
                    continue
        
        return jobs
    
    async def _company_search_strategy(self, search_params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search company career pages directly"""
        jobs = []
        target_companies = search_params.get("target_companies", [])
        job_titles = search_params.get("job_titles", [])
        
        # Default tech companies if none specified
        if not target_companies:
            target_companies = [
                "openai.com", "anthropic.com", "databricks.com", "snowflake.com",
                "palantir.com", "datadog.com", "elastic.co", "mongodb.com"
            ]
        
        for company in target_companies[:5]:  # Limit companies
            try:
                # Common career page patterns
                career_urls = [
                    f"https://{company}/careers",
                    f"https://{company}/jobs",
                    f"https://careers.{company}",
                    f"https://jobs.{company}"
                ]
                
                for career_url in career_urls:
                    try:
                        response = await self.session.get(career_url)
                        if response.status_code == 200:
                            content = response.text
                            
                            # Look for job links
                            job_patterns = [
                                r'href="([^"]*(?:job|position|role)[^"]*)"',
                                r'href="([^"]*careers[^"]*)"'
                            ]
                            
                            for pattern in job_patterns:
                                links = re.findall(pattern, content, re.IGNORECASE)
                                
                                for link in links[:5]:  # Limit per company
                                    if link.startswith('/'):
                                        full_url = urljoin(career_url, link)
                                    else:
                                        full_url = link
                                    
                                    # Check if it's a valid job URL
                                    if self._is_valid_job_url(full_url):
                                        jobs.append({
                                            "url": full_url,
                                            "title": "Career Opportunity",
                                            "company": company,
                                            "source": "company_direct",
                                            "location": "Various"
                                        })
                            
                            break  # Found working career page
                    except:
                        continue
                
                await asyncio.sleep(0.2)  # Rate limiting
                
            except Exception as e:
                print(f"Company search error for {company}: {e}")
                continue
        
        return jobs
    
    async def _job_board_search(self, search_params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search job boards that provide direct ATS links"""
        jobs = []
        
        # AngelList/Wellfound search (for startups)
        angel_jobs = await self._search_angellist(search_params)
        jobs.extend(angel_jobs)
        
        return jobs
    
    async def _search_angellist(self, search_params: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search AngelList/Wellfound for startup jobs"""
        jobs = []
        job_titles = search_params.get("job_titles", [])
        
        try:
            # AngelList often has direct links to company ATS
            for title in job_titles[:3]:
                search_query = title.replace(" ", "%20")
                url = f"https://wellfound.com/jobs?q={search_query}"
                
                response = await self.session.get(url)
                if response.status_code == 200:
                    content = response.text
                    
                    # Look for external job links
                    external_links = re.findall(r'href="([^"]*(?:greenhouse|lever|workday|ashby)[^"]*)"', content)
                    
                    for link in external_links[:5]:
                        if self._is_valid_job_url(link):
                            jobs.append({
                                "url": link,
                                "title": title,
                                "source": "angellist",
                                "company": "Startup",
                                "location": "Various"
                            })
                
                await asyncio.sleep(0.3)
        except Exception as e:
            print(f"AngelList search error: {e}")
        
        return jobs
    
    def _is_valid_job_url(self, url: str) -> bool:
        """Check if URL is a valid job application URL"""
        if not url or len(url) < 10:
            return False
        
        # Check for ATS domains
        ats_indicators = [
            "greenhouse.io", "lever.co", "ashbyhq.com", "workable.com",
            "workday", "smartrecruiters.com", "icims.com", "bamboohr.com",
            "jobvite.com", "ultipro.com", "jobscore.com", "breezy.hr"
        ]
        
        url_lower = url.lower()
        return any(indicator in url_lower for indicator in ats_indicators)
    
    def _deduplicate_jobs(self, jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate job listings"""
        seen_urls = set()
        unique_jobs = []
        
        for job in jobs:
            url = job.get("url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_jobs.append(job)
        
        return unique_jobs
    
    async def _validate_job_links(self, jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate that job links are accessible"""
        validated_jobs = []
        
        for job in jobs:
            try:
                url = job.get("url", "")
                if not url:
                    continue
                
                # Quick HEAD request to check if URL is accessible
                response = await self.session.head(url, timeout=5.0)
                if response.status_code in [200, 301, 302]:
                    # Classify ATS type
                    ats_type = classify_ats(url)
                    if ats_type:
                        job["ats_type"] = ats_type
                        validated_jobs.append(job)
                
                await asyncio.sleep(0.1)  # Rate limiting
                
            except Exception:
                # Skip invalid URLs
                continue
        
        return validated_jobs
    
    async def close(self):
        """Close the HTTP session"""
        await self.session.aclose()


async def enhanced_job_search(config: Dict[str, Any], search_params: Dict[str, Any], progress_callback=None) -> Tuple[List[Dict], Dict]:
    """Enhanced job search function using multiple strategies"""
    search_engine = JobSearchEngine(config)

    try:
        # Perform the search with progress updates
        jobs = await search_engine.search_jobs(search_params, progress_callback)

        # Add metadata
        metadata = {
            "search_params": search_params,
            "total_found": len(jobs),
            "sources": list(set(job.get("source", "unknown") for job in jobs)),
            "search_timestamp": datetime.utcnow().isoformat(),
            "companies_found": list(set(job.get("company", "unknown") for job in jobs))
        }

        return jobs, metadata

    finally:
        await search_engine.close()


def create_search_params_from_resume(resume_text: str, user_preferences: Dict[str, Any]) -> Dict[str, Any]:
    """Create search parameters from resume analysis and user preferences"""
    
    # Extract job titles from preferences or use defaults
    job_titles = user_preferences.get("roles", [])
    if not job_titles:
        # Default job titles based on common tech roles
        job_titles = [
            "Software Engineer", "Data Scientist", "Product Manager",
            "DevOps Engineer", "Full Stack Developer", "Machine Learning Engineer"
        ]
    
    # Extract keywords
    keywords = user_preferences.get("keywords_required", []) + user_preferences.get("keywords_nice", [])
    
    # Extract locations
    locations = user_preferences.get("locations", ["Remote", "San Francisco", "New York", "Seattle"])
    
    # Target companies (can be expanded)
    target_companies = user_preferences.get("target_companies", [])
    
    return {
        "job_titles": job_titles[:5],  # Limit to top 5
        "keywords": keywords[:10],     # Limit to top 10
        "locations": locations[:3],    # Limit to top 3
        "target_companies": target_companies[:10],  # Limit to top 10
        "experience_level": user_preferences.get("experience_level", "mid"),
        "work_modes": user_preferences.get("work_modes", ["Remote", "Hybrid"])
    }
