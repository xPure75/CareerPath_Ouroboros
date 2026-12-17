// Horizontal bars, one per row. Values are shares from 0 to 1.
export function pct(share) {
  return `${Math.round(share * 100)}%`;
}

export default function BarChart({ rows, label, showRank = false, valueLabel }) {
  return (
    <ol className="bar-chart" aria-label={label}>
      {rows.map((r) => (
        <li key={r.skill} className="bar-row">
          {showRank && <span className="bar-rank">{r.rank}</span>}
          <span className="bar-label">{r.skill}</span>
          <span className="bar-track" aria-hidden="true">
            <span className="bar-fill" style={{ width: pct(r.share) }} />
          </span>
          <span className="bar-value">
            {pct(r.share)}
            {valueLabel && <span className="visually-hidden"> {valueLabel}</span>}
          </span>
        </li>
      ))}
    </ol>
  );
}
