import { useId, useMemo, useRef, useState } from "react";

// A search box with a filtered list of options (ARIA combobox pattern).
// Shared by the role picker and the skill picker.
export default function Combobox({
  label,
  options, // [{ value, label, hint }]
  onSelect,
  placeholder,
  value = "",
  clearOnSelect = false,
  disabled = false,
}) {
  const id = useId();
  const listId = `${id}-list`;
  const [text, setText] = useState(value);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const inputRef = useRef(null);

  const matches = useMemo(() => {
    const q = text.trim().toLowerCase();
    const list = q && text !== value ? options.filter((o) => o.label.toLowerCase().includes(q)) : options;
    return list.slice(0, 50);
  }, [options, text, value]);

  function choose(option) {
    onSelect(option.value);
    setText(clearOnSelect ? "" : option.label);
    setOpen(false);
    setActive(0);
  }

  function onKeyDown(e) {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setOpen(true);
      setActive((i) => Math.min(i + 1, matches.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((i) => Math.max(i - 1, 0));
    } else if (e.key === "Enter" && open && matches[active]) {
      e.preventDefault();
      choose(matches[active]);
    } else if (e.key === "Escape") {
      setOpen(false);
      setText(clearOnSelect ? "" : value);
    }
  }

  const showList = open && !disabled;

  return (
    <div className="combobox">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        ref={inputRef}
        type="text"
        role="combobox"
        autoComplete="off"
        aria-expanded={showList}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={showList && matches[active] ? `${id}-opt-${active}` : undefined}
        placeholder={placeholder}
        value={text}
        disabled={disabled}
        onChange={(e) => {
          setText(e.target.value);
          setOpen(true);
          setActive(0);
        }}
        onFocus={(e) => {
          e.target.select();
          setOpen(true);
        }}
        onBlur={() => {
          setOpen(false);
          if (!clearOnSelect) setText(value);
        }}
        onKeyDown={onKeyDown}
      />
      {showList && (
        <ul id={listId} role="listbox" className="combobox-list" aria-label={label}>
          {matches.length === 0 && <li className="combobox-empty">No matches</li>}
          {matches.map((o, i) => (
            <li
              key={o.value}
              id={`${id}-opt-${i}`}
              role="option"
              aria-selected={i === active}
              className={i === active ? "active" : undefined}
              onMouseDown={(e) => e.preventDefault() /* keep focus in the input */}
              onClick={() => choose(o)}
              onMouseEnter={() => setActive(i)}
            >
              <span>{o.label}</span>
              {o.hint && <span className="hint">{o.hint}</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
