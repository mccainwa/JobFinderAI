"""
Modern UI Components for Job-Finder Application
Clean, minimal, and professional interface components
"""

import streamlit as st
from typing import Dict, List, Any, Optional
from datetime import datetime

# Optional imports with fallbacks
try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    px = None
    go = None


def apply_custom_css():
    """Apply custom CSS for professional styling"""
    st.markdown("""
    <style>
    /* Main app styling */
    .main-header {
        background: linear-gradient(90deg, #1f4e79 0%, #2d5aa0 100%);
        color: white;
        padding: 2rem 1rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        text-align: center;
    }
    
    .main-header h1 {
        margin: 0;
        font-size: 2.5rem;
        font-weight: 600;
    }
    
    .main-header p {
        margin: 0.5rem 0 0 0;
        font-size: 1.1rem;
        opacity: 0.9;
    }
    
    /* Card styling */
    .status-card {
        background: white;
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        transition: box-shadow 0.3s ease;
    }
    
    .status-card:hover {
        box-shadow: 0 4px 8px rgba(0,0,0,0.15);
    }
    
    .status-card-completed {
        border-left: 4px solid #28a745;
    }
    
    .status-card-pending {
        border-left: 4px solid #ffc107;
    }
    
    .status-card-failed {
        border-left: 4px solid #dc3545;
    }
    
    /* Button styling */
    .primary-button {
        background: linear-gradient(90deg, #1f4e79 0%, #2d5aa0 100%);
        color: white;
        border: none;
        padding: 0.75rem 2rem;
        border-radius: 6px;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.3s ease;
    }
    
    .primary-button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    
    /* Metrics styling */
    .metric-container {
        background: #f8f9fa;
        border-radius: 8px;
        padding: 1rem;
        text-align: center;
        border: 1px solid #e9ecef;
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #1f4e79;
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #6c757d;
        margin-top: 0.5rem;
    }
    
    /* Progress bar styling */
    .progress-container {
        background: #e9ecef;
        border-radius: 10px;
        height: 20px;
        overflow: hidden;
        margin: 1rem 0;
    }
    
    .progress-bar {
        height: 100%;
        background: linear-gradient(90deg, #28a745 0%, #20c997 100%);
        transition: width 0.3s ease;
    }
    
    /* Job card styling */
    .job-card {
        background: white;
        border: 1px solid #dee2e6;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
        transition: all 0.3s ease;
    }
    
    .job-card:hover {
        border-color: #1f4e79;
        box-shadow: 0 2px 8px rgba(31, 78, 121, 0.1);
    }
    
    .job-title {
        font-size: 1.1rem;
        font-weight: 600;
        color: #1f4e79;
        margin-bottom: 0.5rem;
    }
    
    .job-company {
        font-size: 1rem;
        color: #495057;
        margin-bottom: 0.25rem;
    }
    
    .job-location {
        font-size: 0.9rem;
        color: #6c757d;
    }
    
    .job-score {
        background: #e3f2fd;
        color: #1565c0;
        padding: 0.25rem 0.5rem;
        border-radius: 4px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    
    /* Status badges */
    .status-badge {
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        text-transform: uppercase;
    }
    
    .status-completed {
        background: #d4edda;
        color: #155724;
    }
    
    .status-pending {
        background: #fff3cd;
        color: #856404;
    }
    
    .status-failed {
        background: #f8d7da;
        color: #721c24;
    }
    
    .status-processing {
        background: #cce5ff;
        color: #004085;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* Sidebar styling */
    .css-1d391kg {
        background: #f8f9fa;
    }
    
    /* Remove padding from main container */
    .block-container {
        padding-top: 1rem;
        padding-bottom: 0rem;
    }
    </style>
    """, unsafe_allow_html=True)


def render_main_header():
    """Render the main application header"""
    st.markdown("""
    <div class="main-header">
        <h1>🎯 Job-Finder Pro</h1>
        <p>AI-Powered Job Application Automation</p>
    </div>
    """, unsafe_allow_html=True)


