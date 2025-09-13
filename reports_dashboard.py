"""
Reports and Diagnostics Dashboard
Detailed reporting for job applications with error analysis and insights
"""

import streamlit as st
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

# Optional imports with fallbacks
try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    px = None
    go = None

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    pd = None

from sqlmodel import select, func
from core.database import get_session
from core.models import Job, ApplicationReport, BatchApplication, Doc
from ui_components import render_job_card


def reports_dashboard_page():
    """Main reports dashboard with analytics and diagnostics"""
    st.markdown("## 📈 Application Reports & Analytics")
    
    # Time period selector
    col1, col2 = st.columns([1, 3])
    
    with col1:
        time_period = st.selectbox(
            "Time Period",
            ["Last 7 days", "Last 30 days", "Last 90 days", "All time"],
            index=1
        )
    
    # Calculate date filter
    if time_period == "Last 7 days":
        date_filter = datetime.utcnow() - timedelta(days=7)
    elif time_period == "Last 30 days":
        date_filter = datetime.utcnow() - timedelta(days=30)
    elif time_period == "Last 90 days":
        date_filter = datetime.utcnow() - timedelta(days=90)
    else:
        date_filter = None
    
    # Get analytics data
    analytics = get_application_analytics(date_filter)
    
    # Overview metrics
    render_overview_metrics(analytics)
    
    # Charts and visualizations
    render_analytics_charts(analytics)
    
    # Detailed reports tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Success Analysis", "❌ Failure Analysis", "🎯 Performance Insights", "📋 Detailed Reports"])
    
    with tab1:
        render_success_analysis(date_filter)
    
    with tab2:
        render_failure_analysis(date_filter)
    
    with tab3:
        render_performance_insights(date_filter)
    
    with tab4:
        render_detailed_reports(date_filter)


def get_application_analytics(date_filter: Optional[datetime]) -> Dict[str, Any]:
    """Get comprehensive analytics data"""
    with get_session() as session:
        # Base query
        base_query = select(Job)
        if date_filter:
            base_query = base_query.where(Job.created_at >= date_filter)
        
        # Total applications
        total_jobs = len(session.exec(base_query).all())
        
        # Status breakdown
        status_counts = {}
        for status in ["discovered", "queued", "processing", "completed", "failed"]:
            count = session.exec(
                base_query.where(Job.status == status)
            ).all()
            status_counts[status] = len(count)
        
        # Success rate
        total_processed = status_counts["completed"] + status_counts["failed"]
        success_rate = (status_counts["completed"] / total_processed * 100) if total_processed > 0 else 0
        
        # Average score
        jobs = session.exec(base_query).all()
        avg_score = sum(job.score or 0 for job in jobs) / len(jobs) if jobs else 0
        
        # Applications by source
        source_counts = {}
        for job in jobs:
            source = job.source or "unknown"
            source_counts[source] = source_counts.get(source, 0) + 1
        
        # Applications over time
        applications_by_date = {}
        for job in jobs:
            date_key = job.created_at.date().isoformat()
            applications_by_date[date_key] = applications_by_date.get(date_key, 0) + 1
        
        return {
            "total_jobs": total_jobs,
            "status_counts": status_counts,
            "success_rate": success_rate,
            "avg_score": avg_score,
            "source_counts": source_counts,
            "applications_by_date": applications_by_date,
            "total_processed": total_processed
        }


def render_overview_metrics(analytics: Dict[str, Any]):
    """Render overview metrics cards"""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Applications",
            analytics["total_jobs"],
            delta=None
        )
    
    with col2:
        st.metric(
            "Success Rate",
            f"{analytics['success_rate']:.1f}%",
            delta=None
        )
    
    with col3:
        st.metric(
            "Average Score",
            f"{analytics['avg_score']:.2f}",
            delta=None
        )
    
    with col4:
        st.metric(
            "Completed",
            analytics["status_counts"]["completed"],
            delta=None
        )


