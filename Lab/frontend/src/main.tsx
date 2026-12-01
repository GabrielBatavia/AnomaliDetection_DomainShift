import React, { Suspense, lazy, useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Link,
  NavLink,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  Home,
  History,
  FileText,
  Activity,
  Terminal,
  Database,
  BookOpen,
  Workflow,
  Library,
  FlaskConical,
  ChartNoAxesCombined,
  ScanSearch,
  ClipboardCheck,
  Presentation,
  CalendarDays,
  Archive,
  Settings as SettingsIcon,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  GitPullRequest,
} from "lucide-react";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/jetbrains-mono/400.css";
import "katex/dist/katex.min.css";
import "./styles.css";
import { api, useResource } from "./common";
import { EvidenceContext } from "./Scientific";
import {
  Overview,
  Journey,
  Dataset,
  Results,
  Inspector,
  Review,
  Knowledge,
} from "./Research";
import { Live } from "./Live";
import { Studio, Meetings } from "./Academic";
import { Decisions, Archives, Settings } from "./Settings";
const ResearchPages = lazy(() =>
  import("./Editor").then((m) => ({ default: m.ResearchPages })),
);
const groups = [
  [
    "Workspace",
    [
      ["/", "Overview", Home],
      ["/journey", "Research journey", History],
      ["/pages", "Research pages", FileText],
    ],
  ],
  [
    "Laboratory",
    [
      ["/live", "Live lab", Activity],
      ["/sessions", "Agent sessions", FlaskConical],
      ["/logs", "Terminal logs", Terminal],
      ["/resources", "System resources", ChartNoAxesCombined],
    ],
  ],
  [
    "Scientific research",
    [
      ["/dataset", "Dataset", Database],
      ["/theory", "Theory", BookOpen],
      ["/methodology", "Methodology", Workflow],
      ["/literature", "Literature", Library],
      ["/experiments", "Experiments", FlaskConical],
      ["/results", "Results", ChartNoAxesCombined],
      ["/inspector", "Image inspector", ScanSearch],
      ["/review", "Scientific review", ClipboardCheck],
      ["/decisions", "Research decisions", GitPullRequest],
    ],
  ],
  [
    "Academic",
    [
      ["/presentations", "Presentation studio", Presentation],
      ["/meetings", "Supervisor meetings", CalendarDays],
      ["/archives", "Documents and archives", Archive],
    ],
  ],
  ["Settings", [["/settings", "Settings and integration", SettingsIcon]]],
] as any;

