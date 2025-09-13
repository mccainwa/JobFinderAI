"""
Enhanced Batch Application System
AI-powered bulk job application processing with personalized cover letters
"""

import asyncio
import os
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timezone
import time

import streamlit as st
from sqlmodel import select

from core.database import get_session
from core.models import Job, ApplicationReport, BatchApplication, Doc
from core.utils import read_resume_text
from generate.cover_letter import draft_cover_letter
from generate.render_docx import render_cover_docx
from generate.answers import answer_question
from apply.autofill import run_batch_apply
from ui_components import render_progress_bar, render_job_card
from core.application_engine import BulletproofApplicationEngine


def batch_application_page():
    """Enhanced autonomous batch application page"""
    st.markdown("## 🚀 Autonomous Batch Application System")
    st.caption("Fully automated job application system that navigates websites, fills forms, and submits applications")

    # Check profile completeness first
    from enhanced_application_ai import validate_profile_for_applications

    profile_complete, issues = validate_profile_for_applications()

    if not profile_complete:
        st.error("❌ **Profile Incomplete**: Complete your profile before running batch applications")

        with st.expander("📋 Missing Information", expanded=True):
            st.markdown("**Please complete the following:**")
            for issue in issues:
                st.markdown(f"• {issue}")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("📝 Complete Profile in Settings", type="primary"):
                st.session_state.page = "settings"
                st.rerun()

        with col2:
            st.info("💡 A complete profile ensures accurate and professional job applications")

        return

    # Profile is complete - show application interface
    st.success("✅ **Profile Complete**: Ready for automated applications!")

    # Get queued jobs
    with get_session() as session:
        queued_jobs = session.exec(
            select(Job).where(Job.status.in_(["queued", "discovered"]))
            .order_by(Job.score.desc())
        ).all()

    if not queued_jobs:
        st.info("No jobs queued for application. Go to Job Search to find jobs first.")
        return
    
    # Batch configuration
    st.markdown("### ⚙️ Batch Configuration")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        max_applications = st.slider(
            "Max applications per batch",
            min_value=1,
            max_value=min(20, len(queued_jobs)),
            value=min(5, len(queued_jobs))
        )
    
    with col2:
        # Autonomous application settings
        st.markdown("**� Autonomous Application Settings**")
        headless_mode = st.checkbox("Headless mode (no browser window)", value=False,
                                   help="Run browser in background for faster processing")
        auto_submit = st.checkbox("Auto-submit applications", value=True,
                                 help="Automatically submit applications after filling")

    with col3:
        # Additional automation settings
        st.markdown("**🤖 AI Content Settings**")
        generate_covers = st.checkbox("Generate personalized cover letters", value=True,
                                     help="Create custom cover letters for each job")
        ai_responses = st.checkbox("Use AI for application questions", value=True,
                                  help="Automatically answer application questions")
    
    # Show jobs to be processed
    st.markdown(f"### 📋 Jobs Ready for Application ({len(queued_jobs)})")
    
    jobs_to_process = queued_jobs[:max_applications]
    
    for i, job in enumerate(jobs_to_process):
        with st.expander(f"{i+1}. {job.company} - {job.title} (Score: {job.score:.2f})"):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.markdown(f"**Location:** {job.location or 'Not specified'}")
                st.markdown(f"**Source:** {job.source}")
                st.markdown(f"**URL:** {job.url}")
                
                if job.jd_text:
                    st.text_area(
                        "Job Description Preview",
                        job.jd_text[:500] + "..." if len(job.jd_text) > 500 else job.jd_text,
                        height=100,
                        key=f"jd_preview_{job.id}"
                    )
            
            with col2:
                if st.button(f"Remove from batch", key=f"remove_{job.id}"):
                    with get_session() as session:
                        job_to_update = session.get(Job, job.id)
                        if job_to_update:
                            job_to_update.status = "discovered"
                            session.add(job_to_update)
                            session.commit()
                    st.rerun()
    
    # Batch processing controls
    st.markdown("### 🎯 Start Batch Processing")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        if st.button("🚀 Start Batch Application", type="primary", use_container_width=True):
            st.session_state.batch_processing = True
            st.session_state.batch_jobs = [job.id for job in jobs_to_process]
            st.session_state.batch_settings = {
                "application_mode": "🚀 Autonomous (Full Automation)",
                "headless_mode": headless_mode,
                "auto_submit": auto_submit,
                "generate_covers": generate_covers,
                "ai_responses": ai_responses
            }
            st.rerun()
    
    with col2:
        if st.button("📊 View Previous Batches", use_container_width=True):
            show_batch_history()
    
    # Process batch if started
    if st.session_state.get("batch_processing", False):
        settings = st.session_state.get("batch_settings", {})
        job_ids = st.session_state.get("batch_jobs", [])

        # Get job objects
        with get_session() as session:
            jobs = [session.get(Job, job_id) for job_id in job_ids]
            jobs = [job for job in jobs if job]  # Filter out None values

        # Always use autonomous mode
        asyncio.run(process_autonomous_applications(jobs, settings))


