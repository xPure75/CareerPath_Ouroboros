"""API contract (CP-91): the JSON shape of every endpoint.

Pages and endpoints are built against these models at the same time. Sample
responses for each endpoint are in web/mocks/. Shares are fractions from 0 to 1
(0.42 means 42% of the role's postings ask for the skill).

Endpoint              Owner   Model
GET /api/roles        CP-71   list[Role]
GET /api/skills       CP-71   list[Skill]
GET /api/top-skills   CP-22   TopSkillsResponse      ?role=Data Analyst&n=10
GET /api/skill-gap    CP-32   SkillGapResponse       ?skills=SQL&skills=Python
GET /api/compare      CP-92   CompareResponse        ?role_a=...&role_b=...

Errors use FastAPI's default shape, {"detail": "..."}: 404 for an unknown role,
422 for a missing or invalid parameter.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class Role(BaseModel):
    role: str
    postings: int = Field(description="Postings for this role in the dataset")


class Skill(BaseModel):
    skill: str
    category: str
    postings: int = Field(description="Postings that ask for this skill, across all roles")


class RankedSkill(BaseModel):
    rank: int = Field(description="1 = most asked for; ties share a rank (1, 2, 2, 4)")
    skill: str
    category: str
    postings: int = Field(description="Postings for the role that ask for this skill")
    share: float = Field(ge=0, le=1, description="postings / the role's postings")


class TopSkillsResponse(BaseModel):
    role: str
    role_postings: int
    skills: list[RankedSkill] = Field(description="Empty when the role has no skill data (CP-44)")


class MissingSkill(BaseModel):
    skill: str
    share: float = Field(ge=0, le=1, description="Share of the role's postings that ask for it")


class RoleMatch(BaseModel):
    role: str
    match_score: float = Field(ge=0, le=1, description="How well the user's skills cover the role")
    matched_skills: list[str]
    missing_skills: list[MissingSkill] = Field(description="In-demand skills the user lacks, most asked for first")


class SkillGapResponse(BaseModel):
    skills: list[str] = Field(description="The skills the user picked, as standard names")
    matches: list[RoleMatch] = Field(description="Closest roles first; empty when nothing matches")


class SharedSkill(BaseModel):
    skill: str
    share_a: float = Field(ge=0, le=1)
    share_b: float = Field(ge=0, le=1)


class RoleSkillShare(BaseModel):
    skill: str
    share: float = Field(ge=0, le=1)


class CompareResponse(BaseModel):
    role_a: str
    role_b: str
    shared: list[SharedSkill]
    only_a: list[RoleSkillShare]
    only_b: list[RoleSkillShare]