def render_analytics_charts(analytics: Dict[str, Any]):
    """Render analytics charts and visualizations"""
    if not PLOTLY_AVAILABLE:
        # Fallback to simple text-based charts
        render_text_analytics(analytics)
        return

    col1, col2 = st.columns(2)

    with col1:
        # Status distribution pie chart
        status_data = analytics["status_counts"]
        if any(status_data.values()):
            fig_status = px.pie(
                values=list(status_data.values()),
                names=list(status_data.keys()),
                title="Application Status Distribution",
                color_discrete_map={
                    "completed": "#28a745",
                    "failed": "#dc3545",
                    "processing": "#007bff",
                    "queued": "#ffc107",
                    "discovered": "#6c757d"
                }
            )
            fig_status.update_layout(height=400)
            st.plotly_chart(fig_status, width='stretch')

    with col2:
        # Applications by source
        source_data = analytics["source_counts"]
        if source_data:
            fig_source = px.bar(
                x=list(source_data.keys()),
                y=list(source_data.values()),
                title="Applications by Source",
                labels={"x": "Source", "y": "Count"}
            )
            fig_source.update_layout(height=400)
            st.plotly_chart(fig_source, width='stretch')

    # Applications over time
    if analytics["applications_by_date"]:
        dates = list(analytics["applications_by_date"].keys())
        counts = list(analytics["applications_by_date"].values())

        fig_timeline = px.line(
            x=dates,
            y=counts,
            title="Applications Over Time",
            labels={"x": "Date", "y": "Applications"}
        )
        fig_timeline.update_layout(height=300)
        st.plotly_chart(fig_timeline, width='stretch')


def render_text_analytics(analytics: Dict[str, Any]):
    """Fallback text-based analytics when plotly is not available"""
    st.markdown("### 📊 Analytics Overview")

    # Status distribution
    st.markdown("**Application Status Distribution:**")
    status_data = analytics["status_counts"]
    total = sum(status_data.values())

    for status, count in status_data.items():
        if count > 0:
            percentage = (count / total * 100) if total > 0 else 0
            st.markdown(f"• {status.title()}: {count} ({percentage:.1f}%)")

    # Applications by source
    st.markdown("**Applications by Source:**")
    source_data = analytics["source_counts"]
    for source, count in sorted(source_data.items(), key=lambda x: x[1], reverse=True):
        st.markdown(f"• {source}: {count}")

    # Applications over time
    if analytics["applications_by_date"]:
        st.markdown("**Recent Application Activity:**")
        dates = sorted(analytics["applications_by_date"].items(), reverse=True)[:7]
        for date, count in dates:
            st.markdown(f"• {date}: {count} applications")


