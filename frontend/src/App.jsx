import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  AudioLines,
  Mic,
  Languages,
  Volume2,
  VolumeX,
  RotateCcw,
  ArrowUp,
  ArrowUpRight,
  Square,
  BookOpen,
  Landmark,
  Settings,
  ShieldCheck,
  ClipboardList,
  GraduationCap,
  Wrench,
  CalendarDays,
  FileText,
  Menu,
  ChevronDown,
  ExternalLink,
  Database,
  Search,
  Building2,
  MessageCircle,
  Headphones,
} from "lucide-react";
import { api } from "./api";
import { useVoice } from "./useVoice";
import "./style.css";
const pages = [
  "AI Assistant",
  "My Requests",
  "Campus Information",
  "Knowledge Base",
  "Admin Dashboard",
  "Settings",
];
const icons = [
  AudioLines,
  ClipboardList,
  Landmark,
  Database,
  ShieldCheck,
  Settings,
];
const starters = [
  [
    GraduationCap,
    "Explore programmes",
    "What B.Tech programmes does IIIT Pune offer?",
  ],
  [CalendarDays, "Academic calendar", "Academic calendar 2026"],
  [Wrench, "Report an issue", "My hostel room fan is not working"],
  [FileText, "Request a document", "Create a bonafide certificate request"],
];
const date = (s) =>
  new Date(s).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
