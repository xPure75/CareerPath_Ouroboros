import { useState } from "react";
import { api } from "../api.js";
import { useApi } from "../useApi.js";
import RolePicker from "../components/RolePicker.jsx";
import BarChart from "../components/BarChart.jsx";
import { ErrorMessage, Loading, Message } from "../components/Status.jsx";

// CP-72: pick a role, see the 10 skills its postings ask for most (CP-22).
export default function TopSkillsPage() {
  const roles = useApi(() => api.roles(), []);
  const [role, setRole] = useState("");
  const top = useApi(() => api.topSkills(role), [role], { skip: !role });

  return (
    <section aria-labelledby="top-skills-title">
      <h1 id="top-skills-title">Top skills by role</h1>
      <p className="lead">Pick a role to see the 10 skills employers ask for most.</p>
      <ErrorMessage error={roles.error} />
      <div className="controls">
        <RolePicker label="Target role" roles={roles.data} value={role} onChange={setRole} />
      </div>
      <div className="results" aria-live="polite">
        {!role && !roles.error && <Message>Choose a role to get started.</Message>}
        {top.loading && <Loading />}
        <ErrorMessage error={top.error} />
        {top.data && top.data.skills.length === 0 && (
          <Message title={`No skill data for ${top.data.role} yet`}>
            None of its {top.data.role_postings.toLocaleString()} postings named a skill we track. Try a related role.
          </Message>
        )}
        {top.data && top.data.skills.length > 0 && (
          <>
            <h2>
              {top.data.role}
              <span className="subtle"> · {top.data.role_postings.toLocaleString()} postings</span>
            </h2>
            <BarChart
              rows={top.data.skills}
              showRank
              label={`Top skills for ${top.data.role}`}
              valueLabel="of postings"
            />
            <p className="note">Share of this role's postings that ask for each skill.</p>
          </>
        )}
      </div>
    </section>
  );
}
