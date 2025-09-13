"""
Settings and Configuration Page
Professional settings interface for the Job-Finder application
"""

import streamlit as st
import yaml
import os
from typing import Dict, Any, List
from datetime import datetime, timezone

from core.database import get_session
from core.models import Profile
from apply.autofill import clear_login_state
# from enhanced_application_ai import validate_profile_for_applications


def settings_page():
    """Main settings page with organized configuration sections"""
    st.markdown("## ⚙️ Settings & Configuration")
    
    cfg = st.session_state.config
    
    # Settings tabs
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "👤 Profile", "📄 Resume", "🎯 Job Preferences", "🤖 AI Configuration",
        "🚀 Application Settings", "🔧 System Settings"
    ])
    
    with tab1:
        render_profile_settings(cfg)

    with tab2:
        render_resume_management(cfg)

    with tab3:
        render_job_preferences(cfg)

    with tab4:
        render_ai_configuration(cfg)

    with tab5:
        render_application_settings(cfg)

    with tab6:
        render_system_settings(cfg)


def render_profile_settings(cfg: Dict[str, Any]):
    """Render comprehensive profile settings section"""
    st.markdown("### 👤 Complete Profile Setup")

    # Load existing profile data
    with get_session() as session:
        profile_obj = session.get(Profile, 1)
        existing_data = profile_obj.profile_json if profile_obj else {}

    # Merge with config data
    profile_data = {**cfg.get("profile", {}), **existing_data}

    # Check profile completeness
    is_complete, issues = validate_profile_for_applications()

    # Progress indicator
    required_sections = ["personal_info", "experience", "education", "skills", "preferences"]
    completed_sections = sum(1 for section in required_sections if profile_data.get(section))
    progress = completed_sections / len(required_sections)

    st.progress(progress, text=f"Profile Completion: {int(progress * 100)}%")

    if progress < 1.0:
        st.warning("⚠️ **Profile Incomplete**: Complete your profile for better job applications")
        with st.expander("📋 Missing Information", expanded=False):
            for issue in issues:
                st.markdown(f"• {issue}")
    else:
        st.success("✅ **Profile Complete**: Ready for professional job applications!")

    # Profile setup sections
    profile_tab1, profile_tab2, profile_tab3, profile_tab4, profile_tab5 = st.tabs([
        "👤 Personal Info", "💼 Experience", "🎓 Education", "🛠️ Skills", "📋 Preferences"
    ])

    with profile_tab1:
        personal_info = render_personal_info_section(profile_data.get("personal_info", {}))

    with profile_tab2:
        experience = render_experience_section(profile_data.get("experience", []))

    with profile_tab3:
        education = render_education_section(profile_data.get("education", []))

    with profile_tab4:
        skills = render_skills_section(profile_data.get("skills", {}))

    with profile_tab5:
        preferences = render_application_preferences(profile_data.get("preferences", {}))

    # Autofill from resume button
    st.markdown("---")
    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("🤖 Auto-fill from Resume", type="secondary", help="Extract information from your resume to auto-fill profile"):
            try:
                autofilled_data = autofill_profile_from_resume(cfg)
                if autofilled_data:
                    # Update session state with autofilled data
                    st.session_state.autofilled_profile = autofilled_data
                    st.success("✅ Profile auto-filled from resume! Review and edit as needed.")
                    st.rerun()
                else:
                    st.warning("⚠️ Could not extract enough information from resume for auto-fill")
            except Exception as e:
                st.error(f"❌ Auto-fill failed: {str(e)}")

    with col2:
        if st.button("🔄 Reset Profile", type="secondary", help="Clear all profile data"):
            if st.session_state.get("confirm_reset", False):
                # Clear profile data
                st.session_state.autofilled_profile = None
                st.success("✅ Profile reset successfully!")
                st.rerun()
            else:
                st.session_state.confirm_reset = True
                st.warning("⚠️ Click again to confirm reset")

    with col3:
        if st.session_state.get("autofilled_profile"):
            st.info("📝 Auto-filled data loaded - review and edit as needed")

    # Save profile data
    if st.button("💾 Save Complete Profile", type="primary", key="save_profile_btn"):
        try:
            updated_profile = {
                "personal_info": personal_info,
                "experience": experience,
                "education": education,
                "skills": skills,
                "preferences": preferences,
                "last_updated": datetime.now(timezone.utc).isoformat(),
                "completion_status": progress
            }

            save_profile_data(updated_profile)

            # Also update the config
            cfg["profile"] = updated_profile
            save_config(cfg)

            st.success("✅ Profile saved successfully!")
            st.rerun()

        except Exception as e:
            st.error(f"❌ Failed to save profile: {str(e)}")
            import traceback
            st.code(traceback.format_exc())
    
    # EEO Information
    st.markdown("### 📋 EEO Self-Identification (Optional)")
    st.caption("This information is stored locally only and used for application forms that require it.")
    
    eeo = profile_data.get("eeo_self_identification", {})
    
    col1, col2 = st.columns(2)
    
    with col1:
        veteran_status = st.selectbox(
            "Veteran Status",
            ["I am not a protected veteran", "I am a protected veteran", "I don't wish to answer"],
            index=0
        )
        
        disability_status = st.selectbox(
            "Disability Status",
            ["No, I do not have a disability", "Yes, I have a disability", "I don't wish to answer"],
            index=0
        )
    
    with col2:
        gender = st.selectbox(
            "Gender",
            ["Male", "Female", "Non-binary", "I don't wish to answer"],
            index=0
        )
        
        race = st.selectbox(
            "Race/Ethnicity",
            ["White", "Black or African American", "Hispanic or Latino", "Asian", "Native American", "Two or more races", "I don't wish to answer"],
            index=6
        )
    
    if st.button("💾 Save Profile Settings", type="primary"):
        updated_profile = {
            "name": name,
            "email": email,
            "phone": phone,
            "location": location,
            "work_auth": work_auth,
            "links": {
                "linkedin": linkedin,
                "github": github,
                "website": website,
                "portfolio": portfolio
            },
            "eeo_self_identification": {
                "veteran_status": veteran_status,
                "disability_status": disability_status,
                "gender": gender,
                "race": race
            }
        }
        
        save_config_section(cfg, "profile", updated_profile)
        st.success("✅ Profile settings saved successfully!")