def process_batch_applications():
    """Process batch applications with real-time progress"""
    st.markdown("### 🔄 Processing Applications...")
    
    job_ids = st.session_state.get("batch_jobs", [])
    settings = st.session_state.get("batch_settings", {})
    
    if not job_ids:
        st.error("No jobs to process")
        st.session_state.batch_processing = False
        return
    
    # Create batch record
    batch_id = create_batch_record(job_ids, settings)
    
    # Progress tracking
    progress_container = st.container()
    status_container = st.container()
    
    with progress_container:
        progress_bar = st.progress(0)
        status_text = st.empty()
    
    # Process each job
    completed = 0
    failed = 0
    
    for i, job_id in enumerate(job_ids):
        with get_session() as session:
            job = session.get(Job, job_id)
            if not job:
                continue
        
        # Update progress
        progress = (i + 1) / len(job_ids)
        progress_bar.progress(progress)
        status_text.text(f"Processing {i+1}/{len(job_ids)}: {job.company} - {job.title}")
        
        # Process single application
        success = process_single_application(job, settings, status_container)
        
        if success:
            completed += 1
            update_job_status_in_db(job_id, "completed")
        else:
            failed += 1
            update_job_status_in_db(job_id, "failed")
        
        # Pause between applications if enabled
        if settings.get("pause_between", True) and i < len(job_ids) - 1:
            with status_container:
                st.info("⏸️ Pausing between applications... Click Continue to proceed.")
                if st.button("Continue to Next Application", key=f"continue_{i}"):
                    continue
            st.stop()
    
    # Complete batch processing
    complete_batch_record(batch_id, completed, failed)
    
    # Show results
    st.success(f"✅ Batch processing complete! Completed: {completed}, Failed: {failed}")
    
    # Reset state
    st.session_state.batch_processing = False
    if "batch_jobs" in st.session_state:
        del st.session_state.batch_jobs
    if "batch_settings" in st.session_state:
        del st.session_state.batch_settings


def process_single_application(job: Job, settings: Dict, status_container) -> bool:
    """Process a single job application with AI enhancement"""
    try:
        cfg = st.session_state.config
        
        with status_container:
            st.markdown(f"### 🎯 Processing: {job.company} - {job.title}")
            
            # Step 1: Generate cover letter if enabled
            cover_path = None
            if settings.get("generate_covers", True):
                with st.spinner("📝 Generating personalized cover letter..."):
                    cover_path = generate_cover_letter_for_job(job, cfg)
                    if cover_path:
                        st.success("✅ Cover letter generated")
                    else:
                        st.warning("⚠️ Cover letter generation failed")
            
            # Step 2: Prepare files
            files = prepare_application_files(job, cfg, cover_path)
            
            # Step 3: Generate AI responses if enabled
            ai_answers = {}
            if settings.get("ai_responses", True):
                with st.spinner("🤖 Preparing AI responses for application prompts..."):
                    ai_answers = generate_ai_responses_for_job(job, cfg)
                    st.success(f"✅ Generated {len(ai_answers)} AI responses")
            
            # Step 4: Run application automation
            with st.spinner("🚀 Filling out application form..."):
                success = run_application_automation(job, cfg, files, ai_answers, settings)
                
                if success:
                    st.success("✅ Application submitted successfully!")
                    return True
                else:
                    st.error("❌ Application failed")
                    return False
    
    except Exception as e:
        with status_container:
            st.error(f"❌ Error processing application: {str(e)}")
        return False


def generate_cover_letter_for_job(job: Job, cfg: Dict[str, Any]) -> Optional[str]:
    """Generate personalized cover letter for a job"""
    try:
        resume_path = cfg.get("docs", {}).get("resume_current", "data/resume/current.pdf")
        resume_text = read_resume_text(resume_path)
        
        provider = cfg.get("ai", {}).get("provider", "ollama")
        model = cfg.get("ai", {}).get("model", "llama3")
        api_env = cfg.get("ai", {}).get("openai_api_key_env", "OPENAI_API_KEY")
        
        # Generate cover letter
        cover_text = asyncio.run(
            draft_cover_letter(
                resume_text,
                job.jd_text,
                cfg.get("profile", {}),
                provider,
                model,
                api_env,
                company=job.company,
                role=job.title
            )
        )
        
        # Render to DOCX
        out_dir = cfg.get("docs", {}).get("output_dir", "data/docs")
        template_path = os.path.join("generate", "templates", "cover_base.docx.j2")
        cover_path = render_cover_docx(cover_text, out_dir, job.company, job.title, template_path)
        
        # Record in database
        with get_session() as session:
            doc = Doc(
                job_id=job.id,
                kind="cover",
                path=cover_path,
                ai_generated=True,
                created_at=datetime.utcnow()
            )
            session.add(doc)
            session.commit()
        
        return cover_path
    
    except Exception as e:
        print(f"Cover letter generation failed: {e}")
        return None