def render_metrics_dashboard(completed: int, pending: int, failed: int, total_applications: int):
    """Render metrics dashboard with key statistics"""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-container">
            <div class="metric-value">{completed}</div>
            <div class="metric-label">Completed</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="metric-container">
            <div class="metric-value">{pending}</div>
            <div class="metric-label">Pending</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-container">
            <div class="metric-value">{failed}</div>
            <div class="metric-label">Failed</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="metric-container">
            <div class="metric-value">{total_applications}</div>
            <div class="metric-label">Total Applications</div>
        </div>
        """, unsafe_allow_html=True)


def render_progress_bar(current: int, total: int, label: str = "Progress"):
    """Render a progress bar with label"""
    if total == 0:
        percentage = 0
    else:
        percentage = (current / total) * 100
    
    st.markdown(f"""
    <div>
        <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
            <span>{label}</span>
            <span>{current}/{total} ({percentage:.1f}%)</span>
        </div>
        <div class="progress-container">
            <div class="progress-bar" style="width: {percentage}%;"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_job_card(job: Dict[str, Any], show_actions: bool = True):
    """Render a job card with professional styling"""
    status_class = f"status-{job.get('status', 'pending').lower()}"
    score = job.get('score', 0)
    
    card_html = f"""
    <div class="job-card">
        <div style="display: flex; justify-content: space-between; align-items: start;">
            <div style="flex: 1;">
                <div class="job-title">{job.get('title', 'Unknown Title')}</div>
                <div class="job-company">{job.get('company', 'Unknown Company')}</div>
                <div class="job-location">{job.get('location', 'Location not specified')}</div>
            </div>
            <div style="text-align: right;">
                <div class="job-score">Score: {score:.2f}</div>
                <div class="status-badge {status_class}" style="margin-top: 0.5rem;">
                    {job.get('status', 'pending').title()}
                </div>
            </div>
        </div>
    </div>
    """
    
    st.markdown(card_html, unsafe_allow_html=True)
    
    if show_actions:
        col1, col2, col3 = st.columns([1, 1, 2])
        with col1:
            if st.button("View Details", key=f"view_{job.get('id')}"):
                st.session_state[f"show_details_{job.get('id')}"] = True
        with col2:
            if job.get('status') != 'completed':
                if st.button("Apply Now", key=f"apply_{job.get('id')}"):
                    return "apply"
        with col3:
            if job.get('url'):
                st.link_button("Open Job", job['url'])
    
    return None


def render_status_section(title: str, jobs: List[Dict], status_type: str):
    """Render a section for jobs with specific status"""
    status_class = f"status-card-{status_type.lower()}"
    
    st.markdown(f"""
    <div class="status-card {status_class}">
        <h3 style="margin-top: 0; color: #1f4e79;">{title} ({len(jobs)})</h3>
    </div>
    """, unsafe_allow_html=True)
    
    if not jobs:
        st.info(f"No {status_type.lower()} jobs yet.")
        return
    
    for job in jobs:
        render_job_card(job)


def render_search_interface():
    """Render the enhanced AI-powered job search interface"""
    st.markdown("### 🔍 Enhanced Job Search")

    # Search mode selection
    search_mode = st.radio(
        "Search Strategy",
        ["🤖 AI-Powered Search", "🎯 Custom Parameters", "📋 Bulk URL Import"],
        horizontal=True
    )

    search_params = {}

    if search_mode == "🤖 AI-Powered Search":
        st.markdown("**AI will analyze your resume and find relevant opportunities**")

        col1, col2 = st.columns(2)
        with col1:
            max_jobs = st.slider("Maximum jobs to find", 10, 100, 30)
            search_params["max_jobs"] = max_jobs

            # AI enhancement options
            st.markdown("**AI Enhancement:**")
            use_resume_analysis = st.checkbox("Use resume analysis", value=True)
            auto_keywords = st.checkbox("Auto-generate keywords", value=True)

        with col2:
            # Quick filters
            st.markdown("**Quick Filters:**")
            work_modes = st.multiselect(
                "Work Arrangement",
                ["Remote", "Hybrid", "Onsite"],
                default=["Remote", "Hybrid"]
            )

            experience_level = st.selectbox(
                "Experience Level",
                ["Entry", "Mid", "Senior", "Executive"],
                index=1
            )

        search_params.update({
            "use_resume_analysis": use_resume_analysis,
            "auto_keywords": auto_keywords,
            "work_modes": work_modes,
            "experience_level": experience_level.lower()
        })

        col1, col2 = st.columns([2, 1])
        with col1:
            if st.button("🚀 Start AI Search", type="primary"):
                return {"action": "ai_search", "params": search_params}
        with col2:
            if st.button("🎬 Demo Search", help="See how the search works with sample data"):
                return {"action": "demo_search", "params": search_params}

    elif search_mode == "🎯 Custom Parameters":
        st.markdown("**Define your search criteria manually**")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Job Targets:**")
            job_titles = st.text_area(
                "Job Titles (one per line)",
                height=100,
                placeholder="Software Engineer\nData Scientist\nProduct Manager"
            )

            required_keywords = st.text_area(
                "Required Keywords (one per line)",
                height=80,
                placeholder="Python\nSQL\nAWS"
            )

        with col2:
            st.markdown("**Search Scope:**")
            target_companies = st.text_area(
                "Target Companies (one per line)",
                height=100,
                placeholder="openai.com\nanthropic.com\ndatabricks.com"
            )

            locations = st.text_area(
                "Preferred Locations (one per line)",
                height=80,
                placeholder="Remote\nSan Francisco\nNew York"
            )

        # Advanced options
        with st.expander("🔧 Advanced Options"):
            col1, col2 = st.columns(2)

            with col1:
                max_jobs = st.slider("Maximum jobs", 10, 200, 50)
                search_sources = st.multiselect(
                    "Search Sources",
                    ["Google CSE", "Direct ATS", "Company Sites", "Job Boards"],
                    default=["Direct ATS", "Company Sites"]
                )

            with col2:
                nice_keywords = st.text_area(
                    "Nice-to-have Keywords",
                    height=60,
                    placeholder="Docker\nKubernetes\nReact"
                )

                exclude_keywords = st.text_area(
                    "Exclude Keywords",
                    height=60,
                    placeholder="Intern\nContract\nPart-time"
                )

        search_params = {
            "job_titles": [t.strip() for t in job_titles.split('\n') if t.strip()],
            "required_keywords": [k.strip() for k in required_keywords.split('\n') if k.strip()],
            "nice_keywords": [k.strip() for k in nice_keywords.split('\n') if k.strip()],
            "exclude_keywords": [k.strip() for k in exclude_keywords.split('\n') if k.strip()],
            "target_companies": [c.strip() for c in target_companies.split('\n') if c.strip()],
            "locations": [l.strip() for l in locations.split('\n') if l.strip()],
            "max_jobs": max_jobs,
            "search_sources": search_sources
        }

        if st.button("🎯 Start Custom Search", type="primary"):
            return {"action": "custom_search", "params": search_params}

    elif search_mode == "📋 Bulk URL Import":
        st.markdown("**Paste job application URLs below (one per line):**")
        st.info("💡 Tip: Copy URLs from job boards, company career pages, or email alerts")

        urls = st.text_area(
            "Job URLs",
            height=200,
            placeholder="""https://boards.greenhouse.io/company/jobs/123456
https://jobs.lever.co/company/job-id
https://company.wd1.myworkdayjobs.com/External/job/123456
https://apply.workable.com/company/j/ABC123/"""
        )

        if urls:
            url_list = [url.strip() for url in urls.split('\n') if url.strip()]
            st.markdown(f"**Found {len(url_list)} URLs to process**")

            col1, col2 = st.columns(2)
            with col1:
                validate_urls = st.checkbox("Validate URLs before processing", value=True)
            with col2:
                auto_rank = st.checkbox("Auto-rank jobs by relevance", value=True)

            if st.button("📋 Process URLs", type="primary"):
                return {
                    "action": "process_urls",
                    "urls": url_list,
                    "validate": validate_urls,
                    "auto_rank": auto_rank
                }

    return None


