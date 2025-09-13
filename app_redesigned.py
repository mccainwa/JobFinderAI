"""
Job-Finder Pro - Redesigned AI-Powered Job Application Automation
Clean, efficient, and professional interface for bulk job applications
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

import streamlit as st
from sqlmodel import select

# Import existing modules
from core.database import init_db, get_session
from core.models import Job, ApplicationReport, BatchApplication, Profile
from core.utils import load_config, read_resume_text, load_envfile

# Import new modules
from ui_components import (
    apply_custom_css, render_main_header, render_metrics_dashboard,
    render_progress_bar, render_job_card, render_status_section,
    render_search_interface, render_welcome_message, render_quick_stats,
    render_success_message, render_feature_highlight
)
from ai_job_search import (
    smart_job_discovery, process_job_urls, rank_and_prioritize_jobs,
    get_job_statistics, auto_queue_high_priority_jobs
)
from batch_application import batch_application_page
from reports_dashboard import reports_dashboard_page
from settings_page import settings_page

# Load environment early
load_envfile()

# Windows fix for Playwright
if sys.platform.startswith("win"):
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except Exception:
        pass


@st.cache_resource
def _init() -> Dict[str, Any]:
    """Initialize database and configuration"""
    init_db()
    cfg = load_config()
    return cfg


def save_jobs_to_db(jobs: List[Dict[str, Any]]) -> int:
    """Save jobs to database with deduplication"""
    if not jobs:
        return 0
    
    with get_session() as session:
        # Get existing URLs
        existing_urls = set(session.exec(select(Job.url)).all())
        
        added = 0
        for job_data in jobs:
            if job_data.get("url") in existing_urls:
                continue
            
            job = Job(
                title=job_data.get("title", ""),
                company=job_data.get("company", ""),
                url=job_data.get("url", ""),
                location=job_data.get("location"),
                jd_text=job_data.get("jd_text", ""),
                source=job_data.get("source", ""),
                score=job_data.get("score", 0.0),
                status=job_data.get("status", "discovered"),
                priority=job_data.get("priority", 1),
                ai_suggested=job_data.get("ai_suggested", False),
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            session.add(job)
            added += 1
        
        session.commit()
        return added


def get_jobs_by_status(status: str) -> List[Job]:
    """Get jobs filtered by status"""
    with get_session() as session:
        if status == "pending":
            # Include both queued and processing
            jobs = session.exec(
                select(Job).where(Job.status.in_(["queued", "processing"]))
                .order_by(Job.score.desc())
            ).all()
        else:
            jobs = session.exec(
                select(Job).where(Job.status == status)
                .order_by(Job.updated_at.desc())
            ).all()
        return list(jobs)


def update_job_status(job_id: int, status: str, report_data: Optional[Dict] = None):
    """Update job status and create application report if needed"""
    with get_session() as session:
        job = session.get(Job, job_id)
        if job:
            job.status = status
            job.updated_at = datetime.now(timezone.utc)

            if status == "completed":
                job.applied_at = datetime.now(timezone.utc)
            
            session.add(job)
            
            # Create application report if provided
            if report_data:
                report = ApplicationReport(
                    job_id=job_id,
                    status=status,
                    steps_completed=report_data.get("steps_completed", []),
                    error_details=report_data.get("error_details"),
                    screenshots=report_data.get("screenshots", []),
                    form_data_filled=report_data.get("form_data_filled"),
                    ai_responses_used=report_data.get("ai_responses_used"),
                    processing_time_seconds=report_data.get("processing_time_seconds"),
                    created_at=datetime.now(timezone.utc),
                    completed_at=datetime.now(timezone.utc) if status == "completed" else None
                )
                session.add(report)
            
            session.commit()


def get_jobs_waiting_for_batch() -> List[Job]:
    """Get jobs waiting for batch application (discovered, queued, pending)"""
    with get_session() as session:
        jobs = session.exec(
            select(Job).where(Job.status.in_(["discovered", "queued", "pending"]))
            .order_by(Job.score.desc())
        ).all()
        return list(jobs)


def get_all_jobs() -> List[Job]:
    """Get all jobs"""
    with get_session() as session:
        jobs = session.exec(
            select(Job).order_by(Job.created_at.desc())
        ).all()
        return list(jobs)


def remove_job_from_queue(job_id: int):
    """Remove a job from the queue (delete it)"""
    with get_session() as session:
        job = session.get(Job, job_id)
        if job:
            session.delete(job)
            session.commit()


def update_job_details(job_id: int, title: str, company: str, location: str):
    """Update job details"""
    with get_session() as session:
        job = session.get(Job, job_id)
        if job:
            job.title = title
            job.company = company
            job.location = location
            job.updated_at = datetime.now(timezone.utc)
            session.add(job)
            session.commit()


def main_dashboard():
    """Main dashboard page with job statistics and quick actions"""
    st.markdown("## 📊 Dashboard")

    # Get statistics
    stats = get_job_statistics()

    # Show welcome message for new users
    if stats["total"] == 0:
        render_welcome_message()

        # Feature highlights for new users
        col1, col2 = st.columns(2)
        with col1:
            render_feature_highlight(
                "🤖 AI-Powered Search",
                "Let AI analyze your resume and find the most relevant job opportunities automatically.",
                "🎯"
            )
        with col2:
            render_feature_highlight(
                "🚀 Bulk Applications",
                "Paste job URLs and let AI handle personalized applications with custom cover letters.",
                "📋"
            )
        return

    # Render metrics for existing users
    render_metrics_dashboard(
        completed=stats["completed"],
        pending=stats["pending"],
        failed=stats["failed"],
        total_applications=stats["total"]
    )

    # Quick stats
    render_quick_stats(stats)
    
    # Quick actions
    st.markdown("### ⚡ Quick Actions")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🎯 Smart Job Search", type="primary", width='stretch'):
            st.session_state.page = "search"
            st.rerun()
    
    with col2:
        if st.button("📋 Batch Apply", width='stretch'):
            st.session_state.page = "batch_apply"
            st.rerun()
    
    with col3:
        if st.button("📈 View Reports", width='stretch'):
            st.session_state.page = "reports"
            st.rerun()
    
    # Recent activity
    st.markdown("### 📋 Recent Activity")
    
    # Get recent jobs
    with get_session() as session:
        recent_jobs = session.exec(
            select(Job).order_by(Job.updated_at.desc()).limit(5)
        ).all()
    
    if recent_jobs:
        for job in recent_jobs:
            job_dict = {
                "id": job.id,
                "title": job.title,
                "company": job.company,
                "location": job.location,
                "status": job.status,
                "score": job.score or 0,
                "url": job.url
            }
            render_job_card(job_dict, show_actions=False)
    else:
        st.info("No jobs found. Start by running a smart job search!")


def job_search_page():
    """Enhanced AI-powered job search page"""
    st.markdown("## 🔍 Enhanced Job Search")

    # Render enhanced search interface
    search_result = render_search_interface()

    if search_result:
        cfg = st.session_state.config

        if search_result["action"] == "ai_search":
            params = search_result["params"]
            max_jobs = params.get("max_jobs", 30)

            # Create progress placeholder
            progress_placeholder = st.empty()
            status_placeholder = st.empty()

            def update_progress(message):
                status_placeholder.info(f"🤖 {message}")

            try:
                update_progress("AI is analyzing your resume...")
                # Run enhanced AI-powered discovery
                jobs, meta = asyncio.run(smart_job_discovery(cfg, max_jobs=max_jobs))

                if jobs:
                    # Rank and prioritize
                    resume_path = cfg.get("docs", {}).get("resume_current", "data/resume/current.pdf")
                    resume_text = read_resume_text(resume_path)
                    ranked_jobs = rank_and_prioritize_jobs(jobs, resume_text, cfg.get("preferences", {}))

                    # Save to database
                    added = save_jobs_to_db(ranked_jobs)

                    # Clear progress indicators
                    progress_placeholder.empty()
                    status_placeholder.empty()

                    render_success_message(
                        "Search Complete!",
                        f"Found and analyzed {len(jobs)} jobs! Added {added} new jobs to your pipeline.",
                        f"Search strategy: {meta.get('search_strategy', 'enhanced')}"
                    )

                    # Show AI analysis
                    if "analysis" in meta:
                        analysis = meta["analysis"]
                        with st.expander("🧠 AI Resume Analysis", expanded=True):
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown("**Suggested Job Titles:**")
                                for title in analysis.get("suggested_job_titles", [])[:5]:
                                    st.markdown(f"• {title}")
                            with col2:
                                st.markdown("**Key Skills Identified:**")
                                for skill in analysis.get("technical_skills", [])[:5]:
                                    st.markdown(f"• {skill}")

                    # Show search metadata
                    if "search_meta" in meta:
                        search_meta = meta["search_meta"]
                        with st.expander("📊 Search Details"):
                            st.json(search_meta)

                    # Auto-queue high priority jobs
                    queued = asyncio.run(auto_queue_high_priority_jobs(cfg))
                    if queued > 0:
                        st.info(f"🚀 Automatically queued {queued} high-priority jobs for application!")
                else:
                    st.warning("No jobs found. Try adjusting your search criteria or check the search parameters.")

                    # Show error details if available
                    if "error" in meta:
                        st.error(f"Search error: {meta['error']}")

            except Exception as e:
                st.error(f"Search failed: {str(e)}")
                st.info("Try using the Bulk URL Import option as an alternative.")

        elif search_result["action"] == "demo_search":
            # Demo mode - show how the search works with sample data
            with st.spinner("🎬 Running demo search..."):
                time.sleep(2)  # Simulate search time

                # Create sample demo jobs
                demo_jobs = [
                    {
                        "title": "Senior Software Engineer",
                        "company": "OpenAI",
                        "url": "https://boards.greenhouse.io/openai/jobs/4000000001",
                        "location": "San Francisco, CA",
                        "jd_text": "We are looking for a Senior Software Engineer to join our team...",
                        "source": "greenhouse_demo",
                        "ai_suggested": True,
                        "score": 0.92,
                        "priority": 3,
                        "created_at": datetime.now(timezone.utc)
                    },
                    {
                        "title": "Machine Learning Engineer",
                        "company": "Anthropic",
                        "url": "https://jobs.lever.co/anthropic/ml-engineer-001",
                        "location": "Remote",
                        "jd_text": "Join our AI safety team as a Machine Learning Engineer...",
                        "source": "lever_demo",
                        "ai_suggested": True,
                        "score": 0.89,
                        "priority": 3,
                        "created_at": datetime.now(timezone.utc)
                    },
                    {
                        "title": "Data Scientist",
                        "company": "Databricks",
                        "url": "https://databricks.wd1.myworkdayjobs.com/External/job/data-scientist",
                        "location": "Seattle, WA",
                        "jd_text": "We're seeking a Data Scientist to work on cutting-edge analytics...",
                        "source": "workday_demo",
                        "ai_suggested": True,
                        "score": 0.85,
                        "priority": 2,
                        "created_at": datetime.now(timezone.utc)
                    },
                    {
                        "title": "Full Stack Developer",
                        "company": "Stripe",
                        "url": "https://boards.greenhouse.io/stripe/jobs/fullstack-dev-001",
                        "location": "Remote",
                        "jd_text": "Build the future of online payments as a Full Stack Developer...",
                        "source": "greenhouse_demo",
                        "ai_suggested": True,
                        "score": 0.82,
                        "priority": 2,
                        "created_at": datetime.now(timezone.utc)
                    },
                    {
                        "title": "DevOps Engineer",
                        "company": "Snowflake",
                        "url": "https://snowflake.wd1.myworkdayjobs.com/External/job/devops-engineer",
                        "location": "San Mateo, CA",
                        "jd_text": "Help scale our cloud data platform as a DevOps Engineer...",
                        "source": "workday_demo",
                        "ai_suggested": True,
                        "score": 0.78,
                        "priority": 2,
                        "created_at": datetime.now(timezone.utc)
                    }
                ]

                render_success_message(
                    "Demo Search Complete!",
                    f"Found {len(demo_jobs)} sample jobs to demonstrate the search functionality!",
                    "This is a demonstration - real searches will find actual job opportunities."
                )

                # Show demo AI analysis
                with st.expander("🧠 Demo AI Resume Analysis", expanded=True):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**AI-Suggested Job Titles:**")
                        demo_titles = ["Software Engineer", "Data Scientist", "ML Engineer", "DevOps Engineer", "Product Manager"]
                        for title in demo_titles:
                            st.markdown(f"• {title}")
                    with col2:
                        st.markdown("**Key Skills Identified:**")
                        demo_skills = ["Python", "SQL", "AWS", "Machine Learning", "Docker"]
                        for skill in demo_skills:
                            st.markdown(f"• {skill}")

                # Show demo search metadata
                with st.expander("📊 Demo Search Details"):
                    demo_meta = {
                        "search_strategy": "enhanced_multi_source_demo",
                        "total_found": len(demo_jobs),
                        "sources": ["greenhouse_demo", "lever_demo", "workday_demo"],
                        "search_time_seconds": 2.0,
                        "ats_platforms_searched": ["Greenhouse", "Lever", "Workday"],
                        "companies_found": ["OpenAI", "Anthropic", "Databricks", "Stripe", "Snowflake"]
                    }
                    st.json(demo_meta)

                # Show demo job previews
                st.markdown("### 📋 Demo Job Results Preview")
                for job in demo_jobs:
                    render_job_card(job, show_actions=False)

                st.info("💡 **This was a demonstration.** Click 'Start AI Search' above to run a real search and find actual job opportunities!")

        elif search_result["action"] == "custom_search":
            params = search_result["params"]

            # Create progress placeholder
            progress_placeholder = st.empty()
            status_placeholder = st.empty()

            def update_progress(message):
                status_placeholder.info(f"🔍 {message}")

            try:
                # Use the enhanced search engine with custom parameters
                from job_search_engine import enhanced_job_search

                # Convert UI parameters to search engine format
                search_params = {
                    "job_titles": params.get("job_titles", []),
                    "keywords": params.get("required_keywords", []) + params.get("nice_keywords", []),
                    "locations": params.get("locations", []),
                    "target_companies": params.get("target_companies", []),
                    "exclude_keywords": params.get("exclude_keywords", [])
                }

                update_progress("Starting custom job search...")
                jobs, search_meta = asyncio.run(enhanced_job_search(cfg, search_params, update_progress))

                if jobs:
                    # Convert to expected format and rank
                    formatted_jobs = []
                    for job in jobs:
                        formatted_job = {
                            "title": job.get("title", ""),
                            "company": job.get("company", ""),
                            "url": job.get("url", ""),
                            "location": job.get("location", ""),
                            "jd_text": "",
                            "source": job.get("source", "custom_search"),
                            "ai_suggested": False,
                            "created_at": datetime.now(timezone.utc)
                        }
                        formatted_jobs.append(formatted_job)

                    # Limit results
                    formatted_jobs = formatted_jobs[:params.get("max_jobs", 50)]

                    # Rank jobs if we have a resume
                    resume_path = cfg.get("docs", {}).get("resume_current", "data/resume/current.pdf")
                    if os.path.exists(resume_path):
                        resume_text = read_resume_text(resume_path)
                        ranked_jobs = rank_and_prioritize_jobs(formatted_jobs, resume_text, cfg.get("preferences", {}))
                    else:
                        ranked_jobs = formatted_jobs

                    # Save to database
                    added = save_jobs_to_db(ranked_jobs)

                    # Clear progress indicators
                    progress_placeholder.empty()
                    status_placeholder.empty()

                    render_success_message(
                        "Custom Search Complete!",
                        f"Found {len(jobs)} jobs matching your criteria! Added {added} new jobs.",
                        f"Sources: {', '.join(search_meta.get('sources', []))}"
                    )

                    # Show search details
                    with st.expander("📊 Search Results Details"):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown("**Search Parameters:**")
                            st.json(search_params)
                        with col2:
                            st.markdown("**Results Metadata:**")
                            st.json(search_meta)
                else:
                    st.warning("No jobs found with your custom parameters. Try broadening your search criteria.")

            except Exception as e:
                st.error(f"Custom search failed: {str(e)}")
                st.info("Try using the AI-Powered Search or Bulk URL Import options.")

        elif search_result["action"] == "process_urls":
            urls = search_result["urls"]
            validate = search_result.get("validate", True)
            auto_rank = search_result.get("auto_rank", True)

            with st.spinner(f"Processing {len(urls)} job URLs..."):
                try:
                    jobs = asyncio.run(process_job_urls(urls, cfg))

                    if jobs:
                        # Rank jobs if requested
                        if auto_rank:
                            resume_path = cfg.get("docs", {}).get("resume_current", "data/resume/current.pdf")
                            if os.path.exists(resume_path):
                                resume_text = read_resume_text(resume_path)
                                ranked_jobs = rank_and_prioritize_jobs(jobs, resume_text, cfg.get("preferences", {}))
                            else:
                                ranked_jobs = jobs
                        else:
                            ranked_jobs = jobs

                        # Save to database
                        added = save_jobs_to_db(ranked_jobs)

                        render_success_message(
                            "URL Processing Complete!",
                            f"Successfully processed {len(jobs)} out of {len(urls)} URLs! Added {added} new jobs.",
                            f"Validation: {'Enabled' if validate else 'Disabled'}, Auto-ranking: {'Enabled' if auto_rank else 'Disabled'}"
                        )

                        # Show preview of processed jobs
                        st.markdown("### 📋 Processed Jobs Preview")
                        for job in ranked_jobs[:5]:
                            render_job_card(job, show_actions=False)

                        if len(ranked_jobs) > 5:
                            st.info(f"... and {len(ranked_jobs) - 5} more jobs. Check the Job Status page to see all jobs.")
                    else:
                        st.error("Failed to process any URLs. Please check that the URLs are valid job application links.")

                        # Show which URLs failed
                        st.markdown("**Troubleshooting Tips:**")
                        st.markdown("• Ensure URLs are direct links to job applications")
                        st.markdown("• Check that URLs are from supported ATS platforms")
                        st.markdown("• Verify URLs are accessible and not behind login walls")

                except Exception as e:
                    st.error(f"URL processing failed: {str(e)}")
                    st.info("Please check the URLs and try again.")


def job_status_page():
    """Enhanced job status management page with charts and job management"""
    st.markdown("## 📊 Job Status Dashboard")

    # Get all jobs and statistics
    from ai_job_search import get_job_statistics
    stats = get_job_statistics()

    # Status overview metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📋 Total Jobs", stats["total"])
    with col2:
        st.metric("⏳ Waiting for Batch", stats["discovered"] + stats["pending"])
    with col3:
        st.metric("✅ Completed", stats["completed"])
    with col4:
        st.metric("❌ Failed", stats["failed"])

    # Job Status Chart
    if stats["total"] > 0:
        st.markdown("### 📈 Job Status Distribution")

        # Create chart data
        chart_data = {
            "Status": ["Waiting for Batch", "Completed", "Failed"],
            "Count": [stats["discovered"] + stats["pending"], stats["completed"], stats["failed"]]
        }

        # Display as bar chart
        import pandas as pd
        df = pd.DataFrame(chart_data)
        st.bar_chart(df.set_index("Status"))

    # Enhanced Status Management Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["🎯 Batch Queue", "✅ Completed", "❌ Failed", "📊 All Jobs"])

    with tab1:
        st.markdown("### 🎯 Jobs Waiting for Batch Application")

        # Get jobs waiting for batch (discovered, queued, pending)
        waiting_jobs = get_jobs_waiting_for_batch()

        if waiting_jobs:
            st.success(f"📋 **{len(waiting_jobs)} jobs** ready for batch application")

            # Batch actions
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("🚀 Start Batch Application", type="primary"):
                    st.session_state.page = "batch_apply"
                    st.rerun()

            with col2:
                if st.button("🔄 Refresh Job List"):
                    st.rerun()

            with col3:
                select_all = st.checkbox("Select All Jobs")

            # Job management list
            st.markdown("---")
            st.markdown("**📋 Job Queue Management**")

            # Display jobs with management options
            for i, job in enumerate(waiting_jobs):
                with st.container():
                    col1, col2, col3, col4 = st.columns([3, 2, 1, 1])

                    with col1:
                        # Job info
                        score_color = "🟢" if job.score >= 0.7 else "🟡" if job.score >= 0.4 else "🔴"
                        st.markdown(f"**{job.title}** at **{job.company}**")
                        st.caption(f"{score_color} Score: {job.score:.2f} | {job.location} | {job.source}")

                    with col2:
                        # Status badge
                        status_emoji = {"discovered": "🆕", "queued": "⏳", "pending": "🔄"}
                        st.markdown(f"{status_emoji.get(job.status, '❓')} {job.status.title()}")

                    with col3:
                        # Edit button
                        if st.button("✏️ Edit", key=f"edit_{job.id}"):
                            st.session_state[f"editing_job_{job.id}"] = True

                    with col4:
                        # Remove button
                        if st.button("🗑️ Remove", key=f"remove_{job.id}"):
                            remove_job_from_queue(job.id)
                            st.success(f"Removed {job.title} from queue")
                            st.rerun()

                    # Edit form (if editing)
                    if st.session_state.get(f"editing_job_{job.id}", False):
                        with st.expander("✏️ Edit Job Details", expanded=True):
                            new_title = st.text_input("Job Title", value=job.title, key=f"title_{job.id}")
                            new_company = st.text_input("Company", value=job.company, key=f"company_{job.id}")
                            new_location = st.text_input("Location", value=job.location, key=f"location_{job.id}")

                            col_save, col_cancel = st.columns(2)
                            with col_save:
                                if st.button("💾 Save Changes", key=f"save_{job.id}"):
                                    update_job_details(job.id, new_title, new_company, new_location)
                                    st.session_state[f"editing_job_{job.id}"] = False
                                    st.success("Job updated successfully!")
                                    st.rerun()

                            with col_cancel:
                                if st.button("❌ Cancel", key=f"cancel_{job.id}"):
                                    st.session_state[f"editing_job_{job.id}"] = False
                                    st.rerun()

                    st.markdown("---")
        else:
            st.info("🔍 No jobs in queue. Run a job search to discover new opportunities!")
            if st.button("🔍 Go to Job Search"):
                st.session_state.page = "search"
                st.rerun()

    with tab2:
        completed_jobs = get_jobs_by_status("completed")
        st.markdown(f"### ✅ Completed Applications ({len(completed_jobs)})")

        if completed_jobs:
            for job in completed_jobs:
                with st.container():
                    col1, col2, col3 = st.columns([4, 2, 1])

                    with col1:
                        st.markdown(f"**{job.title}** at **{job.company}**")
                        st.caption(f"Applied: {job.applied_at.strftime('%Y-%m-%d %H:%M') if job.applied_at else 'Unknown'}")

                    with col2:
                        st.markdown(f"🎯 Score: {job.score:.2f}")

                    with col3:
                        if st.button("🔗 View", key=f"view_{job.id}"):
                            st.markdown(f"**URL:** {job.url}")

                    st.markdown("---")
        else:
            st.info("No completed applications yet.")

    with tab3:
        failed_jobs = get_jobs_by_status("failed")
        st.markdown(f"### ❌ Failed Applications ({len(failed_jobs)})")

        if failed_jobs:
            for job in failed_jobs:
                with st.container():
                    col1, col2, col3 = st.columns([4, 2, 1])

                    with col1:
                        st.markdown(f"**{job.title}** at **{job.company}**")
                        st.caption(f"Failed: {job.updated_at.strftime('%Y-%m-%d %H:%M')}")

                    with col2:
                        st.markdown("❌ Failed")

                    with col3:
                        if st.button("🔄 Retry", key=f"retry_{job.id}"):
                            # Move back to queue
                            update_job_status(job.id, "queued")
                            st.success("Job moved back to queue!")
                            st.rerun()

                    st.markdown("---")
        else:
            st.info("No failed applications.")

    with tab4:
        st.markdown("### 📊 All Jobs Overview")

        # Get all jobs
        all_jobs = get_all_jobs()

        if all_jobs:
            # Create a simple table view
            job_data = []
            for job in all_jobs:
                job_data.append({
                    "Title": job.title,
                    "Company": job.company,
                    "Location": job.location,
                    "Score": f"{job.score:.2f}",
                    "Status": job.status.title(),
                    "Created": job.created_at.strftime('%Y-%m-%d')
                })

            import pandas as pd
            df = pd.DataFrame(job_data)
            st.dataframe(df, width='stretch')
        else:
            st.info("No jobs found. Start by running a job search!")


def main():
    """Main application entry point"""
    # Initialize
    cfg = _init()
    st.session_state.config = cfg
    
    # Apply styling
    apply_custom_css()
    
    # Render header
    render_main_header()
    
    # Navigation
    if "page" not in st.session_state:
        st.session_state.page = "dashboard"
    
    # Sidebar navigation
    with st.sidebar:
        st.markdown("### 🧭 Navigation")
        
        pages = {
            "📊 Dashboard": "dashboard",
            "🔍 Job Search": "search",
            "📋 Job Status": "status",
            "🚀 Batch Apply": "batch_apply",
            "📈 Reports": "reports",
            "⚙️ Settings": "settings"
        }
        
        for label, page_key in pages.items():
            if st.button(label, width='stretch',
                        type="primary" if st.session_state.page == page_key else "secondary"):
                st.session_state.page = page_key
                st.rerun()
    
    # Render current page
    if st.session_state.page == "dashboard":
        main_dashboard()
    elif st.session_state.page == "search":
        job_search_page()
    elif st.session_state.page == "status":
        job_status_page()
    elif st.session_state.page == "batch_apply":
        batch_application_page()
    elif st.session_state.page == "reports":
        reports_dashboard_page()
    elif st.session_state.page == "settings":
        settings_page()


if __name__ == "__main__":
    main()