def generate_ai_responses_for_job(job: Job, cfg: Dict[str, Any]) -> Dict[str, str]:
    """Generate AI responses for common application prompts"""
    try:
        resume_path = cfg.get("docs", {}).get("resume_current", "data/resume/current.pdf")
        resume_text = read_resume_text(resume_path)
        
        # Common application questions
        common_questions = [
            "Why are you interested in this position?",
            "Why do you want to work for our company?",
            "What makes you a good fit for this role?",
            "Describe your relevant experience.",
            "What are your salary expectations?",
            "When can you start?",
            "Do you have any questions for us?"
        ]
        
        ai_responses = {}
        
        for question in common_questions:
            try:
                response = asyncio.run(
                    answer_question(question, resume_text, job.jd_text, cfg)
                )
                ai_responses[question] = response
            except Exception:
                ai_responses[question] = "I'd be happy to discuss this during the interview."
        
        return ai_responses
    
    except Exception as e:
        print(f"AI response generation failed: {e}")
        return {}


def prepare_application_files(job: Job, cfg: Dict[str, Any], cover_path: Optional[str]) -> Dict[str, str]:
    """Prepare files for application"""
    files = {}
    
    # Resume
    resume_path = cfg.get("docs", {}).get("resume_current", "data/resume/current.pdf")
    if os.path.exists(resume_path):
        files["resume"] = resume_path
    
    # Cover letter
    if cover_path and os.path.exists(cover_path):
        files["cover"] = cover_path
    
    return files


def run_application_automation(job: Job, cfg: Dict[str, Any], files: Dict[str, str], 
                             ai_answers: Dict[str, str], settings: Dict) -> bool:
    """Run the actual application automation"""
    try:
        # Prepare job payload
        jobs_payload = [{
            "id": job.id,
            "url": job.url,
            "company": job.company,
            "title": job.title,
            "score": job.score or 0.0,
            "jd_text": job.jd_text
        }]
        
        # Update config for this run
        run_cfg = dict(cfg)
        run_cfg["apply"]["pause_before_submit"] = not settings.get("auto_submit", False)
        
        # Run batch apply
        results = run_batch_apply(
            jobs_payload,
            run_cfg,
            cfg.get("profile", {}),
            files,
            ai_answers
        )
        
        # Check results
        for job_id, status in results:
            if status == "applied":
                return True
        
        return False
    
    except Exception as e:
        print(f"Application automation failed: {e}")
        return False


def create_batch_record(job_ids: List[int], settings: Dict) -> int:
    """Create a batch application record"""
    with get_session() as session:
        batch = BatchApplication(
            name=f"Batch {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            job_urls=[],  # Will be populated later
            status="processing",
            total_jobs=len(job_ids),
            completed_jobs=0,
            failed_jobs=0,
            settings=settings,
            created_at=datetime.utcnow(),
            started_at=datetime.utcnow()
        )
        session.add(batch)
        session.commit()
        session.refresh(batch)
        return batch.id


def complete_batch_record(batch_id: int, completed: int, failed: int):
    """Complete a batch application record"""
    with get_session() as session:
        batch = session.get(BatchApplication, batch_id)
        if batch:
            batch.status = "completed"
            batch.completed_jobs = completed
            batch.failed_jobs = failed
            batch.completed_at = datetime.utcnow()
            session.add(batch)
            session.commit()


def update_job_status_in_db(job_id: int, status: str):
    """Update job status in database"""
    with get_session() as session:
        job = session.get(Job, job_id)
        if job:
            job.status = status
            job.updated_at = datetime.utcnow()
            if status == "completed":
                job.applied_at = datetime.utcnow()
            session.add(job)
            session.commit()


