"""CareerPath API and web server (CP-71).

Run from the repo root:

    uvicorn api.main:app --reload

The API is under /api. The built front end (web/dist/, from `npm run build` in
web/) is served at /, so the site and the API share one address. Feature
owners add their endpoints here: /api/skill-gap (CP-32), /api/compare (CP-92).
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles

from . import data as app_data
from .models import CompareResponse, Role, Skill, SkillGapResponse, TopSkillsResponse
from compare_roles import compare_roles
from skill_gap import match_roles
from top_skills import DEFAULT_N, UnknownRoleError, top_skills

WEB_DIST = Path(__file__).resolve().parent.parent / "web" / "dist"


def create_app(data_dir: str | Path | None = None, web_dist: Path | None = WEB_DIST) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.data = app_data.load_app_data(data_dir)  # once, at startup
        yield

    app = FastAPI(title="CareerPath API", lifespan=lifespan)

    def get_data(request: Request) -> app_data.AppData:
        return request.app.state.data

    @app.get("/api/roles", response_model=list[Role])
    def roles(request: Request):
        """Every role with its posting count, most postings first."""
        return get_data(request).roles

    @app.get("/api/skills", response_model=list[Skill])
    def skills(request: Request):
        """Every skill with its category and posting count, most asked for first."""
        return get_data(request).skills

    @app.get("/api/top-skills", response_model=TopSkillsResponse)
    def get_top_skills(
        request: Request,
        role: str = Query(min_length=1),
        n: int = Query(DEFAULT_N, ge=1, le=50),
    ):
        """The role's most asked-for skills (CP-22). Empty list if the role has no skill data."""
        counts = get_data(request).counts
        try:
            ranked = top_skills(role, n, counts)
        except UnknownRoleError as e:
            raise HTTPException(status_code=404, detail=str(e)) from None
        name = counts.resolve(role)
        return {"role": name, "role_postings": counts.roles[name], "skills": ranked}

    @app.get("/api/skill-gap", response_model=SkillGapResponse)
    def get_skill_gap(
        request: Request,
        skills: list[str] = Query(default=[]),
    ):
        """Rank roles matching the user's skills and list missing in-demand skills (CP-32)."""
        counts = get_data(request).counts
        raw_skills = [part for item in skills for part in item.split(",")]
        return match_roles(raw_skills, counts=counts)

    @app.get("/api/compare", response_model=CompareResponse)
    def get_compare(
        request: Request,
        role_a: str = Query(min_length=1),
        role_b: str = Query(min_length=1),
    ):
        """Skills two roles share and the ones only each asks for (CP-25)."""
        try:
            return compare_roles(role_a, role_b, get_data(request).counts)
        except UnknownRoleError as e:
            raise HTTPException(status_code=404, detail=str(e)) from None

    if web_dist and web_dist.is_dir():
        app.mount("/", StaticFiles(directory=web_dist, html=True), name="web")

    return app


app = create_app()
