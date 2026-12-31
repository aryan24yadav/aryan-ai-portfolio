
from pydantic import BaseModel
from typing import Optional


class PersonalInfo(BaseModel):
    name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None
    summary: Optional[str] = None


class Education(BaseModel):
    institution: str
    degree: str
    branch: str
    start_year: int
    graduation_year: int
    cgpa: Optional[float] = None
    cgpa_scale: Optional[float] = None
    location: Optional[str] = None


class Skills(BaseModel):
    programming_languages: list[str] = []
    frameworks_and_libraries: list[str] = []
    databases_and_caching: list[str] = []
    networking_and_systems: list[str] = []
    devops_and_tools: list[str] = []
    computer_science_fundamentals: list[str] = []
    other: list[str] = []


class Project(BaseModel):
    name: str
    subtitle: str
    description: str
    responsibilities_and_features: list[str]
    tech_stack: list[str]
    github_url: str = ""
    live_url: str = ""


class Achievement(BaseModel):
    platform: Optional[str] = None
    highest_rating: Optional[int] = None
    achievement: str
    profile_url: str = ""


class Certification(BaseModel):
    name: str
    issuer: str
    date: str
    certificate_url: str = ""


class PositionOfResponsibility(BaseModel):
    role: str
    event: str
    period: str
    description: str


class CandidateProfile(BaseModel):
    personal_info: PersonalInfo
    education: list[Education]
    skills: Skills
    projects: list[Project]
    experience: list[dict]
    achievements: list[Achievement]
    certifications: list[Certification]
    positions_of_responsibility: list[PositionOfResponsibility]
    social_links: dict[str, str]