def render_success_analysis(date_filter: Optional[datetime]):
    """Analyze successful applications"""
    st.markdown("### ✅ Success Analysis")
    
    with get_session() as session:
        # Get successful applications
        query = select(Job).where(Job.status == "completed")
        if date_filter:
            query = query.where(Job.created_at >= date_filter)
        
        successful_jobs = session.exec(query.order_by(Job.score.desc())).all()
    
    if not successful_jobs:
        st.info("No successful applications found for the selected period.")
        return
    
    # Success metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        avg_score = sum(job.score or 0 for job in successful_jobs) / len(successful_jobs)
        st.metric("Average Score of Successful Apps", f"{avg_score:.2f}")
    
    with col2:
        companies = set(job.company for job in successful_jobs)
        st.metric("Unique Companies", len(companies))
    
    with col3:
        sources = set(job.source for job in successful_jobs)
        st.metric("Sources Used", len(sources))
    
    # Top performing companies and sources
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Top Companies by Success:**")
        company_counts = {}
        for job in successful_jobs:
            company_counts[job.company] = company_counts.get(job.company, 0) + 1
        
        for company, count in sorted(company_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
            st.markdown(f"• {company}: {count} applications")
    
    with col2:
        st.markdown("**Top Sources by Success:**")
        source_counts = {}
        for job in successful_jobs:
            source_counts[job.source] = source_counts.get(job.source, 0) + 1
        
        for source, count in sorted(source_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
            st.markdown(f"• {source}: {count} applications")
    
    # Recent successful applications
    st.markdown("**Recent Successful Applications:**")
    for job in successful_jobs[:5]:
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


def render_failure_analysis(date_filter: Optional[datetime]):
    """Analyze failed applications with diagnostics"""
    st.markdown("### ❌ Failure Analysis & Diagnostics")
    
    with get_session() as session:
        # Get failed applications
        query = select(Job).where(Job.status == "failed")
        if date_filter:
            query = query.where(Job.created_at >= date_filter)
        
        failed_jobs = session.exec(query.order_by(Job.updated_at.desc())).all()
        
        # Get application reports for failed jobs
        failed_job_ids = [job.id for job in failed_jobs]
        reports = session.exec(
            select(ApplicationReport).where(ApplicationReport.job_id.in_(failed_job_ids))
        ).all()
    
    if not failed_jobs:
        st.info("No failed applications found for the selected period.")
        return
    
    # Failure metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Failures", len(failed_jobs))
    
    with col2:
        reports_with_errors = [r for r in reports if r.error_details]
        st.metric("With Error Reports", len(reports_with_errors))
    
    with col3:
        avg_score = sum(job.score or 0 for job in failed_jobs) / len(failed_jobs) if failed_jobs else 0
        st.metric("Average Score of Failed Apps", f"{avg_score:.2f}")
    
    # Common failure reasons
    st.markdown("**Common Failure Patterns:**")
    
    error_categories = {}
    for report in reports:
        if report.error_details:
            error_type = report.error_details.get("type", "Unknown")
            error_categories[error_type] = error_categories.get(error_type, 0) + 1
    
    if error_categories:
        for error_type, count in sorted(error_categories.items(), key=lambda x: x[1], reverse=True):
            st.markdown(f"• {error_type}: {count} occurrences")
    else:
        st.info("No detailed error information available.")
    
    # Failed applications with details
    st.markdown("**Recent Failed Applications:**")
    
    for job in failed_jobs[:5]:
        with st.expander(f"❌ {job.company} - {job.title}"):
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.markdown(f"**Score:** {job.score:.2f}")
                st.markdown(f"**Source:** {job.source}")
                st.markdown(f"**Failed At:** {job.updated_at}")
                
                # Find associated report
                job_report = next((r for r in reports if r.job_id == job.id), None)
                if job_report and job_report.error_details:
                    st.markdown("**Error Details:**")
                    st.json(job_report.error_details)
                    
                    if job_report.screenshots:
                        st.markdown("**Screenshots Available:**")
                        for screenshot in job_report.screenshots:
                            st.markdown(f"• {screenshot}")
            
            with col2:
                if st.button(f"Retry Application", key=f"retry_{job.id}"):
                    # Reset job status for retry
                    with get_session() as session:
                        job_to_retry = session.get(Job, job.id)
                        if job_to_retry:
                            job_to_retry.status = "queued"
                            job_to_retry.updated_at = datetime.utcnow()
                            session.add(job_to_retry)
                            session.commit()
                    st.success("Job queued for retry!")
                    st.rerun()


def render_performance_insights(date_filter: Optional[datetime]):
    """Render performance insights and recommendations"""
    st.markdown("### 🎯 Performance Insights")
    
    with get_session() as session:
        # Get all jobs for analysis
        query = select(Job)
        if date_filter:
            query = query.where(Job.created_at >= date_filter)
        
        all_jobs = session.exec(query).all()
    
    if not all_jobs:
        st.info("No data available for analysis.")
        return
    
    # Score distribution analysis
    scores = [job.score or 0 for job in all_jobs]
    completed_jobs = [job for job in all_jobs if job.status == "completed"]
    completed_scores = [job.score or 0 for job in completed_jobs]
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Score Distribution:**")
        if scores:
            fig_scores = px.histogram(
                x=scores,
                nbins=20,
                title="Job Score Distribution",
                labels={"x": "Score", "y": "Count"}
            )
            st.plotly_chart(fig_scores, width='stretch')
    
    with col2:
        st.markdown("**Success by Score Range:**")
        if completed_scores:
            fig_success = px.histogram(
                x=completed_scores,
                nbins=10,
                title="Successful Application Scores",
                labels={"x": "Score", "y": "Successful Applications"}
            )
            st.plotly_chart(fig_success, width='stretch')
    
    # Recommendations
    st.markdown("### 💡 Recommendations")
    
    if completed_scores:
        min_successful_score = min(completed_scores)
        avg_successful_score = sum(completed_scores) / len(completed_scores)
        
        st.info(f"""
        **Key Insights:**
        - Minimum successful application score: {min_successful_score:.2f}
        - Average successful application score: {avg_successful_score:.2f}
        - Consider focusing on jobs with scores above {avg_successful_score:.2f} for better success rates
        """)
    
    # Source performance
    source_performance = {}
    for job in all_jobs:
        source = job.source or "unknown"
        if source not in source_performance:
            source_performance[source] = {"total": 0, "completed": 0}
        
        source_performance[source]["total"] += 1
        if job.status == "completed":
            source_performance[source]["completed"] += 1
    
    st.markdown("**Source Performance:**")
    for source, data in source_performance.items():
        success_rate = (data["completed"] / data["total"] * 100) if data["total"] > 0 else 0
        st.markdown(f"• {source}: {success_rate:.1f}% success rate ({data['completed']}/{data['total']})")


def render_detailed_reports(date_filter: Optional[datetime]):
    """Render detailed application reports"""
    st.markdown("### 📋 Detailed Application Reports")
    
    with get_session() as session:
        # Get application reports
        query = select(ApplicationReport)
        if date_filter:
            query = query.where(ApplicationReport.created_at >= date_filter)
        
        reports = session.exec(query.order_by(ApplicationReport.created_at.desc())).all()
    
    if not reports:
        st.info("No detailed reports available.")
        return
    
    # Reports table
    report_data = []
    for report in reports:
        # Get job details
        with get_session() as session:
            job = session.get(Job, report.job_id)
        
        report_data.append({
            "Date": report.created_at.strftime("%Y-%m-%d %H:%M"),
            "Company": job.company if job else "Unknown",
            "Position": job.title if job else "Unknown",
            "Status": report.status,
            "Steps Completed": len(report.steps_completed or []),
            "Processing Time": f"{report.processing_time_seconds:.1f}s" if report.processing_time_seconds else "N/A",
            "Has Errors": "Yes" if report.error_details else "No"
        })
    
    if report_data:
        if PANDAS_AVAILABLE:
            df = pd.DataFrame(report_data)
            st.dataframe(df, width='stretch')
        else:
            # Fallback to simple table display
            st.markdown("**Application Reports:**")
            for i, report in enumerate(report_data):
                with st.expander(f"Report {i+1}: {report['Company']} - {report['Position']}"):
                    for key, value in report.items():
                        st.markdown(f"**{key}:** {value}")
    
    # Detailed report viewer
    st.markdown("**Select Report for Details:**")
    
    if reports:
        selected_report = st.selectbox(
            "Choose a report",
            options=reports,
            format_func=lambda r: f"{r.created_at.strftime('%Y-%m-%d %H:%M')} - {r.status}"
        )
        
        if selected_report:
            with st.expander("📄 Full Report Details", expanded=True):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("**Basic Information:**")
                    st.json({
                        "Job ID": selected_report.job_id,
                        "Status": selected_report.status,
                        "Created": selected_report.created_at.isoformat(),
                        "Completed": selected_report.completed_at.isoformat() if selected_report.completed_at else None,
                        "Processing Time": selected_report.processing_time_seconds
                    })
                
                with col2:
                    st.markdown("**Steps Completed:**")
                    if selected_report.steps_completed:
                        for step in selected_report.steps_completed:
                            st.markdown(f"✅ {step}")
                    else:
                        st.markdown("No steps recorded")
                
                if selected_report.error_details:
                    st.markdown("**Error Details:**")
                    st.json(selected_report.error_details)
                
                if selected_report.form_data_filled:
                    st.markdown("**Form Data Filled:**")
                    st.json(selected_report.form_data_filled)
                
                if selected_report.ai_responses_used:
                    st.markdown("**AI Responses Used:**")
                    st.json(selected_report.ai_responses_used)
