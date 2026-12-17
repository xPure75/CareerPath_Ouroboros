import Combobox from "./Combobox.jsx";

export default function RolePicker({ label = "Role", roles, value, onChange }) {
  const options = (roles || []).map((r) => ({
    value: r.role,
    label: r.role,
    hint: `${r.postings.toLocaleString()} postings`,
  }));
  return (
    <Combobox
      label={label}
      options={options}
      value={value || ""}
      onSelect={onChange}
      placeholder={roles ? "Search roles" : "Loading roles…"}
      disabled={!roles}
    />
  );
}
