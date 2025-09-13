"""
Enhanced UI/UX Components
Professional, simple, and clear interface components
"""

import streamlit as st
from typing import Dict, List, Any, Optional
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta


def apply_professional_styling():
    """Apply professional styling to the Streamlit app"""
    st.markdown("""
    <style>
    /* Main app styling */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    
    /* Header styling */
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        text-align: center;
    }
    
    /* Card styling */
    .metric-card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        border-left: 4px solid #667eea;
        margin-bottom: 1rem;
    }
    
    /* Success/Error styling */
    .success-card {
        background: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 8px;
        padding: 1rem;
        margin: 1rem 0;
    }
    
    .error-card {
        background: #f8d7da;
        border: 1px solid #f5c6cb;
        border-radius: 8px;
        padding: 1rem;
        margin: 1rem 0;
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    
    /* Progress bar styling */
    .stProgress > div > div > div > div {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    }
    
    /* Sidebar styling */
    .css-1d391kg {
        background: #f8f9fa;
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)


def render_main_header(title: str, subtitle: str = ""):
    """Render professional main header"""
    st.markdown(f"""
    <div class="main-header">
        <h1 style="margin: 0; font-size: 2.5rem; font-weight: 700;">{title}</h1>
        {f'<p style="margin: 0.5rem 0 0 0; font-size: 1.2rem; opacity: 0.9;">{subtitle}</p>' if subtitle else ''}
    </div>
    """, unsafe_allow_html=True)


def render_metric_cards(metrics: List[Dict[str, Any]]):
    """Render professional metric cards"""
    cols = st.columns(len(metrics))
    
    for i, metric in enumerate(metrics):
        with cols[i]:
            st.markdown(f"""
            <div class="metric-card">
                <h3 style="margin: 0; color: #667eea; font-size: 2rem;">{metric['value']}</h3>
                <p style="margin: 0.5rem 0 0 0; color: #666; font-weight: 600;">{metric['label']}</p>
                {f'<p style="margin: 0.25rem 0 0 0; color: #999; font-size: 0.9rem;">{metric.get("description", "")}</p>' if metric.get("description") else ''}
            </div>
            """, unsafe_allow_html=True)


def render_status_card(status: str, title: str, message: str, details: List[str] = None):
    """Render status card with appropriate styling"""
    card_class = "success-card" if status == "success" else "error-card"
    icon = "✅" if status == "success" else "❌"
    
    details_html = ""
    if details:
        details_html = "<ul style='margin: 0.5rem 0 0 1rem;'>"
        for detail in details:
            details_html += f"<li>{detail}</li>"
        details_html += "</ul>"
    
    st.markdown(f"""
    <div class="{card_class}">
        <h4 style="margin: 0; color: #333;">{icon} {title}</h4>
        <p style="margin: 0.5rem 0 0 0; color: #555;">{message}</p>
        {details_html}
    </div>
    """, unsafe_allow_html=True)


def render_progress_section(title: str, current: int, total: int, status: str = ""):
    """Render professional progress section"""
    progress = current / total if total > 0 else 0
    
    st.markdown(f"### {title}")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.progress(progress)
    
    with col2:
        st.metric("Progress", f"{current}/{total}", f"{progress*100:.1f}%")
    
    if status:
        st.caption(status)


def render_job_application_card(job: Dict[str, Any], show_actions: bool = True):
    """Render enhanced job application card"""
    # Status styling
    status_colors = {
        "queued": "#ffc107",
        "processing": "#17a2b8", 
        "completed": "#28a745",
        "failed": "#dc3545",
        "discovered": "#6c757d"
    }
    
    status_color = status_colors.get(job.get("status", "discovered"), "#6c757d")
    
    with st.container():
        st.markdown(f"""
        <div style="
            border: 1px solid #e0e0e0;
            border-radius: 10px;
            padding: 1.5rem;
            margin: 1rem 0;
            background: white;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        ">
            <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 1rem;">
                <div>
                    <h4 style="margin: 0; color: #333; font-size: 1.3rem;">{job.get('title', 'Unknown Title')}</h4>
                    <p style="margin: 0.25rem 0; color: #667eea; font-weight: 600; font-size: 1.1rem;">{job.get('company', 'Unknown Company')}</p>
                </div>
                <span style="
                    background: {status_color};
                    color: white;
                    padding: 0.25rem 0.75rem;
                    border-radius: 20px;
                    font-size: 0.8rem;
                    font-weight: 600;
                    text-transform: uppercase;
                ">{job.get('status', 'discovered')}</span>
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; margin-bottom: 1rem;">
                <div>
                    <strong>📍 Location:</strong> {job.get('location', 'Not specified')}
                </div>
                <div>
                    <strong>⭐ Score:</strong> {job.get('score', 0):.2f}
                </div>
                <div>
                    <strong>🔗 Source:</strong> {job.get('source', 'Unknown')}
                </div>
                <div>
                    <strong>📅 Found:</strong> {job.get('created_at', 'Unknown')[:10] if job.get('created_at') else 'Unknown'}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        if show_actions:
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button(f"🚀 Apply Now", key=f"apply_{job.get('id')}", use_container_width=True):
                    return "apply"
            
            with col2:
                if st.button(f"👁️ View Details", key=f"view_{job.get('id')}", use_container_width=True):
                    return "view"
            
            with col3:
                if st.button(f"❌ Remove", key=f"remove_{job.get('id')}", use_container_width=True):
                    return "remove"
    
    return None


def render_application_dashboard(stats: Dict[str, Any]):
    """Render comprehensive application dashboard"""
    st.markdown("## 📊 Application Dashboard")
    
    # Key metrics
    metrics = [
        {
            "value": stats.get("total_applications", 0),
            "label": "Total Applications",
            "description": "All time applications"
        },
        {
            "value": stats.get("successful_applications", 0),
            "label": "Successful",
            "description": "Successfully submitted"
        },
        {
            "value": f"{stats.get('success_rate', 0)*100:.1f}%",
            "label": "Success Rate",
            "description": "Application success rate"
        },
        {
            "value": f"{stats.get('avg_time', 0):.1f}s",
            "label": "Avg Time",
            "description": "Per application"
        }
    ]
    
    render_metric_cards(metrics)
    
    # Charts
    col1, col2 = st.columns(2)
    
    with col1:
        # Success rate chart
        if stats.get("daily_stats"):
            dates = [stat["date"] for stat in stats["daily_stats"]]
            success_rates = [stat["success_rate"] * 100 for stat in stats["daily_stats"]]
            
            fig = px.line(
                x=dates, 
                y=success_rates,
                title="Daily Success Rate",
                labels={"x": "Date", "y": "Success Rate (%)"}
            )
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(fig, width='stretch')
    
    with col2:
        # ATS breakdown
        if stats.get("ats_breakdown"):
            ats_names = list(stats["ats_breakdown"].keys())
            ats_counts = list(stats["ats_breakdown"].values())
            
            fig = px.pie(
                values=ats_counts,
                names=ats_names,
                title="Applications by ATS"
            )
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(fig, width='stretch')


def render_settings_panel(current_settings: Dict[str, Any]) -> Dict[str, Any]:
    """Render enhanced settings panel"""
    st.markdown("## ⚙️ Application Settings")
    
    with st.expander("🤖 Autonomous Application Settings", expanded=True):
        col1, col2 = st.columns(2)
        
        with col1:
            auto_submit = st.checkbox(
                "Auto-submit applications",
                value=current_settings.get("auto_submit", True),
                help="Automatically submit applications after filling forms"
            )
            
            headless_mode = st.checkbox(
                "Headless mode",
                value=current_settings.get("headless_mode", False),
                help="Run browser in background for faster processing"
            )
            
            smart_retry = st.checkbox(
                "Smart retry on failures",
                value=current_settings.get("smart_retry", True),
                help="Automatically retry failed applications with different strategies"
            )
        
        with col2:
            max_applications = st.slider(
                "Max applications per batch",
                min_value=1,
                max_value=50,
                value=current_settings.get("max_applications", 10),
                help="Maximum number of applications to process in one batch"
            )
            
            delay_between = st.slider(
                "Delay between applications (seconds)",
                min_value=0,
                max_value=60,
                value=current_settings.get("delay_between", 5),
                help="Wait time between applications to avoid rate limiting"
            )
    
    with st.expander("🎯 Question Answering Settings"):
        col1, col2 = st.columns(2)
        
        with col1:
            demographic_preference = st.selectbox(
                "Demographic questions default",
                options=["prefer_not_to_answer", "answer_honestly", "skip_if_possible"],
                index=0,
                help="How to handle sensitive demographic questions"
            )
            
            salary_disclosure = st.selectbox(
                "Salary expectation approach",
                options=["market_rate", "open_to_discussion", "specific_range"],
                index=1,
                help="How to respond to salary expectation questions"
            )
        
        with col2:
            work_authorization = st.selectbox(
                "Work authorization status",
                options=["authorized", "requires_sponsorship", "prefer_not_to_answer"],
                index=0,
                help="Your work authorization status"
            )
            
            remote_preference = st.selectbox(
                "Remote work preference",
                options=["flexible", "remote_only", "office_only", "hybrid"],
                index=0,
                help="Your remote work preferences"
            )
    
    return {
        "auto_submit": auto_submit,
        "headless_mode": headless_mode,
        "smart_retry": smart_retry,
        "max_applications": max_applications,
        "delay_between": delay_between,
        "demographic_preference": demographic_preference,
        "salary_disclosure": salary_disclosure,
        "work_authorization": work_authorization,
        "remote_preference": remote_preference
    }


def render_real_time_log(log_entries: List[str], max_entries: int = 20):
    """Render real-time application log"""
    st.markdown("### 📋 Real-time Application Log")
    
    # Show latest entries
    recent_entries = log_entries[-max_entries:] if log_entries else []
    
    log_container = st.container()
    
    with log_container:
        if recent_entries:
            for entry in reversed(recent_entries):  # Show newest first
                # Parse log entry for styling
                if "✅" in entry:
                    st.success(entry)
                elif "❌" in entry:
                    st.error(entry)
                elif "⚠️" in entry:
                    st.warning(entry)
                elif "🔍" in entry or "🌐" in entry:
                    st.info(entry)
                else:
                    st.text(entry)
        else:
            st.info("No log entries yet. Start an application to see real-time progress.")


def render_quick_actions():
    """Render quick action buttons"""
    st.markdown("### ⚡ Quick Actions")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🔍 Find New Jobs", width='stretch'):
            return "search_jobs"
    
    with col2:
        if st.button("🚀 Start Batch Apply", width='stretch'):
            return "batch_apply"
    
    with col3:
        if st.button("📊 View Analytics", width='stretch'):
            return "analytics"
    
    with col4:
        if st.button("⚙️ Settings", width='stretch'):
            return "settings"
    
    return None