def render_welcome_message():
    """Render welcome message for new users"""
    st.markdown("""
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white; padding: 2rem; border-radius: 10px; margin: 1rem 0;">
        <h2 style="margin: 0 0 1rem 0;">🎉 Welcome to Job-Finder Pro!</h2>
        <p style="margin: 0; font-size: 1.1rem; opacity: 0.9;">
            Your AI-powered job application automation system is ready.
            Start by running a Smart Job Search to discover relevant opportunities!
        </p>
    </div>
    """, unsafe_allow_html=True)


def render_quick_stats(stats: Dict[str, int]):
    """Render quick statistics in a compact format"""
    total = stats.get("total", 0)
    if total == 0:
        return

    completed_pct = (stats.get("completed", 0) / total * 100) if total > 0 else 0
    pending_pct = (stats.get("pending", 0) / total * 100) if total > 0 else 0

    st.markdown(f"""
    <div style="background: #f8f9fa; padding: 1rem; border-radius: 8px; margin: 1rem 0;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <div>
                <strong>Quick Stats:</strong> {total} total applications
            </div>
            <div style="display: flex; gap: 1rem;">
                <span style="color: #28a745;">✅ {completed_pct:.0f}% completed</span>
                <span style="color: #ffc107;">⏳ {pending_pct:.0f}% pending</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_success_message(title: str, message: str, details: Optional[str] = None):
    """Render a success message with optional details"""
    st.markdown(f"""
    <div style="background: #d4edda; border: 1px solid #c3e6cb; color: #155724;
                padding: 1rem; border-radius: 8px; margin: 1rem 0;">
        <h4 style="margin: 0 0 0.5rem 0; color: #155724;">✅ {title}</h4>
        <p style="margin: 0;">{message}</p>
        {f'<small style="opacity: 0.8;">{details}</small>' if details else ''}
    </div>
    """, unsafe_allow_html=True)


def render_feature_highlight(title: str, description: str, icon: str):
    """Render a feature highlight card"""
    st.markdown(f"""
    <div style="background: white; border: 1px solid #e0e0e0; border-radius: 8px;
                padding: 1.5rem; margin: 1rem 0; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
        <div style="display: flex; align-items: center; margin-bottom: 1rem;">
            <span style="font-size: 2rem; margin-right: 1rem;">{icon}</span>
            <h3 style="margin: 0; color: #1f4e79;">{title}</h3>
        </div>
        <p style="margin: 0; color: #6c757d; line-height: 1.5;">{description}</p>
    </div>
    """, unsafe_allow_html=True)
