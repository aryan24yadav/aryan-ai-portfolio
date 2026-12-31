from typing import Literal

from pydantic import BaseModel, Field


class JDMatchRequest(BaseModel):
    job_description: str = Field(
        min_length=20,
        max_length=20000
    )


class RequirementAssessment(BaseModel):
    requirement: str = Field(min_length=2)

    priority: Literal[
        "mandatory",
        "preferred",
        "unspecified"
    ]

    matched: bool

    evidence: str = ""


class ProjectRelevance(BaseModel):
    project_name: str
    relevance: str


# This is the structure expected from the LLM.
class JDMatchAnalysis(BaseModel):

    requirements: list[RequirementAssessment] = Field(
        default_factory=list
    )

    relevant_projects: list[ProjectRelevance] = Field(
        default_factory=list
    )

    strengths: list[str] = Field(
        default_factory=list
    )

    improvement_suggestions: list[str] = Field(
        default_factory=list
    )

    summary: str


# This is the final structure returned by our API.
class JDMatchResponse(BaseModel):

    match_percentage: int = Field(
        ge=0,
        le=100
    )

    match_level: Literal[
        "Strong Match",
        "Moderate Match",
        "Low Match"
    ]

    matched_requirements: list[str]

    not_evidenced_requirements: list[str]

    relevant_projects: list[ProjectRelevance]

    strengths: list[str]

    improvement_suggestions: list[str]

    summary: str