function App() {
  const location = { ...useLocation(), reload: () => window.location.reload() };
  const [collapsed, setCollapsed] = useState(innerWidth < 800),
    [search, setSearch] = useState(false);
  const evidence = useResource("/evidence");
  const returnTo = sessionStorage.getItem("lab-presentation-return");
  const current = groups
    .flatMap((g) => g[1])
    .find(([path]) =>
      path === "/"
        ? location.pathname === "/"
        : location.pathname.startsWith(path),
    );
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setSearch((s) => !s);
      }
      if (e.key === "Escape") {
        setSearch(false);
        if (innerWidth < 800) setCollapsed(true);
      }
    };
    addEventListener("keydown", handler);
    return () => removeEventListener("keydown", handler);
  }, []);
  useEffect(() => {
    document.title = `${current?.[1] ?? "Workspace"} | Lab`;
    document.querySelector("main")?.scrollTo(0, 0);
  }, [location.pathname]);
  return (
    <EvidenceContext.Provider value={evidence.data}>
      <div className={"app " + (collapsed ? "collapsed" : "")}>
        <aside className="sidebar" inert={search}>
          <div className="brand">
            <Link to="/">
              Lab<span>Personal Research Workspace</span>
            </Link>
            <button
              aria-label="Collapse sidebar"
              onClick={() => setCollapsed(true)}
            >
              <PanelLeftClose size={18} />
            </button>
          </div>
          <button className="search-button" onClick={() => setSearch(true)}>
            <Search size={17} />
            Search workspace<kbd>Ctrl K</kbd>
          </button>
          <nav aria-label="Main navigation">
            {groups.map(([label, items]) => (
              <section key={label}>
                <h2>{label}</h2>
                {items.map(([path, title, Icon]) => (
                  <NavLink
                    key={path}
                    to={path}
                    end={path === "/"}
                    onClick={() => {
                      if (innerWidth < 800) setCollapsed(true);
                    }}
                  >
                    <Icon size={18} />
                    <span>{title}</span>
                  </NavLink>
                ))}
              </section>
            ))}
          </nav>
          <div className="sidebar-footer">
            Single project · Localhost only
            <br />
            Monitoring mode
          </div>
        </aside>
        <div
          className="main-column"
          inert={search || (!collapsed && innerWidth < 800)}
        >
          <header>
            <div className="breadcrumbs">
              <button
                aria-label={collapsed ? "Open sidebar" : "Collapse sidebar"}
                aria-expanded={!collapsed}
                onClick={() => setCollapsed(!collapsed)}
              >
                {collapsed ? (
                  <PanelLeftOpen size={19} />
                ) : (
                  <PanelLeftClose size={19} />
                )}
              </button>
              <Link to="/">Lab</Link>
              <span>/</span>
              <span>{current?.[1] ?? "Workspace"}</span>
            </div>
            <span className="local-label">Protected research · Read only</span>
          </header>
          {returnTo && !location.pathname.startsWith("/presentations") && (
            <div className="return-bar">
              <Link to={returnTo}>
                Return to presentation at the saved slide
              </Link>
              <button
                onClick={() => {
                  sessionStorage.removeItem("lab-presentation-return");
                  location.reload();
                }}
              >
                Dismiss return link
              </button>
            </div>
          )}
          <main id="main-content">
            <Suspense fallback={<p role="status">Loading document editor…</p>}>
              <Routes>
                <Route path="/" element={<Overview />} />
                <Route path="/journey" element={<Journey />} />
                <Route path="/pages/:id?" element={<ResearchPages />} />
                {["live", "sessions", "logs", "resources"].map((mode) => (
                  <Route
                    key={mode}
                    path={"/" + mode}
                    element={<Live mode={mode} />}
                  />
                ))}
                <Route path="/dataset" element={<Dataset />} />
                {["theory", "methodology", "literature", "experiments"].map(
                  (kind) => (
                    <Route
                      key={kind}
                      path={"/" + kind}
                      element={<Knowledge key={kind} kind={kind} />}
                    />
                  ),
                )}
                <Route path="/results" element={<Results />} />
                <Route path="/inspector" element={<Inspector />} />
                <Route path="/review" element={<Review />} />
                <Route path="/decisions" element={<Decisions />} />
                <Route path="/presentations/:id?" element={<Studio />} />
                <Route path="/meetings" element={<Meetings />} />
                <Route path="/archives" element={<Archives />} />
                <Route path="/settings" element={<Settings />} />
                <Route
                  path="*"
                  element={
                    <>
                      <h1>Page not found</h1>
                      <Link to="/">Open research overview</Link>
                    </>
                  }
                />
              </Routes>
            </Suspense>
          </main>
        </div>
        {search && <SearchDialog close={() => setSearch(false)} />}
      </div>
    </EvidenceContext.Provider>
  );
}
function SearchDialog({ close }) {
  const previousFocus = useRef(document.activeElement as HTMLElement);
  useEffect(() => () => previousFocus.current?.focus(), []);
  const [q, setQ] = useState(""),
    [rows, setRows] = useState<any[]>([]),
    [error, setError] = useState("");
  const navigate = useNavigate();
  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      if (!q.trim()) {
        setRows([]);
        return;
      }
      api("/search?q=" + encodeURIComponent(q))
        .then((r) => {
          if (active) {
            setRows(r.results);
            setError("");
          }
        })
        .catch((e) => active && setError(e.message));
    }, 200);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [q]);
  function open(r) {
    const id = encodeURIComponent(r.entity_id);
    const paths = {
      page: "/pages/" + id,
      image: "/inspector?image=" + id,
      dataset_image: "/inspector?image=" + id,
      finding: "/review?record=" + id,
      claim: "/review?record=" + id,
      proposed_claim: "/review?record=" + id,
      literature: "/literature?q=" + id,
      experiment: "/experiments?q=" + id,
      session: "/sessions?session=" + id,
      meeting: "/meetings?meeting=" + id,
      presentation: "/presentations/" + id,
      artifact: "/archives?q=" + id,
      theory: "/theory?q=" + id,
    };
    navigate(paths[r.entity_type] ?? "/archives?q=" + id);
    close();
  }
  return (
    <div className="modal-backdrop" onClick={close}>
      <section
        role="dialog"
        aria-modal="true"
        aria-label="Global search"
        className="search-dialog"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="toolbar">
          <label>
            Search research pages, results, images and review
            <input
              autoFocus
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && rows[0]) open(rows[0]);
              }}
            />
          </label>
          <button onClick={close}>Close</button>
        </div>
        {error && <p role="alert">{error}</p>}
        <div className="search-results">
          {rows.map((r) => (
            <button key={r.entity_type + r.entity_id} onClick={() => open(r)}>
              <small>
                {r.entity_type} · {r.subtitle}
              </small>
              <strong>{r.title}</strong>
              <span>{r.snippet?.replace(/<\/?mark>/g, "")}</span>
            </button>
          ))}
          {q && !rows.length && <p>No matching indexed records.</p>}
        </div>
      </section>
    </div>
  );
}
api("/ui-session")
  .then(() =>
    createRoot(document.getElementById("root")!).render(
      <BrowserRouter>
        <App />
      </BrowserRouter>,
    ),
  )
  .catch((e) => {
    createRoot(document.getElementById("root")!).render(
      <p role="alert">Lab could not establish a local session. {e.message}</p>,
    );
  });