function Icon({ title, children, onClick }) {
  return (
    <button className="icon" aria-label={title} title={title} onClick={onClick}>
      {children}
    </button>
  );
}
function Language({ v }) {
  return (
    <label className="language">
      <Languages size={18} />
      <select
        aria-label="Language"
        value={v.lang}
        onChange={(e) => v.language(e.target.value)}
      >
        <option value="auto">Auto</option>
        <option value="en">English</option>
        <option value="hi">हिन्दी</option>
      </select>
      <ChevronDown size={13} />
    </label>
  );
}
function Wave() {
  return (
    <svg
      className="waves"
      viewBox="0 0 1050 220"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="ink">
          <stop stopColor="#70caff" />
          <stop offset=".46" stopColor="#426fff" />
          <stop offset="1" stopColor="#a17aff" />
        </linearGradient>
      </defs>
      {Array.from({ length: 40 }, (_, i) => (
        <path
          key={i}
          fill="none"
          stroke="url(#ink)"
          opacity=".31"
          strokeWidth=".85"
          d={`M-10 ${118 + i * 0.9} C140 ${-55 + i * 4},215 ${260 - i * 5},355 ${119 - i * 1.5} S493 152,570 110 S700 ${-30 + i * 6},820 ${115 + i * 0.8} S960 ${45 - i},1070 ${117 - i * 1.4}`}
        />
      ))}
    </svg>
  );
}
function Draft({ value }) {
  return (
    <div className="panel">
      <p>{value}</p>
      <button
        className="primary"
        onClick={() => navigator.clipboard.writeText(value)}
      >
        Copy draft
      </button>{" "}
      <a
        href={
          "mailto:?subject=" +
          encodeURIComponent(value.split("\n")[0].slice(9)) +
          "&body=" +
          encodeURIComponent(value.split("\n").slice(2).join("\n"))
        }
      >
        Open email
      </a>
    </div>
  );
}
function Ticket({ t, action, admin }) {
  const [draft, write] = useState("");
  return (
    <details className="panel">
      <summary>
        <span className="badge">{t.status}</span>
        <b>{t.category}</b> · {t.id}
        <small>
          {t.department} · {date(t.created)}
        </small>
      </summary>
      <p>{t.description}</p>
      {t.location || t.student_details}
      {t.history.map((h) => (
        <small key={h.date}>
          {date(h.date)} · {h.status}
        </small>
      ))}
      <div className="flex gap-3 flex-wrap mt-3">
        {action &&
          ["Pending", "In Progress"].includes(t.status) &&
          (admin
            ? ["In Progress", "Resolved", "Cancelled"].filter(
                (x) => x !== t.status,
              )
            : ["Cancelled"]
          ).map((x) => (
            <button key={x} onClick={() => action(t.id, x)}>
              {admin ? x : "Cancel request"}
            </button>
          ))}
        <button
          onClick={() =>
            write(
              "Subject: " +
                t.category +
                " assistance\n\nDear " +
                t.department +
                " Team,\n\n" +
                t.description +
                "\n" +
                (t.location || t.student_details) +
                "\n\nPlease advise on the next steps.\n\nKind regards,\n[Your name]",
            )
          }
        >
          Draft email
        </button>
      </div>
      {draft && <Draft value={draft} />}
    </details>
  );
}
function Assistant({ v }) {
  const [input, type] = useState(""),
    end = useRef();
  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [v.messages, v.status]);
  const empty = !v.messages.length,
    processing = v.status === "Processing",
    talk = v.status === "Speaking",
    listen = v.status === "Listening";
  const mic = (
    <button
      type="button"
      className={"mic " + v.status}
      disabled={processing}
      aria-label={listen ? "Stop listening" : "Start microphone"}
      onClick={v.mic}
    >
      {listen ? (
        <Square fill="white" />
      ) : (
        <Mic size={empty ? 43 : 22} strokeWidth={1.9} />
      )}
    </button>
  );
  return (
    <div className="assistant">
      <div className="scroll">
        {empty ? (
          <section className="welcome">
            <div className="sound">
              <Wave />
              {mic}
            </div>
            <h1>{listen ? "Listening…" : "How can I help you today?"}</h1>
            <p>
              {listen
                ? "Tap the microphone to finish."
                : "Tap the microphone or type a message to get started."}
            </p>
            <div className="suggest">
              {starters.map(([I, title, q], i) => (
                <button key={title} onClick={() => v.send(q)}>
                  <span className={"tile c" + i}>
                    <I size={21} />
                  </span>
                  <span>
                    {title}
                    <small>{q}</small>
                  </span>
                  <ArrowUpRight size={17} />
                </button>
              ))}
            </div>
          </section>
        ) : (
          <div className="thread">
            {v.messages.map((m, i) => (
              <article key={i} className={m.user ? "user" : ""}>
                {!m.user && (
                  <b className="flex items-center gap-2 mb-2">
                    <AudioLines size={17} /> CampusDesk AI
                  </b>
                )}
                <p>{m.text}</p>
                {m.notice && <small>{m.notice}</small>}
                {m.sources?.map((s) => (
                  <a
                    className="source"
                    key={s.url}
                    href={s.url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    <ExternalLink size={16} />
                    {s.title}
                  </a>
                ))}
                {m.tickets?.map((t) => (
                  <Ticket key={t.id} t={t} />
                ))}
                {m.draft && <Draft value={m.draft} />}
                {m.pending && i === v.messages.length - 1 && (
                  <div className="panel">
                    {Object.values(m.pending).join(" · ")}
                    <small>CampusDesk only. No submission to IIIT Pune.</small>
                    <button className="primary" onClick={() => v.send("yes")}>
                      Confirm
                    </button>{" "}
                    {m.pending.location && (
                      <button
                        className="mx-3"
                        onClick={() => v.send("Change location")}
                      >
                        Change location
                      </button>
                    )}
                    <button onClick={() => v.send("no")}>Discard</button>
                  </div>
                )}
              </article>
            ))}
            <div ref={end} />
          </div>
        )}
      </div>
      <div className="bottom">
        {(!v.supported || v.error) && (
          <p role="alert">
            {v.error ||
              "Speech recognition unavailable. Try Chrome or type below."}
          </p>
        )}
        <div className="state" aria-live="polite">
          {v.partial ||
            (v.local && listen ? "Listening · tap again to finish" : v.status)}
          {talk && <button onClick={v.stop}>■ Stop speaking</button>}
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (input.trim() && !processing) {
              v.send(input);
              type("");
            }
          }}
        >
          {!empty && <span onClick={(e) => e.preventDefault()}>{mic}</span>}
          <input
            aria-label="Message"
            maxLength="800"
            value={input}
            onChange={(e) => type(e.target.value)}
            placeholder="Ask CampusDesk anything…"
          />
          <button
            className="send"
            aria-label="Send"
            disabled={!input.trim() || processing}
          >
            <ArrowUp size={22} />
          </button>
        </form>
        <small>Independent prototype · Not an official IIIT Pune service</small>
      </div>
    </div>
  );
}
function Dashboard({ page, v }) {
  const [rows, set] = useState([]),
    [stats, counts] = useState({}),
    [q, search] = useState(""),
    [filter, select] = useState(""),
    [error, warn] = useState(""),
    [key, secret] = useState(""),
    [ok, unlock] = useState(false);
  const admin = page === 4,
    kb = page === 3,
    source = kb || page === 2,
    path = admin ? "admin/requests" : source ? "knowledge/sources" : "requests";
  async function refresh() {
    try {
      warn("");
      set(await api(path, "GET", undefined, key));
      unlock(true);
      if (kb) counts(await api("knowledge/stats"));
    } catch (e) {
      warn(e.message);
    }
  }
  useEffect(() => {
    if (!admin && page !== 5) refresh();
  }, []);
  async function change(id, status) {
    if (!confirm("Change " + id + " to " + status + "?")) return;
    try {
      await api(
        path + "/" + id + (admin ? "/status" : "/cancel"),
        admin ? "PATCH" : "POST",
        admin ? { status } : { confirmed: true },
        key,
      );
      refresh();
    } catch (e) {
      warn(e.message);
    }
  }
  if (page === 5)
    return (
      <section className="dashboard">
        <div className="panel">
          Recognition language <Language v={v} />
          {v.available && (
            <label className="block my-4">
              <input
                type="checkbox"
                checked={v.offline}
                onChange={(e) => v.choose(e.target.checked)}
              />{" "}
              Use local English recognition (tap again to finish). Sends audio
              to this server for transcription. Hindi uses browser recognition.
            </label>
          )}
          <p>
            Auto uses your browser locale for Hindi or Indian English. Select
            Hindi for Devanagari input.
          </p>
          <button className="primary" onClick={v.toggle}>
            Spoken replies · {v.sound ? "On" : "Off"}
          </button>
          <p>
            Browser speech services may process audio remotely. Configured Groq
            mode sends conversation text to Groq. Avoid sensitive information.
          </p>
        </div>
      </section>
    );
  const statuses = ["Pending", "In Progress", "Resolved", "Cancelled"];
  const visible = rows.filter(
    (r) =>
      (!filter || [r.type, r.status].includes(filter)) &&
      JSON.stringify(r).toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <section className="dashboard">
      <p>
        {source
          ? "Browse indexed IIIT Pune sources."
          : "Prototype requests only · Nothing is sent to IIIT Pune."}
      </p>
      {error && <p role="alert">{error}</p>}
      {admin && !ok ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            refresh();
          }}
        >
          <input
            type="password"
            required
            placeholder="Administrator secret"
            onChange={(e) => secret(e.target.value)}
          />
          <button className="primary">Unlock</button>
        </form>
      ) : (
        <>
          {(admin || kb) && (
            <div className="metrics">
              {Object.entries(
                kb
                  ? stats
                  : {
                      Total: rows.length,
                      ...Object.fromEntries(
                        statuses.map((x) => [
                          x,
                          rows.filter((r) => r.status === x).length,
                        ]),
                      ),
                    },
              ).map(([k, x]) => (
                <div key={k}>
                  {k}
                  <b>{k === "updated" && x ? date(x) : String(x)}</b>
                </div>
              ))}
            </div>
          )}
          {page === 2 && (
            <div className="flex flex-wrap gap-4 my-5">
              {[
                "Academics",
                "Admission",
                "Life",
                "Research",
                "Administration",
                "Contact",
                "",
              ].map((x) => (
                <button key={x} onClick={() => search(x)}>
                  {x || "All"}
                </button>
              ))}
            </div>
          )}
          <form onSubmit={(e) => e.preventDefault()}>
            <Search size={18} />
            <input
              placeholder="Search…"
              value={q}
              onChange={(e) => search(e.target.value)}
            />
            <select
              aria-label="Filter"
              onChange={(e) => select(e.target.value)}
            >
              <option value="">All</option>
              {(source ? ["html", "pdf"] : statuses).map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </form>
          {!visible.length && <p>{ok ? "No matches yet." : "Loading…"}</p>}
          {visible.map((r) =>
            source ? (
              <a
                className="panel block"
                href={r.url}
                key={r.url}
                target="_blank"
                rel="noreferrer"
              >
                <ExternalLink className="float-right" size={18} />
                {r.title}
                <small>
                  {r.type.toUpperCase()} · {r.url}
                </small>
              </a>
            ) : (
              <Ticket t={r} key={r.id} action={change} admin={admin} />
            ),
          )}
        </>
      )}
    </section>
  );
}
function App() {
  const [page, go] = useState(0),
    [drawer, open] = useState(false),
    [mode, connect] = useState("Connecting");
  const v = useVoice();
  useEffect(() => {
    api("health")
      .then((x) => {
        connect(x.mode);
        v.enable(x.offline);
      })
      .catch(() => connect("Offline"));
  }, []);
  return (
    <>
      <aside className={drawer ? "open" : ""}>
        <div className="logo">
          <span>
            <AudioLines size={25} />
          </span>
          CampusDesk <em>AI</em>
        </div>
        <div className="institution">
          <Building2 size={20} />
          IIIT Pune
        </div>
        {pages.map((p, i) => {
          const I = icons[i];
          return (
            <React.Fragment key={p}>
              {[0, 4].includes(i) && <label>{i ? "Workspace" : "Menu"}</label>}
              <button
                className={page === i ? "active" : ""}
                onClick={() => {
                  v.stop();
                  go(i);
                  open(false);
                }}
              >
                <I size={19} />
                {p}
              </button>
            </React.Fragment>
          );
        })}
        <footer>
          <ShieldCheck size={18} />
          Independent demo<small>Not affiliated with IIIT Pune</small>
        </footer>
      </aside>
      {drawer && (
        <button
          className="overlay"
          aria-label="Close"
          onClick={() => open(false)}
        />
      )}
      <main>
        <header>
          <div className="mobile">
            <Icon title="Menu" onClick={() => open(true)}>
              <Menu />
            </Icon>
          </div>
          <b>{pages[page]}</b>
          <span className="online">
            {mode === "Local" || mode === "Groq" ? "Online · " + mode : mode}
          </span>
          <div className="grow" />
          {page === 0 && (
            <>
              <Language v={v} />
              <Icon
                title={v.sound ? "Mute" : "Enable audio"}
                onClick={v.toggle}
              >
                {v.sound ? <Volume2 /> : <VolumeX />}
              </Icon>
              <Icon title="Clear conversation" onClick={() => v.send("", true)}>
                <RotateCcw />
              </Icon>
            </>
          )}
        </header>
        {page === 0 ? (
          <Assistant v={v} />
        ) : (
          <Dashboard key={page} page={page} v={v} />
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