async def process_autonomous_applications(jobs: List[Job], settings: Dict[str, Any]):
    """Process applications using autonomous web automation"""
    st.markdown("## 🚀 Autonomous Application Processing")

    # Load profile data
    from utils import load_config
    config = load_config()

    # Get profile data from database
    from models import Profile
    with get_session() as session:
        profile_obj = session.get(Profile, 1)
        if not profile_obj:
            st.error("❌ No profile found. Please complete your profile in Settings.")
            return

        profile_data = profile_obj.profile_json

    # Initialize bulletproof engine
    engine = BulletproofApplicationEngine()

    # Progress tracking
    progress_bar = st.progress(0)
    status_text = st.empty()
    log_container = st.container()

    completed = 0
    failed = 0

    for i, job in enumerate(jobs):
        progress = (i + 1) / len(jobs)
        progress_bar.progress(progress)
        status_text.text(f"Processing {i+1}/{len(jobs)}: {job.company} - {job.title}")

        with log_container:
            st.markdown(f"### 🎯 Application {i+1}: {job.company} - {job.title}")

            # Update job status to processing
            with get_session() as session:
                job_obj = session.get(Job, job.id)
                if job_obj:
                    job_obj.status = "processing"
                    job_obj.updated_at = datetime.now(timezone.utc)
                    session.add(job_obj)
                    session.commit()

            try:
                # Apply to job using autonomous engine
                result = await engine.apply_to_job(job.url, job.title, job.company)

                if result.get("success"):
                    st.success(f"✅ **Application Submitted Successfully!**")
                    st.success(f"🎉 Applied to {job.title} at {job.company}")

                    # Show application log
                    if result.get("log"):
                        with st.expander("📋 Application Log"):
                            for log_entry in result["log"]:
                                st.text(log_entry)

                    # Update job status to completed
                    with get_session() as session:
                        job_obj = session.get(Job, job.id)
                        if job_obj:
                            job_obj.status = "completed"
                            job_obj.applied_at = datetime.now(timezone.utc)
                            job_obj.updated_at = datetime.now(timezone.utc)
                            session.add(job_obj)
                            session.commit()
                    completed += 1

                else:
                    st.error(f"❌ **Application Failed**")
                    st.error(f"Error: {result.get('error', 'Unknown error')}")

                    # Show application log for debugging
                    if result.get("log"):
                        with st.expander("📋 Application Log (Debug)"):
                            for log_entry in result["log"]:
                                st.text(log_entry)

                    # Update job status to failed
                    with get_session() as session:
                        job_obj = session.get(Job, job.id)
                        if job_obj:
                            job_obj.status = "failed"
                            job_obj.updated_at = datetime.now(timezone.utc)
                            session.add(job_obj)
                            session.commit()
                    failed += 1

            except Exception as e:
                st.error(f"❌ **Critical Error**: {str(e)}")
                with get_session() as session:
                    job_obj = session.get(Job, job.id)
                    if job_obj:
                        job_obj.status = "failed"
                        job_obj.updated_at = datetime.now(timezone.utc)
                        session.add(job_obj)
                        session.commit()
                failed += 1

            # Add delay between applications if not in headless mode
            if not settings.get("headless_mode", False) and i < len(jobs) - 1:
                st.info("⏳ Waiting 5 seconds before next application...")
                time.sleep(5)

    # Final summary
    progress_bar.progress(1.0)
    status_text.text("✅ Batch processing completed!")

    st.markdown("## 📊 Final Results")
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("✅ Successful Applications", completed)
    with col2:
        st.metric("❌ Failed Applications", failed)
    with col3:
        success_rate = (completed / len(jobs)) * 100 if jobs else 0
        st.metric("📈 Success Rate", f"{success_rate:.1f}%")

    if completed > 0:
        st.success(f"🎉 **Congratulations!** Successfully submitted {completed} job applications autonomously!")
        st.info("📧 Check your email for application confirmations from companies.")

    if failed > 0:
        st.warning(f"⚠️ {failed} applications failed. Check the logs above for details.")
        st.info("💡 **Tip**: Failed applications often occur due to missing credentials or site changes. Update your profile and try again.")


def show_batch_history():
    """Show previous batch application history"""
    with get_session() as session:
        batches = session.exec(
            select(BatchApplication).order_by(BatchApplication.created_at.desc()).limit(10)
        ).all()
    
    if batches:
        st.markdown("### 📊 Recent Batch Applications")
        
        for batch in batches:
            with st.expander(f"{batch.name} - {batch.status.title()}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Total Jobs", batch.total_jobs)
                with col2:
                    st.metric("Completed", batch.completed_jobs)
                with col3:
                    st.metric("Failed", batch.failed_jobs)
                
                st.markdown(f"**Started:** {batch.started_at}")
                if batch.completed_at:
                    st.markdown(f"**Completed:** {batch.completed_at}")
    else:
        st.info("No batch history found.")
