import { useEffect, useState } from "react";
import TopSkillsPage from "./pages/TopSkillsPage.jsx";
import SkillGapPage from "./pages/SkillGapPage.jsx";
import CompareRolesPage from "./pages/CompareRolesPage.jsx";

const PAGES = [
  { path: "top-skills", label: "Top Skills", Page: TopSkillsPage },
  { path: "skill-gap", label: "Skill Gap", Page: SkillGapPage },
  { path: "compare", label: "Compare Roles", Page: CompareRolesPage },
];

function currentPath() {
  const path = window.location.hash.replace(/^#\/?/, "");
  return PAGES.some((p) => p.path === path) ? path : PAGES[0].path;
}

// Hash routing: switching pages never reloads the document, and links can be shared.
export default function App() {
  const [path, setPath] = useState(currentPath);

  useEffect(() => {
    const onHash = () => setPath(currentPath());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  const { label, Page } = PAGES.find((p) => p.path === path);

  useEffect(() => {
    document.title = `${label} · CareerPath`;
  }, [label]);

  return (
    <div className="app">
      <header className="header">
        <a className="brand" href="#/top-skills">
          CareerPath
        </a>
        <nav aria-label="Pages">
          <ul className="nav">
            {PAGES.map((p) => (
              <li key={p.path}>
                <a href={`#/${p.path}`} aria-current={p.path === path ? "page" : undefined}>
                  {p.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      <main className="main">
        <Page key={path} />
      </main>
      <footer className="footer">Based on LinkedIn job postings, 2023–2024.</footer>
    </div>
  );
}
