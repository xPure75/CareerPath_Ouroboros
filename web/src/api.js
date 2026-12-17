// The only way pages get data: every call goes to the FastAPI server under /api.
// In `npm run dev:mock`, endpoints listed in VITE_MOCKS answer from web/mocks/.

const mockFiles = import.meta.glob("../mocks/*.json", { import: "default" });
const mocked = new Set(
  (import.meta.env.VITE_MOCKS || "").split(",").map((s) => s.trim()).filter(Boolean),
);

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

export function isMocked(endpoint) {
  return mocked.has(endpoint);
}

async function get(endpoint, params = {}) {
  if (mocked.has(endpoint)) {
    const load = mockFiles[`../mocks/${endpoint}.json`];
    if (load) return load();
  }
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    for (const v of [].concat(value)) query.append(key, v);
  }
  const qs = query.toString();
  let res;
  try {
    res = await fetch(`/api/${endpoint}${qs ? `?${qs}` : ""}`);
  } catch {
    throw new ApiError("Can't reach the CareerPath server. Is it running?", 0);
  }
  if (!res.ok) {
    let detail = "";
    try {
      detail = (await res.json()).detail;
    } catch {
      /* not JSON */
    }
    if (res.status === 404 && detail === "Not Found") {
      throw new ApiError("This feature isn't available on the server yet.", 404);
    }
    throw new ApiError(typeof detail === "string" && detail ? detail : `Request failed (${res.status})`, res.status);
  }
  return res.json();
}

export const api = {
  roles: () => get("roles"),
  skills: () => get("skills"),
  topSkills: (role, n = 10) => get("top-skills", { role, n }),
  skillGap: (skills) => get("skill-gap", { skills }),
  compare: (roleA, roleB) => get("compare", { role_a: roleA, role_b: roleB }),
};
