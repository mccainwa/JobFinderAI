from __future__ import annotations

from typing import Optional, Dict, List
from datetime import datetime
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, JSON, UniqueConstraint, Text


class Job(SQLModel, table=True):
    __tablename__ = "job"
    __table_args__ = {"extend_existing": True}
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    company: str
    url: str
    location: Optional[str] = None
    jd_text: str = Field(sa_column=Column(Text))
    source: str  # greenhouse|lever|ashby|workable|jsonld
    tags: Optional[Dict] = Field(default=None, sa_column=Column(JSON))
    score: Optional[float] = 0.0
    status: str = "discovered"  # discovered|queued|processing|completed|failed|rejected
    priority: int = 0  # Higher number = higher priority
    ai_suggested: bool = False  # Whether this job was AI-suggested
    application_data: Optional[Dict] = Field(default=None, sa_column=Column(JSON))  # Store application details
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    applied_at: Optional[datetime] = None


class ApplicationReport(SQLModel, table=True):
    __tablename__ = "application_report"
    __table_args__ = {"extend_existing": True}
    id: Optional[int] = Field(default=None, primary_key=True)
    job_id: int = Field(foreign_key="job.id")
    status: str  # "completed"|"failed"|"processing"
    steps_completed: List[str] = Field(default_factory=list, sa_column=Column(JSON))
    error_details: Optional[Dict] = Field(default=None, sa_column=Column(JSON))
    screenshots: List[str] = Field(default_factory=list, sa_column=Column(JSON))
    form_data_filled: Optional[Dict] = Field(default=None, sa_column=Column(JSON))
    ai_responses_used: Optional[Dict] = Field(default=None, sa_column=Column(JSON))
    processing_time_seconds: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class Doc(SQLModel, table=True):
    __tablename__ = "doc"
    __table_args__ = {"extend_existing": True}
    id: Optional[int] = Field(default=None, primary_key=True)
    job_id: int = Field(foreign_key="job.id")
    kind: str  # "cover"|"resume"|"portfolio"
    path: str
    ai_generated: bool = False  # Whether this document was AI-generated
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Profile(SQLModel, table=True):
    __tablename__ = "profile"
    __table_args__ = {"extend_existing": True}
    id: Optional[int] = Field(default=1, primary_key=True)
    profile_json: Dict = Field(sa_column=Column(JSON))  # mirrors config.profile
    preferences_json: Dict = Field(sa_column=Column(JSON))  # mirrors config.preferences
    resume_analysis: Optional[Dict] = Field(default=None, sa_column=Column(JSON))  # AI analysis of resume
    suggested_job_titles: List[str] = Field(default_factory=list, sa_column=Column(JSON))
    suggested_keywords: List[str] = Field(default_factory=list, sa_column=Column(JSON))
    last_updated: datetime = Field(default_factory=datetime.utcnow)


class ScoreCache(SQLModel, table=True):
    __tablename__ = "scorecache"
    __table_args__ = (
        UniqueConstraint("job_id", "resume_sig", name="uix_job_resume_sig"),
        {"extend_existing": True},
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    job_id: int = Field(foreign_key="job.id")
    resume_sig: str  # sha1 of resume text
    score: float
    reasoning: Optional[str] = None  # AI reasoning for the score
    created_at: datetime = Field(default_factory=datetime.utcnow)


class BatchApplication(SQLModel, table=True):
    __tablename__ = "batch_application"
    __table_args__ = {"extend_existing": True}
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str  # User-defined name for the batch
    job_urls: List[str] = Field(sa_column=Column(JSON))  # URLs to process
    status: str = "pending"  # pending|processing|completed|failed
    total_jobs: int = 0
    completed_jobs: int = 0
    failed_jobs: int = 0
    settings: Optional[Dict] = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
