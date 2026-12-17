# API mocks (CP-91)

One sample response per endpoint, in the shape defined in `api/models.py`.
`tests/test_api.py` checks that every file still matches the contract.

| File | Endpoint | Request |
|---|---|---|
| `roles.json` | `GET /api/roles` | |
| `skills.json` | `GET /api/skills` | |
| `top-skills.json` | `GET /api/top-skills` | `?role=Data Analyst` |
| `skill-gap.json` | `GET /api/skill-gap` | `?skills=SQL&skills=Python&skills=Excel` |
| `compare.json` | `GET /api/compare` | `?role_a=Data Analyst&role_b=Data Engineer` |

The front end uses these when started with `npm run dev:mock`, so the Skill Gap
and Compare Roles pages can be built before their endpoints exist.
The numbers come from the sample data in `tests/fixtures/app/`.