def render_resume_management(cfg: Dict[str, Any]):
    """Render resume management section"""
    st.markdown("### 📄 Resume Management")

    # Current resume info
    current_resume_path = cfg.get("docs", {}).get("resume_current", "data/resume/current.pdf")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.markdown("**Current Resume:**")

        if os.path.exists(current_resume_path):
            # Get file info
            file_stat = os.stat(current_resume_path)
            file_size = file_stat.st_size / 1024  # KB
            modified_time = datetime.fromtimestamp(file_stat.st_mtime)

            st.success(f"✅ Resume found: {os.path.basename(current_resume_path)}")
            st.info(f"📊 Size: {file_size:.1f} KB | Modified: {modified_time.strftime('%Y-%m-%d %H:%M')}")

            # Preview resume content
            if st.button("👁️ Preview Resume"):
                try:
                    with st.expander("📄 Resume Preview", expanded=True):
                        # Show PDF preview
                        if current_resume_path.lower().endswith('.pdf'):
                            # Read PDF file as bytes for display
                            with open(current_resume_path, "rb") as pdf_file:
                                pdf_bytes = pdf_file.read()

                            # Display PDF using streamlit's built-in PDF viewer
                            st.markdown("**PDF Preview:**")

                            # Create download button for the PDF
                            st.download_button(
                                label="📥 Download Resume",
                                data=pdf_bytes,
                                file_name=os.path.basename(current_resume_path),
                                mime="application/pdf"
                            )

                            # Display PDF content (Streamlit will render it)
                            st.markdown("**Resume Content:**")

                            # Also show text extraction for verification
                            from utils import read_resume_text
                            resume_text = read_resume_text(current_resume_path)

                            # Show first 500 characters as text preview
                            preview_text = resume_text[:500]
                            if len(resume_text) > 500:
                                preview_text += "..."

                            st.text_area(
                                "Extracted Text (for AI processing)",
                                value=preview_text,
                                height=200,
                                disabled=True,
                                help="This is the text extracted from your PDF that the AI uses for analysis"
                            )

                            st.info(f"📊 Total extracted characters: {len(resume_text)}")
                        else:
                            # For non-PDF files, show text content
                            from utils import read_resume_text
                            resume_text = read_resume_text(current_resume_path)

                            st.text_area(
                                "Resume Content",
                                value=resume_text,
                                height=400,
                                disabled=True
                            )

                            st.info(f"📊 Total characters: {len(resume_text)}")

                        # Show AI analysis if available
                        with get_session() as session:
                            profile = session.get(Profile, 1)
                            if profile and profile.resume_analysis:
                                st.markdown("**AI Analysis:**")
                                analysis = profile.resume_analysis

                                col1, col2 = st.columns(2)
                                with col1:
                                    if "suggested_job_titles" in analysis:
                                        st.markdown("*Suggested Job Titles:*")
                                        for title in analysis["suggested_job_titles"][:5]:
                                            st.markdown(f"• {title}")

                                with col2:
                                    if "technical_skills" in analysis:
                                        st.markdown("*Technical Skills:*")
                                        for skill in analysis["technical_skills"][:5]:
                                            st.markdown(f"• {skill}")

                except Exception as e:
                    st.error(f"Failed to read resume: {e}")
        else:
            st.warning(f"⚠️ Resume not found at: {current_resume_path}")

    with col2:
        st.markdown("**Actions:**")

        # Upload new resume
        uploaded_file = st.file_uploader(
            "Upload New Resume",
            type=['pdf', 'docx', 'txt'],
            help="Upload a PDF, DOCX, or TXT file"
        )

        if uploaded_file is not None:
            # Create resume directory if it doesn't exist
            resume_dir = os.path.dirname(current_resume_path)
            os.makedirs(resume_dir, exist_ok=True)

            # Save the uploaded file
            with open(current_resume_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            st.success(f"✅ Resume uploaded successfully!")
            st.info("The new resume will be used for AI analysis and job matching.")

            # Clear any existing AI analysis
            with get_session() as session:
                profile = session.get(Profile, 1)
                if profile:
                    profile.resume_analysis = None
                    profile.suggested_job_titles = []
                    profile.suggested_keywords = []
                    profile.last_updated = datetime.utcnow()
                    session.add(profile)
                    session.commit()

            st.rerun()

        # Resume path configuration
        st.markdown("**Resume Path:**")
        new_resume_path = st.text_input(
            "Resume File Path",
            value=current_resume_path,
            help="Path to your resume file"
        )

        if new_resume_path != current_resume_path:
            if st.button("💾 Update Resume Path"):
                # Update config
                docs_config = cfg.get("docs", {})
                docs_config["resume_current"] = new_resume_path
                save_config_section(cfg, "docs", docs_config)
                st.success("✅ Resume path updated!")
                st.rerun()

    # Resume analysis section
    st.markdown("### 🤖 AI Resume Analysis")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔄 Re-analyze Resume with AI", type="primary"):
            if os.path.exists(current_resume_path):
                with st.spinner("🤖 Analyzing resume with AI..."):
                    try:
                        from ai_job_search import analyze_resume_with_ai
                        from utils import read_resume_text

                        resume_text = read_resume_text(current_resume_path)
                        analysis = asyncio.run(analyze_resume_with_ai(resume_text, cfg))

                        # Save analysis to database
                        with get_session() as session:
                            profile = session.get(Profile, 1)
                            if not profile:
                                profile = Profile(
                                    id=1,
                                    profile_json=cfg.get("profile", {}),
                                    preferences_json=cfg.get("preferences", {})
                                )

                            profile.resume_analysis = analysis
                            profile.suggested_job_titles = analysis.get("suggested_job_titles", [])
                            profile.suggested_keywords = analysis.get("preferred_keywords", [])
                            profile.last_updated = datetime.utcnow()
                            session.add(profile)
                            session.commit()

                        st.success("✅ Resume analysis completed!")
                        st.rerun()

                    except Exception as e:
                        st.error(f"❌ Resume analysis failed: {e}")
            else:
                st.error("❌ Please upload a resume first")

    with col2:
        # Show current analysis status
        with get_session() as session:
            profile = session.get(Profile, 1)
            if profile and profile.resume_analysis:
                last_updated = profile.last_updated or datetime.utcnow()
                st.info(f"📊 Last analyzed: {last_updated.strftime('%Y-%m-%d %H:%M')}")
            else:
                st.warning("⚠️ Resume not yet analyzed")

    # Tips section
    st.markdown("### 💡 Resume Tips")
    st.info("""
    **For best AI analysis results:**
    • Use a clear, well-formatted resume
    • Include specific technical skills and tools
    • Mention years of experience and job titles
    • List relevant projects and achievements
    • Keep the format consistent (PDF recommended)
    """)


import asyncio
from datetime import datetime
from core.database import get_session
from core.models import Profile


def get_available_ollama_models() -> List[str]:
    """Get list of available Ollama models"""
    try:
        import httpx
        response = httpx.get("http://localhost:11434/api/tags", timeout=5.0)
        if response.status_code == 200:
            data = response.json()
            models = [model["name"] for model in data.get("models", [])]
            return sorted(models)
    except Exception:
        pass
    return []


def render_job_preferences(cfg: Dict[str, Any]):
    """Render job preferences section"""
    st.markdown("### 🎯 Job Search Preferences")
    
    prefs = cfg.get("preferences", {})
    
    # Work modes
    st.markdown("**Work Modes:**")
    work_modes = st.multiselect(
        "Preferred work arrangements",
        ["Remote", "Hybrid", "Onsite"],
        default=prefs.get("work_modes", ["Remote", "Hybrid"])
    )
    
    # Locations
    st.markdown("**Preferred Locations:**")
    locations_text = st.text_area(
        "Enter locations (one per line)",
        value="\n".join(prefs.get("locations", [])),
        height=100
    )
    locations = [loc.strip() for loc in locations_text.split("\n") if loc.strip()]
    
    # Job titles/roles
    st.markdown("**Target Job Titles:**")
    roles_text = st.text_area(
        "Enter job titles you're interested in (one per line)",
        value="\n".join(prefs.get("roles", [])),
        height=120
    )
    roles = [role.strip() for role in roles_text.split("\n") if role.strip()]
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Required Keywords:**")
        required_text = st.text_area(
            "Must-have skills/technologies",
            value="\n".join(prefs.get("keywords_required", [])),
            height=100,
            key="required_keywords"
        )
        keywords_required = [kw.strip() for kw in required_text.split("\n") if kw.strip()]
    
    with col2:
        st.markdown("**Nice-to-Have Keywords:**")
        nice_text = st.text_area(
            "Preferred skills/technologies",
            value="\n".join(prefs.get("keywords_nice", [])),
            height=100,
            key="nice_keywords"
        )
        keywords_nice = [kw.strip() for kw in nice_text.split("\n") if kw.strip()]
    
    # Exclusion keywords
    st.markdown("**Exclusion Keywords:**")
    exclude_text = st.text_area(
        "Keywords to avoid (one per line)",
        value="\n".join(prefs.get("keywords_exclude", [])),
        height=80
    )
    keywords_exclude = [kw.strip() for kw in exclude_text.split("\n") if kw.strip()]
    
    # Application settings
    col1, col2, col3 = st.columns(3)
    
    with col1:
        apply_threshold = st.slider(
            "Auto-apply threshold",
            min_value=0.0,
            max_value=1.0,
            value=float(prefs.get("apply_threshold", 0.7)),
            step=0.05,
            help="Jobs with scores above this threshold will be auto-queued"
        )
    
    with col2:
        max_apply_batch = st.slider(
            "Max applications per batch",
            min_value=1,
            max_value=20,
            value=int(prefs.get("max_apply_batch", 5))
        )
    
    with col3:
        st.markdown("**Priority Scoring:**")
        priority_ai = st.checkbox("Use AI for priority scoring", value=True)
    
    if st.button("💾 Save Job Preferences", type="primary"):
        updated_prefs = {
            "work_modes": work_modes,
            "locations": locations,
            "roles": roles,
            "keywords_required": keywords_required,
            "keywords_nice": keywords_nice,
            "keywords_exclude": keywords_exclude,
            "apply_threshold": apply_threshold,
            "max_apply_batch": max_apply_batch,
            "priority_ai": priority_ai
        }
        
        save_config_section(cfg, "preferences", updated_prefs)
        st.success("✅ Job preferences saved successfully!")


def render_ai_configuration(cfg: Dict[str, Any]):
    """Render AI configuration section"""
    st.markdown("### 🤖 AI Configuration")
    
    ai_config = cfg.get("ai", {})
    
    col1, col2 = st.columns(2)
    
    with col1:
        provider = st.selectbox(
            "AI Provider",
            ["ollama", "openai"],
            index=0 if ai_config.get("provider") == "ollama" else 1
        )
        
        if provider == "ollama":
            # Try to get available models from Ollama
            available_models = get_available_ollama_models()

            if available_models:
                current_model = ai_config.get("model", "llama3:latest")
                try:
                    current_index = available_models.index(current_model)
                except ValueError:
                    current_index = 0

                model = st.selectbox(
                    "Ollama Model",
                    available_models,
                    index=current_index,
                    help="Select from your installed Ollama models"
                )
                st.success(f"✅ Found {len(available_models)} installed models")
            else:
                # Fallback to manual input
                model = st.text_input(
                    "Ollama Model",
                    value=ai_config.get("model", "llama3:latest"),
                    help="Enter the model name (e.g., llama3:latest)"
                )
                st.warning("⚠️ Could not connect to Ollama to list models")

            st.info("💡 Make sure Ollama is running locally with the selected model.")
        else:
            model = st.selectbox(
                "OpenAI Model",
                ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo"],
                index=0
            )
            
            api_key_env = st.text_input(
                "API Key Environment Variable",
                value=ai_config.get("openai_api_key_env", "OPENAI_API_KEY")
            )
    
    with col2:
        st.markdown("**AI Features:**")
        
        enable_cover_letters = st.checkbox("Generate cover letters", value=True)
        enable_job_matching = st.checkbox("AI job matching", value=True)
        enable_response_generation = st.checkbox("Generate application responses", value=True)
        enable_resume_analysis = st.checkbox("Resume analysis", value=True)
        
        st.markdown("**Quality Settings:**")
        creativity = st.slider("AI Creativity", 0.0, 1.0, 0.3, 0.1, help="Higher values = more creative responses")
    
    # Test AI connection
    if st.button("🧪 Test AI Connection"):
        with st.spinner("Testing AI connection..."):
            test_ai_connection(provider, model, ai_config)
    
    if st.button("💾 Save AI Configuration", type="primary"):
        updated_ai = {
            "provider": provider,
            "model": model,
            "enable_cover_letters": enable_cover_letters,
            "enable_job_matching": enable_job_matching,
            "enable_response_generation": enable_response_generation,
            "enable_resume_analysis": enable_resume_analysis,
            "creativity": creativity
        }
        
        if provider == "openai":
            updated_ai["openai_api_key_env"] = api_key_env
        
        save_config_section(cfg, "ai", updated_ai)
        st.success("✅ AI configuration saved successfully!")


def render_application_settings(cfg: Dict[str, Any]):
    """Render application automation settings"""
    st.markdown("### 🚀 Application Automation Settings")
    
    apply_config = cfg.get("apply", {})
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Automation Behavior:**")
        
        pause_before_submit = st.checkbox(
            "Pause before submitting applications",
            value=apply_config.get("pause_before_submit", True),
            help="Allows manual review before final submission"
        )
        
        auto_screenshot = st.checkbox(
            "Take screenshots during application",
            value=apply_config.get("auto_screenshot", True),
            help="Saves screenshots for debugging failed applications"
        )
        
        retry_failed = st.checkbox(
            "Auto-retry failed applications",
            value=apply_config.get("retry_failed", False),
            help="Automatically retry applications that fail"
        )
        
        max_retries = st.slider(
            "Maximum retries per application",
            min_value=0,
            max_value=5,
            value=int(apply_config.get("max_retries", 2))
        )
    
    with col2:
        st.markdown("**Supported Platforms:**")
        
        whitelist_domains = apply_config.get("whitelist_domains", [])
        
        # Show current whitelisted domains
        st.markdown("**Currently Supported:**")
        for domain in whitelist_domains[:10]:  # Show first 10
            st.markdown(f"✅ {domain}")
        
        if len(whitelist_domains) > 10:
            st.markdown(f"... and {len(whitelist_domains) - 10} more")
        
        # Add custom domain
        st.markdown("**Add Custom Domain:**")
        new_domain = st.text_input("Domain to whitelist", placeholder="company.com")
        
        if st.button("Add Domain") and new_domain:
            if new_domain not in whitelist_domains:
                whitelist_domains.append(new_domain)
                save_config_section(cfg, "apply", {"whitelist_domains": whitelist_domains})
                st.success(f"Added {new_domain} to whitelist!")
                st.rerun()
    
    # Login credentials info
    st.markdown("### 🔐 Login Credentials")
    st.info("""
    **Environment Variables Required:**
    - `APPLY_EMAIL`: Your email for job applications
    - `APPLY_PASSWORD`: Primary password for job sites
    - `APPLY_PASSWORD2`: Secondary password (if needed)
    
    Set these in your `.env` file for security.
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔍 Check Credential Status"):
            check_credentials_status()
    
    with col2:
        if st.button("🗑️ Clear Login State"):
            clear_login_state(apply_config.get("keep_login_state_path", "data/state/chromium_state.json"))
            st.success("Login state cleared!")
    
    if st.button("💾 Save Application Settings", type="primary"):
        updated_apply = {
            "pause_before_submit": pause_before_submit,
            "auto_screenshot": auto_screenshot,
            "retry_failed": retry_failed,
            "max_retries": max_retries,
            "whitelist_domains": whitelist_domains
        }
        
        save_config_section(cfg, "apply", updated_apply)
        st.success("✅ Application settings saved successfully!")


def render_system_settings(cfg: Dict[str, Any]):
    """Render system and advanced settings"""
    st.markdown("### 🔧 System Settings")
    
    docs_config = cfg.get("docs", {})
    
    # Resume settings
    st.markdown("**Resume Configuration:**")
    
    current_resume = st.text_input(
        "Current Resume Path",
        value=docs_config.get("resume_current", "data/resume/current.pdf"),
        help="Path to your current resume file"
    )
    
    output_dir = st.text_input(
        "Documents Output Directory",
        value=docs_config.get("output_dir", "data/docs"),
        help="Directory where generated documents will be saved"
    )
    
    # Discovery settings
    st.markdown("**Job Discovery Settings:**")
    
    discovery_config = cfg.get("discovery", {})
    
    col1, col2 = st.columns(2)
    
    with col1:
        max_results = st.slider(
            "Max results per discovery run",
            min_value=50,
            max_value=1000,
            value=int(discovery_config.get("max_results_total", 300)),
            step=50
        )
        
        days_back = st.slider(
            "Job posting recency (days)",
            min_value=1,
            max_value=180,
            value=int(discovery_config.get("days_back", 45)),
            step=5
        )
    
    with col2:
        use_google_cse = st.checkbox(
            "Use Google Custom Search",
            value=discovery_config.get("use_google_cse", False),
            help="Requires GOOGLE_CSE_CX and GOOGLE_CSE_API_KEY environment variables"
        )
        
        cse_daily_cap = st.slider(
            "Google CSE daily limit",
            min_value=50,
            max_value=500,
            value=int(discovery_config.get("cse_daily_cap", 120)),
            step=10
        )
    
    # Data management
    st.markdown("### 📊 Data Management")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📈 Export Data"):
            st.info("Data export functionality coming soon!")
    
    with col2:
        if st.button("🗑️ Clear Old Jobs"):
            st.info("Job cleanup functionality coming soon!")
    
    with col3:
        if st.button("🔄 Reset Database"):
            st.warning("Database reset functionality - use with caution!")
    
    if st.button("💾 Save System Settings", type="primary"):
        updated_docs = {
            "resume_current": current_resume,
            "output_dir": output_dir
        }
        
        updated_discovery = {
            "max_results_total": max_results,
            "days_back": days_back,
            "use_google_cse": use_google_cse,
            "cse_daily_cap": cse_daily_cap
        }
        
        save_config_section(cfg, "docs", updated_docs)
        save_config_section(cfg, "discovery", updated_discovery)
        st.success("✅ System settings saved successfully!")


def save_config_section(cfg: Dict[str, Any], section: str, data: Dict[str, Any]):
    """Save a configuration section to config.yaml"""
    cfg[section] = data

    with open("config.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, sort_keys=False, allow_unicode=True)


def save_config(cfg: Dict[str, Any]):
    """Save the complete configuration to config.yaml"""
    with open("config.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, sort_keys=False, allow_unicode=True)

    # Update session state
    st.session_state.config = cfg


def test_ai_connection(provider: str, model: str, ai_config: Dict[str, Any]):
    """Test AI connection and display results"""
    try:
        if provider == "ollama":
            # Test Ollama connection
            import httpx
            response = httpx.get("http://localhost:11434/api/tags", timeout=5.0)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m["name"] for m in models]
                if model in model_names:
                    st.success(f"✅ Ollama connection successful! Model '{model}' is available.")
                else:
                    st.warning(f"⚠️ Ollama is running but model '{model}' is not installed.")
                    st.info(f"Available models: {', '.join(model_names)}")
            else:
                st.error("❌ Could not connect to Ollama. Make sure it's running on localhost:11434")
        
        else:  # OpenAI
            try:
                import openai
            except ImportError:
                st.error("❌ OpenAI library not installed. Run: pip install openai")
                return

            api_key = os.getenv(ai_config.get("openai_api_key_env", "OPENAI_API_KEY"))
            if not api_key:
                st.error("❌ OpenAI API key not found in environment variables")
                return

            client = openai.OpenAI(api_key=api_key)
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "Hello, this is a test."}],
                max_tokens=10
            )
            st.success(f"✅ OpenAI connection successful! Model '{model}' is working.")
    
    except Exception as e:
        st.error(f"❌ AI connection failed: {str(e)}")


def check_credentials_status():
    """Check and display credential status"""
    email = os.getenv("APPLY_EMAIL")
    password1 = os.getenv("APPLY_PASSWORD")
    password2 = os.getenv("APPLY_PASSWORD2")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if email:
            st.success(f"✅ Email: {email[:3]}***@{email.split('@')[1] if '@' in email else 'unknown'}")
        else:
            st.error("❌ APPLY_EMAIL not set")
    
    with col2:
        if password1:
            st.success("✅ Primary password set")
        else:
            st.error("❌ APPLY_PASSWORD not set")
    
    with col3:
        if password2:
            st.success("✅ Secondary password set")
        else:
            st.warning("⚠️ APPLY_PASSWORD2 not set")


# Profile section functions
def render_personal_info_section(data: Dict[str, Any]) -> Dict[str, Any]:
    """Render personal information section"""
    st.markdown("#### 👤 Personal Information")

    col1, col2 = st.columns(2)

    with col1:
        first_name = st.text_input("First Name *", value=data.get("first_name", ""), key="profile_first_name")
        last_name = st.text_input("Last Name *", value=data.get("last_name", ""), key="profile_last_name")
        email = st.text_input("Email Address *", value=data.get("email", ""), key="profile_email")
        phone = st.text_input("Phone Number *", value=data.get("phone", ""), key="profile_phone")

    with col2:
        address_line1 = st.text_input("Address Line 1", value=data.get("address_line1", ""), key="profile_address1")
        city = st.text_input("City *", value=data.get("city", ""), key="profile_city")
        state = st.text_input("State/Province *", value=data.get("state", ""), key="profile_state")
        zip_code = st.text_input("ZIP/Postal Code", value=data.get("zip_code", ""), key="profile_zip")

    country = st.selectbox("Country *",
                          ["United States", "Canada", "United Kingdom", "Australia", "Other"],
                          index=0 if not data.get("country") else
                          ["United States", "Canada", "United Kingdom", "Australia", "Other"].index(data.get("country", "United States")),
                          key="profile_country")

    # Professional links
    st.markdown("**Professional Links:**")
    col3, col4 = st.columns(2)
    with col3:
        linkedin_url = st.text_input("LinkedIn Profile", value=data.get("linkedin_url", ""), key="profile_linkedin")
        github_url = st.text_input("GitHub Profile", value=data.get("github_url", ""), key="profile_github")
    with col4:
        portfolio_url = st.text_input("Portfolio Website", value=data.get("portfolio_url", ""), key="profile_portfolio")
        other_url = st.text_input("Other Professional URL", value=data.get("other_url", ""), key="profile_other")

    # Work authorization
    st.markdown("**Work Authorization:**")
    work_authorized = st.selectbox("Are you authorized to work in this country?",
                                  ["Yes", "No", "Require Sponsorship"],
                                  index=0 if not data.get("work_authorized") else
                                  ["Yes", "No", "Require Sponsorship"].index(data.get("work_authorized", "Yes")),
                                  key="profile_work_auth")

    visa_status = st.selectbox("Current Visa/Work Status",
                              ["Citizen", "Permanent Resident", "H1B", "F1 (OPT)", "Other", "Not Applicable"],
                              index=0 if not data.get("visa_status") else
                              ["Citizen", "Permanent Resident", "H1B", "F1 (OPT)", "Other", "Not Applicable"].index(data.get("visa_status", "Citizen")),
                              key="profile_visa")

    # Application credentials
    st.markdown("**Application Credentials:**")
    st.caption("Some job applications require login credentials to access the application form")

    col5, col6 = st.columns(2)
    with col5:
        application_email = st.text_input(
            "Application Email",
            value=data.get("application_email", data.get("email", "")),
            placeholder="your.email@example.com",
            help="Email used for job application logins (can be same as contact email)",
            key="profile_app_email"
        )

    with col6:
        application_password = st.text_input(
            "Application Password",
            value=data.get("application_password", ""),
            type="password",
            placeholder="Your application password",
            help="Password for job application portals (stored securely locally only)",
            key="profile_app_password"
        )

    return {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "phone": phone,
        "address_line1": address_line1,
        "city": city,
        "state": state,
        "zip_code": zip_code,
        "country": country,
        "linkedin_url": linkedin_url,
        "github_url": github_url,
        "portfolio_url": portfolio_url,
        "other_url": other_url,
        "work_authorized": work_authorized,
        "visa_status": visa_status,
        "application_email": application_email,
        "application_password": application_password
    }


def render_experience_section(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Render work experience section"""
    st.markdown("#### 💼 Work Experience")

    # Check for autofilled data
    autofilled_data = st.session_state.get("autofilled_profile", {})
    if autofilled_data and not data:
        data = autofilled_data.get("experience", [])

    # Add new experience button
    if st.button("➕ Add New Experience", key="add_exp_btn"):
        if "new_experience" not in st.session_state:
            st.session_state.new_experience = True

    experiences = []

    # Existing experiences
    for i, exp in enumerate(data):
        with st.expander(f"📋 {exp.get('title', 'Experience')} at {exp.get('company', 'Company')}", expanded=False):
            col1, col2 = st.columns(2)

            with col1:
                title = st.text_input(f"Job Title *", value=exp.get("title", ""), key=f"exp_title_{i}")
                company = st.text_input(f"Company *", value=exp.get("company", ""), key=f"exp_company_{i}")
                location = st.text_input(f"Location", value=exp.get("location", ""), key=f"exp_location_{i}")

            with col2:
                start_date = st.text_input(f"Start Date (MM/YYYY) *", value=exp.get("start_date", ""), key=f"exp_start_{i}")
                end_date = st.text_input(f"End Date (MM/YYYY)", value=exp.get("end_date", "Present"), key=f"exp_end_{i}")
                current_job = st.checkbox(f"Current Position", value=exp.get("current_job", False), key=f"exp_current_{i}")

            description = st.text_area(f"Job Description/Achievements *",
                                     value=exp.get("description", ""),
                                     height=100,
                                     key=f"exp_desc_{i}",
                                     help="Describe your responsibilities and achievements")

            experiences.append({
                "title": title,
                "company": company,
                "location": location,
                "start_date": start_date,
                "end_date": "Present" if current_job else end_date,
                "current_job": current_job,
                "description": description
            })

    # Add new experience form
    if st.session_state.get("new_experience", False):
        with st.expander("➕ Add New Experience", expanded=True):
            col1, col2 = st.columns(2)

            with col1:
                new_title = st.text_input("Job Title *", key="new_exp_title")
                new_company = st.text_input("Company *", key="new_exp_company")
                new_location = st.text_input("Location", key="new_exp_location")

            with col2:
                new_start = st.text_input("Start Date (MM/YYYY) *", key="new_exp_start")
                new_end = st.text_input("End Date (MM/YYYY)", value="Present", key="new_exp_end")
                new_current = st.checkbox("Current Position", key="new_exp_current")

            new_desc = st.text_area("Job Description/Achievements *",
                                   height=100,
                                   key="new_exp_desc")

            col_save, col_cancel = st.columns(2)
            with col_save:
                if st.button("💾 Save Experience", key="save_new_exp"):
                    if new_title and new_company and new_start and new_desc:
                        experiences.append({
                            "title": new_title,
                            "company": new_company,
                            "location": new_location,
                            "start_date": new_start,
                            "end_date": "Present" if new_current else new_end,
                            "current_job": new_current,
                            "description": new_desc
                        })
                        st.session_state.new_experience = False
                        st.rerun()
                    else:
                        st.error("Please fill in all required fields")

            with col_cancel:
                if st.button("❌ Cancel", key="cancel_new_exp"):
                    st.session_state.new_experience = False
                    st.rerun()

    return experiences


def render_education_section(data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Render education section"""
    st.markdown("#### 🎓 Education")

    # Check for autofilled data
    autofilled_data = st.session_state.get("autofilled_profile", {})
    if autofilled_data and not data:
        data = autofilled_data.get("education", [])

    # Add new education button
    if st.button("➕ Add New Education", key="add_edu_btn"):
        if "new_education" not in st.session_state:
            st.session_state.new_education = True

    education = []

    # Existing education
    for i, edu in enumerate(data):
        with st.expander(f"🎓 {edu.get('degree', 'Degree')} from {edu.get('school', 'School')}", expanded=False):
            col1, col2 = st.columns(2)

            with col1:
                school = st.text_input(f"School/University *", value=edu.get("school", ""), key=f"edu_school_{i}")
                degree = st.text_input(f"Degree *", value=edu.get("degree", ""), key=f"edu_degree_{i}")
                field = st.text_input(f"Field of Study", value=edu.get("field", ""), key=f"edu_field_{i}")

            with col2:
                start_year = st.text_input(f"Start Year", value=edu.get("start_year", ""), key=f"edu_start_{i}")
                end_year = st.text_input(f"End Year", value=edu.get("end_year", ""), key=f"edu_end_{i}")
                gpa = st.text_input(f"GPA (optional)", value=edu.get("gpa", ""), key=f"edu_gpa_{i}")

            achievements = st.text_area(f"Achievements/Honors",
                                      value=edu.get("achievements", ""),
                                      height=80,
                                      key=f"edu_achievements_{i}")

            education.append({
                "school": school,
                "degree": degree,
                "field": field,
                "start_year": start_year,
                "end_year": end_year,
                "gpa": gpa,
                "achievements": achievements
            })

    return education


def render_skills_section(data: Dict[str, Any]) -> Dict[str, Any]:
    """Render skills section"""
    st.markdown("#### 🛠️ Skills & Competencies")

    # Check for autofilled data
    autofilled_data = st.session_state.get("autofilled_profile", {})
    if autofilled_data and not data:
        data = autofilled_data.get("skills", {})

    col1, col2 = st.columns(2)

    with col1:
        technical_skills = st.text_area("Technical Skills *",
                                       value="\n".join(data.get("technical_skills", [])),
                                       height=100,
                                       key="skills_technical",
                                       help="One skill per line (e.g., Python, SQL, AWS)")

        certifications = st.text_area("Certifications",
                                     value="\n".join(data.get("certifications", [])),
                                     height=80,
                                     key="skills_certs",
                                     help="One certification per line")

    with col2:
        soft_skills = st.text_area("Soft Skills",
                                  value="\n".join(data.get("soft_skills", [])),
                                  height=100,
                                  key="skills_soft",
                                  help="One skill per line (e.g., Leadership, Communication)")

        languages = st.text_area("Languages",
                                value="\n".join(data.get("languages", [])),
                                height=80,
                                key="skills_languages",
                                help="Format: Language (Proficiency) e.g., Spanish (Fluent)")

    return {
        "technical_skills": [skill.strip() for skill in technical_skills.split('\n') if skill.strip()],
        "soft_skills": [skill.strip() for skill in soft_skills.split('\n') if skill.strip()],
        "certifications": [cert.strip() for cert in certifications.split('\n') if cert.strip()],
        "languages": [lang.strip() for lang in languages.split('\n') if lang.strip()]
    }


def render_application_preferences(data: Dict[str, Any]) -> Dict[str, Any]:
    """Render application preferences"""
    st.markdown("#### 📋 Application Preferences")

    # Check for autofilled data
    autofilled_data = st.session_state.get("autofilled_profile", {})
    if autofilled_data and not data:
        data = autofilled_data.get("preferences", {})

    col1, col2 = st.columns(2)

    with col1:
        salary_min = st.number_input("Minimum Salary ($)",
                                   value=data.get("salary_min", 0),
                                   min_value=0,
                                   step=5000,
                                   key="pref_salary")

        notice_period = st.selectbox("Notice Period",
                                   ["Immediate", "2 weeks", "1 month", "2 months", "3+ months"],
                                   index=1 if not data.get("notice_period") else
                                   ["Immediate", "2 weeks", "1 month", "2 months", "3+ months"].index(data.get("notice_period", "2 weeks")),
                                   key="pref_notice")

        remote_preference = st.selectbox("Remote Work Preference",
                                       ["Remote Only", "Hybrid", "On-site", "No Preference"],
                                       index=0 if not data.get("remote_preference") else
                                       ["Remote Only", "Hybrid", "On-site", "No Preference"].index(data.get("remote_preference", "Remote Only")),
                                       key="pref_remote")

    with col2:
        willing_to_relocate = st.selectbox("Willing to Relocate?",
                                         ["Yes", "No", "For the right opportunity"],
                                         index=1 if not data.get("willing_to_relocate") else
                                         ["Yes", "No", "For the right opportunity"].index(data.get("willing_to_relocate", "No")),
                                         key="pref_relocate")

        travel_willingness = st.selectbox("Travel Willingness",
                                        ["0%", "Up to 25%", "Up to 50%", "Up to 75%", "75%+"],
                                        index=0 if not data.get("travel_willingness") else
                                        ["0%", "Up to 25%", "Up to 50%", "Up to 75%", "75%+"].index(data.get("travel_willingness", "0%")),
                                        key="pref_travel")

        start_date = st.text_input("Earliest Start Date",
                                 value=data.get("start_date", "Immediate"),
                                 key="pref_start",
                                 help="e.g., Immediate, 01/15/2025")

    # Common application questions
    st.markdown("**Cover Letter Template:**")

    cover_letter_template = st.text_area("Cover Letter Template",
                                       value=data.get("cover_letter_template", ""),
                                       height=150,
                                       key="pref_cover_template",
                                       help="Template for cover letters. Use {company}, {position}, {your_name} as placeholders")

    return {
        "salary_min": salary_min,
        "notice_period": notice_period,
        "remote_preference": remote_preference,
        "willing_to_relocate": willing_to_relocate,
        "travel_willingness": travel_willingness,
        "start_date": start_date,
        "cover_letter_template": cover_letter_template
    }


def autofill_profile_from_resume(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Auto-fill profile data from resume using AI analysis"""
    try:
        from utils import read_resume_text

        # Get resume text
        resume_path = cfg.get("docs", {}).get("resume_current", "data/resume/current.pdf")
        if not os.path.exists(resume_path):
            st.error("❌ Resume not found. Please upload a resume first.")
            return None

        resume_text = read_resume_text(resume_path)

        # Use AI to extract profile information
        try:
            from ai_job_search import analyze_resume_with_ai
            import asyncio

            # Run AI analysis
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            analysis = loop.run_until_complete(analyze_resume_with_ai(resume_text, cfg))
            loop.close()
        except Exception as e:
            print(f"AI analysis failed, using fallback: {e}")
            # Fallback analysis
            analysis = {
                "technical_skills": ["Python", "SQL", "Data Analysis"],
                "soft_skills": ["Communication", "Problem Solving"],
                "suggested_job_titles": ["Data Scientist", "Software Engineer"],
                "experience": [],
                "education": []
            }

        # Extract personal information from resume text
        personal_info = extract_personal_info_from_resume(resume_text)

        # Extract experience information
        experience = extract_experience_from_resume(resume_text, analysis)

        # Extract education information
        education = extract_education_from_resume(resume_text, analysis)

        # Extract skills
        skills = {
            "technical_skills": analysis.get("technical_skills", []),
            "soft_skills": analysis.get("soft_skills", []),
            "certifications": [],
            "languages": []
        }

        # Set default preferences
        preferences = {
            "salary_min": 0,
            "notice_period": "2 weeks",
            "remote_preference": "Remote Only",
            "willing_to_relocate": "No",
            "travel_willingness": "0%",
            "start_date": "Immediate",
            "cover_letter_template": ""
        }

        return {
            "personal_info": personal_info,
            "experience": experience,
            "education": education,
            "skills": skills,
            "preferences": preferences,
            "autofilled": True,
            "autofill_timestamp": datetime.now(timezone.utc).isoformat()
        }

    except Exception as e:
        st.error(f"❌ Auto-fill failed: {str(e)}")
        return None


def extract_personal_info_from_resume(resume_text: str) -> Dict[str, Any]:
    """Extract personal information from resume text"""
    import re

    personal_info = {
        "first_name": "",
        "last_name": "",
        "email": "",
        "phone": "",
        "address_line1": "",
        "city": "",
        "state": "",
        "zip_code": "",
        "country": "United States",
        "linkedin_url": "",
        "github_url": "",
        "portfolio_url": "",
        "other_url": "",
        "work_authorized": "Yes",
        "visa_status": "Citizen"
    }

    # Extract email
    email_match = re.search(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', resume_text)
    if email_match:
        personal_info["email"] = email_match.group()

    # Extract phone number
    phone_patterns = [
        r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
        r'\+?1?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    ]
    for pattern in phone_patterns:
        phone_match = re.search(pattern, resume_text)
        if phone_match:
            personal_info["phone"] = phone_match.group()
            break

    # Extract name (first line often contains name)
    lines = resume_text.split('\n')
    for line in lines[:5]:  # Check first 5 lines
        line = line.strip()
        if line and not any(char in line for char in ['@', 'http', '(', ')', '|', 'Data', 'Engineer', 'Scientist']):
            # Likely a name line - should be mostly alphabetic
            if len(line.split()) >= 2 and all(part.replace('.', '').isalpha() or part in ['II', 'III', 'IV', 'Jr', 'Sr'] for part in line.split()):
                name_parts = line.split()
                personal_info["first_name"] = name_parts[0]
                # Handle middle names/suffixes
                if len(name_parts) == 2:
                    personal_info["last_name"] = name_parts[1]
                elif len(name_parts) >= 3:
                    # If last part is suffix (III, Jr, etc), use second-to-last as last name
                    if name_parts[-1] in ['II', 'III', 'IV', 'Jr', 'Sr']:
                        personal_info["last_name"] = name_parts[-2]
                    else:
                        personal_info["last_name"] = name_parts[-1]
                break

    # Extract LinkedIn URL
    linkedin_match = re.search(r'linkedin\.com/in/[\w-]+', resume_text, re.IGNORECASE)
    if linkedin_match:
        personal_info["linkedin_url"] = f"https://{linkedin_match.group()}"

    # Extract GitHub URL
    github_match = re.search(r'github\.com/[\w-]+', resume_text, re.IGNORECASE)
    if github_match:
        personal_info["github_url"] = f"https://{github_match.group()}"

    # Extract location (look for city, state patterns)
    location_patterns = [
        r'([A-Za-z\s]+),\s*([A-Z]{2})',  # City, ST
        r'([A-Za-z\s]+),\s*([A-Za-z\s]+)',  # City, State
    ]
    for pattern in location_patterns:
        location_match = re.search(pattern, resume_text)
        if location_match:
            personal_info["city"] = location_match.group(1).strip()
            personal_info["state"] = location_match.group(2).strip()
            break

    return personal_info


def extract_experience_from_resume(resume_text: str, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract work experience from resume text"""
    experience = []

    # Try to extract from AI analysis first
    if "experience" in analysis:
        return analysis["experience"]

    # Fallback: basic extraction
    # Look for common job title patterns
    lines = resume_text.split('\n')
    current_job = {}

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Look for job titles (often in caps or followed by company)
        if any(keyword in line.lower() for keyword in ['engineer', 'developer', 'scientist', 'manager', 'analyst', 'specialist']):
            if current_job:
                experience.append(current_job)

            current_job = {
                "title": line,
                "company": "",
                "location": "",
                "start_date": "",
                "end_date": "Present",
                "current_job": False,
                "description": ""
            }

    if current_job:
        experience.append(current_job)

    return experience[:3]  # Limit to 3 most recent


def extract_education_from_resume(resume_text: str, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract education from resume text"""
    education = []

    # Try to extract from AI analysis first
    if "education" in analysis:
        return analysis["education"]

    # Look for degree keywords
    degree_keywords = ['bachelor', 'master', 'phd', 'doctorate', 'associate', 'certificate']
    university_keywords = ['university', 'college', 'institute', 'school']

    lines = resume_text.split('\n')

    for line in lines:
        line = line.strip().lower()
        if any(degree in line for degree in degree_keywords) or any(uni in line for uni in university_keywords):
            education.append({
                "school": line.title(),
                "degree": "",
                "field": "",
                "start_year": "",
                "end_year": "",
                "gpa": "",
                "achievements": ""
            })
            break

    return education


def save_profile_data(profile_data: Dict[str, Any]) -> None:
    """Save profile data to database and config"""
    with get_session() as session:
        profile = session.get(Profile, 1)

        if not profile:
            profile = Profile(
                id=1,
                profile_json=profile_data,
                preferences_json={},
                last_updated=datetime.now(timezone.utc)
            )
        else:
            profile.profile_json = profile_data
            profile.last_updated = datetime.now(timezone.utc)

        session.add(profile)
        session.commit()
