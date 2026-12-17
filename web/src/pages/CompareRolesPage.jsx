import { useState } from "react";
import { api } from "../api.js";
import { useApi } from "../useApi.js";
import RolePicker from "../components/RolePicker.jsx";
import BarChart, { pct } from "../components/BarChart.jsx";
import { ErrorMessage, Loading, Message, MockNotice } from "../components/Status.jsx";

function SkillColumn({ title, rows, empty }) {
  return (
    <div className="column">
      <h2>{title}</h2>
      {rows.length ? <BarChart rows={rows} label={title} valueLabel="of postings" /> : <p className="subtle">{empty}</p>}
    </div>
  );
}

// CP-74: pick two roles, see shared skills and the skills unique to each (CP-25).
export default function CompareRolesPage() {
  const roles = useApi(() => api.roles(), []);
  const [roleA, setRoleA] = useState("");
  const [roleB, setRoleB] = useState("");
  const ready = roleA && roleB && roleA !== roleB;
  const cmp = useApi(() => api.compare(roleA, roleB), [roleA, roleB], { skip: !ready });
  const d = cmp.data;
  const noDataA = d && d.shared.length === 0 && d.only_a.length === 0;
  const noDataB = d && d.shared.length === 0 && d.only_b.length === 0;

  return (
    <section aria-labelledby="compare-title">
      <h1 id="compare-title">Compare roles</h1>
      <p className="lead">Pick two roles to see the skills they share and the skills only one of them asks for.</p>
      <MockNotice endpoint="compare" />
      <ErrorMessage error={roles.error} />
      <div className="controls two">
        <RolePicker label="First role" roles={roles.data} value={roleA} onChange={setRoleA} />
        <RolePicker label="Second role" roles={roles.data} value={roleB} onChange={setRoleB} />
      </div>
      <div className="results" aria-live="polite">
        {!ready && !roles.error && (
          <Message>{roleA && roleA === roleB ? "Pick two different roles." : "Choose two roles to compare."}</Message>
        )}
        {cmp.loading && <Loading />}
        <ErrorMessage error={cmp.error} />
        {d && (noDataA || noDataB) && (
          <Message title={`No skill data for ${[noDataA && d.role_a, noDataB && d.role_b].filter(Boolean).join(" or ")} yet`}>
            Pick another role to compare.
          </Message>
        )}
        {d && !noDataA && !noDataB && (
          <div className="compare-grid">
            <SkillColumn title={`Only ${d.role_a}`} rows={d.only_a} empty="Nothing unique to this role." />
            <div className="column">
              <h2>Both roles</h2>
              {d.shared.length ? (
                <table className="shared-table">
                  <thead>
                    <tr>
                      <th scope="col">Skill</th>
                      <th scope="col">{d.role_a}</th>
                      <th scope="col">{d.role_b}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {d.shared.map((s) => (
                      <tr key={s.skill}>
                        <th scope="row">{s.skill}</th>
                        <td>{pct(s.share_a)}</td>
                        <td>{pct(s.share_b)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="subtle">These roles share no skills.</p>
              )}
            </div>
            <SkillColumn title={`Only ${d.role_b}`} rows={d.only_b} empty="Nothing unique to this role." />
          </div>
        )}
      </div>
    </section>
  );
}
