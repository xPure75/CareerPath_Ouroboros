import Combobox from "./Combobox.jsx";

// Search all skills and collect the ones the user has, shown as removable chips.
export default function SkillPicker({ skills, selected, onChange }) {
  const options = (skills || [])
    .filter((s) => !selected.includes(s.skill))
    .map((s) => ({ value: s.skill, label: s.skill, hint: s.category }));

  return (
    <div className="skill-picker">
      <Combobox
        label="Your skills"
        options={options}
        onSelect={(skill) => onChange([...selected, skill])}
        placeholder={skills ? "Search skills to add" : "Loading skills…"}
        clearOnSelect
        disabled={!skills}
      />
      {selected.length > 0 && (
        <ul className="chips" aria-label="Selected skills">
          {selected.map((s) => (
            <li key={s} className="chip">
              {s}
              <button
                type="button"
                aria-label={`Remove ${s}`}
                onClick={() => onChange(selected.filter((x) => x !== s))}
              >
                ×
              </button>
            </li>
          ))}
          <li>
            <button type="button" className="link-button" onClick={() => onChange([])}>
              Clear all
            </button>
          </li>
        </ul>
      )}
    </div>
  );
}
