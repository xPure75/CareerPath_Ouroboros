import { useState } from "react";
import { api } from "../api.js";
import { useApi } from "../useApi.js";
import SkillPicker from "../components/SkillPicker.jsx";
import { pct } from "../components/BarChart.jsx";
import { ErrorMessage, Loading, Message, MockNotice } from "../components/Status.jsx";

// CP-73: pick your skills, see the closest roles and what each is missing (CP-32).
export default function SkillGapPage() {
  const skills = useApi(() => api.skills(), []);
  const [mine, setMine] = useState([]);
  const gap = useApi(() => api.skillGap(mine), [mine.join("|")], { skip: mine.length === 0 });

  return (
    <section aria-labelledby="skill-gap-title">
      <h1 id="skill-gap-title">Find your skill gaps</h1>
      <p className="lead">Add the skills you have. We'll show the roles that fit best and the in-demand skills you're missing.</p>
      <MockNotice endpoint="skill-gap" />
      <ErrorMessage error={skills.error} />
      <div className="controls">
        <SkillPicker skills={skills.data} selected={mine} onChange={setMine} />
      </div>
      <div className="results" aria-live="polite">
        {mine.length === 0 && !skills.error && <Message>Add at least one skill to see matching roles.</Message>}
        {gap.loading && <Loading>Finding roles…</Loading>}
        <ErrorMessage error={gap.error} />
        {gap.data && gap.data.matches.length === 0 && (
          <Message title="No roles match these skills">Try adding a broader skill, such as SQL or Excel.</Message>
        )}
        {gap.data && gap.data.matches.length > 0 && (
          <ol className="match-list">
            {gap.data.matches.map((m) => (
              <li key={m.role} className="card">
                <div className="card-head">
                  <h2>{m.role}</h2>
                  <span className="score">{pct(m.match_score)} match</span>
                </div>
                <span className="bar-track" aria-hidden="true">
                  <span className="bar-fill" style={{ width: pct(m.match_score) }} />
                </span>
                {m.matched_skills.length > 0 && (
                  <p className="subtle">You have: {m.matched_skills.join(", ")}</p>
                )}
                {m.missing_skills.length > 0 ? (
                  <>
                    <h3>Skills to learn</h3>
                    <ul className="missing">
                      {m.missing_skills.map((s) => (
                        <li key={s.skill}>
                          <span>{s.skill}</span>
                          <span className="subtle">in {pct(s.share)} of postings</span>
                        </li>
                      ))}
                    </ul>
                  </>
                ) : (
                  <p>You have every in-demand skill for this role.</p>
                )}
              </li>
            ))}
          </ol>
        )}
      </div>
    </section>
  );
}
