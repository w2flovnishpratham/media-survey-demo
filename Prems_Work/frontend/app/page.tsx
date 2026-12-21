"use client";
import { useCallback, useEffect, useState } from "react";

type Counts = { positive: number; negative: number; mixed: number; neutral: number; total: number };
type Run = {
  run_id: string; status: "VALIDATED" | "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED"; stage: string | null;
  error: string | null; created_at: number; elapsed_seconds: number; agency_name: string; client_name: string;
  campaigns: string[]; summary: { overall: Counts; direction: Record<string, Counts>; method?: { mode: "ai" | "rules"; model: string | null; note: string | null } } | null;
  most_critical: string[]; artifacts: { id: string; name: string; url: string }[];
};

const STAGES: [string, string][] = [
  ["load", "Read files"], ["normalize", "Clean text"], ["rules", "Load rules"], ["classify", "Classify sentiment"],
  ["themes", "Tag themes"], ["cuts", "Count results"], ["slides", "Choose content"], ["workbook", "Write workbooks"],
  ["quote_audit", "Check quotes"], ["integrity", "Check totals"], ["build_decks", "Build PPT"],
];
const DIRECTIONS: Record<string, string> = { agency_to_client: "Agency about client", client_to_agency: "Client about agency" };
const STATUS: Record<Run["status"], [string, string]> = {
  VALIDATED: ["Ready", "bg-slate-200 text-slate-800"], QUEUED: ["Queued", "bg-amber-100 text-amber-900"],
  RUNNING: ["Running", "bg-blue-100 text-blue-900"], COMPLETED: ["Completed", "bg-emerald-100 text-emerald-900"],
  FAILED: ["Failed", "bg-red-100 text-red-900"],
};
const TONES: [keyof Counts, string][] = [["positive", "#2E8B6F"], ["negative", "#C8553D"], ["mixed", "#D9A441"], ["neutral", "#9AA3B2"]];
const busy = (r?: Run | null) => r?.status === "RUNNING" || r?.status === "QUEUED";
const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const field = "h-10 w-full rounded-md border border-line bg-white px-3 text-sm";

async function api<T>(url: string, init?: RequestInit): Promise<T> {
  const reply = await fetch(url, init).catch(() => { throw new Error("The app is not reachable. Check that it is still running."); });
  const data = await reply.json().catch(() => null);
  if (!reply.ok) throw new Error(typeof data?.detail === "string" ? data.detail : `Request failed (${reply.status}).`);
  return data as T;
}

function Badge({ status }: { status: Run["status"] }) {
  return <span className={`inline-block rounded px-2 py-0.5 text-xs font-semibold ${STATUS[status][1]}`}>{STATUS[status][0]}</span>;
}

function Upload({ title, hint, file, disabled, onPick }: { title: string; hint: string; file: File | null; disabled: boolean; onPick: (f: File | null) => void }) {
  const [over, setOver] = useState(false);
  return (
    <label
      onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); if (!disabled) onPick(e.dataTransfer.files[0] ?? null); }}
      className={`flex min-h-36 flex-col justify-between gap-3 rounded-lg border bg-white p-5 focus-within:border-accent ${disabled ? "opacity-60" : "cursor-pointer hover:border-accent"} ${over ? "border-accent" : "border-line"}`}>
      <span><span className="block font-semibold">{title}</span><span className="mt-1 block text-sm text-muted">{hint}</span></span>
      <span className="flex min-w-0 items-center gap-3 text-sm">
        <span className="shrink-0 rounded-md border border-line px-3 py-1.5 font-medium">{file ? "Change file" : "Choose file"}</span>
        <span className="truncate text-muted">{file ? file.name : "or drop an .xlsx here"}</span>
      </span>
      <input type="file" accept=".xlsx" disabled={disabled} className="sr-only" aria-label={title}
        onChange={(e) => { onPick(e.target.files?.[0] ?? null); e.target.value = ""; }} />
    </label>
  );
}

function Bar({ label, c }: { label: string; c: Counts }) {
  return (
    <div>
      <p className="mb-1 text-sm">{label} <span className="text-muted">({c.total})</span></p>
      <div className="flex h-6 gap-0.5 overflow-hidden rounded">
        {TONES.filter(([k]) => c[k]).map(([k, color]) => (
          <div key={k} title={`${k}: ${c[k]}`} style={{ flexGrow: c[k], background: color }} className="basis-0 text-center text-xs font-semibold leading-6 text-white">{c[k]}</div>
        ))}
      </div>
    </div>
  );
}

function Status({ run }: { run: Run | null }) {
  if (!run) return <p className="text-sm text-muted">No runs yet. Choose both files and generate a report.</p>;
  const at = STAGES.findIndex(([k]) => k === run.stage);
  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between" aria-live="polite">
        <Badge status={run.status} />
        <span className="text-3xl font-semibold" aria-label="Elapsed time">{clock(run.elapsed_seconds)}</span>
      </div>
      {busy(run) && <>
        <ol className="space-y-1.5 text-sm">
          {STAGES.map(([key, label], i) => (
            <li key={key} aria-current={i === at ? "step" : undefined} className={`flex gap-3 ${i === at ? "font-semibold" : i < at ? "" : "text-muted"}`}>
              <span className="w-4 text-accent" aria-hidden>{i < at ? "✓" : i === at ? "→" : ""}</span>{label}
            </li>
          ))}
        </ol>
        <p className="text-sm text-muted">The stages are real. Without AI, the waiting time is simulated.</p>
      </>}
      {run.status === "FAILED" && <p role="alert" className="rounded-md bg-red-50 p-3 text-sm text-red-900">{run.error}</p>}
      {run.status === "VALIDATED" && <p className="text-sm text-muted">Files are checked, but this run was not started.</p>}
      {run.status === "COMPLETED" && run.summary && <>
        {Object.entries(run.summary.direction).map(([d, c]) => <Bar key={d} label={DIRECTIONS[d]} c={c} />)}
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted">
          {TONES.map(([k, color]) => <li key={k} className="flex items-center gap-1.5 capitalize"><span className="size-2.5 rounded-sm" style={{ background: color }} />{k}</li>)}
        </ul>
        <p className="break-words text-sm text-muted">{run.summary.method?.mode === "ai" ? `Labelled by AI: ${run.summary.method.model}` : "Labelled by keyword rules, no AI"}</p>
        {run.summary.method?.note && <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-900">{run.summary.method.note}</p>}
        {run.artifacts.map((a) => <a key={a.id} href={a.url} className="block rounded-md bg-accent px-4 py-2.5 text-center font-semibold text-white hover:bg-ink">Download PPT</a>)}
      </>}
    </div>
  );
}

export default function Page() {
  const [agency, setAgency] = useState<File | null>(null);
  const [client, setClient] = useState<File | null>(null);
  const [runs, setRuns] = useState<Run[]>([]);
  const [shown, setShown] = useState<Run[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [filters, setFilters] = useState({ status: "", date_from: "", date_to: "", campaign: "", direction: "" });
  const [error, setError] = useState("");
  const [offline, setOffline] = useState("");
  const [sending, setSending] = useState(false);
  const [loaded, setLoaded] = useState(false);

  const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString();
  const refresh = useCallback(async () => {
    try {
      const all = await api<Run[]>("/api/runs");
      const filtered = query ? await api<Run[]>(`/api/runs?${query}`) : all;
      setRuns(all); setShown(filtered); setOffline(""); setLoaded(true);
    } catch (e) { setOffline((e as Error).message); }
  }, [query]);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 2000);
    return () => clearInterval(timer);
  }, [refresh]);

  const current = runs.find((r) => r.run_id === selected) ?? runs.find(busy) ?? runs[0] ?? null;
  const locked = sending || runs.some(busy);
  const campaigns = [...new Set(runs.flatMap((r) => r.campaigns))].sort();
  const set = (key: keyof typeof filters) => (e: { target: { value: string } }) => setFilters({ ...filters, [key]: e.target.value });

  async function generate() {
    if (!agency || !client || locked) return;
    setSending(true); setError("");
    try {
      const form = new FormData();
      form.append("agency_file", agency); form.append("client_file", client);
      const run = await api<Run>("/api/runs", { method: "POST", body: form });
      setSelected(run.run_id);
      await api(`/api/runs/${run.run_id}/start`, { method: "POST" });
      await refresh();
    } catch (e) { setError((e as Error).message); }
    setSending(false);
  }

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">Media survey reports</h1>
        <span className="rounded border border-amber-300 bg-amber-50 px-2.5 py-1 text-sm font-medium text-amber-900">Sample data demo</span>
      </header>
      {offline && <p role="alert" className="mb-6 rounded-md bg-red-50 p-3 text-sm text-red-900">{offline}</p>}

      <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
        <section aria-labelledby="new">
          <h2 id="new" className="mb-3 text-lg font-semibold">New report</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Upload title="Agency comments" hint="What the agency says about the client" file={agency} disabled={locked} onPick={(f) => { setAgency(f); setError(""); }} />
            <Upload title="Client comments" hint="What the client says about the agency" file={client} disabled={locked} onPick={(f) => { setClient(f); setError(""); }} />
          </div>
          <p className="mt-3 text-sm text-muted">Each file needs two columns: Campaign and Comment.</p>
          {error && <p role="alert" className="mt-3 rounded-md bg-red-50 p-3 text-sm text-red-900">{error}</p>}
          <button onClick={generate} disabled={!agency || !client || locked}
            className="mt-4 rounded-md bg-accent px-6 py-2.5 font-semibold text-white hover:bg-ink disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-600">
            {sending ? "Checking files…" : locked ? "Report in progress" : "Generate report"}
          </button>
        </section>
        <section aria-labelledby="status" className="rounded-lg border border-line bg-white p-5">
          <h2 id="status" className="mb-4 text-lg font-semibold">{!current || current === runs[0] ? "Latest run" : "Selected run"}</h2>
          {loaded ? <Status run={current} /> : <p className="text-sm text-muted">Loading…</p>}
        </section>
      </div>

      <section aria-labelledby="history" className="mt-10">
        <h2 id="history" className="mb-3 text-lg font-semibold">Run history</h2>
        <div className="mb-4 grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-5">
          <label>Status<select value={filters.status} onChange={set("status")} className={field}><option value="">All</option>
            {Object.entries(STATUS).map(([k, [label]]) => <option key={k} value={k}>{label}</option>)}</select></label>
          <label>From<input type="date" value={filters.date_from} onChange={set("date_from")} className={field} /></label>
          <label>To<input type="date" value={filters.date_to} onChange={set("date_to")} className={field} /></label>
          <label>Campaign<select value={filters.campaign} onChange={set("campaign")} className={field}><option value="">All</option>
            {campaigns.map((c) => <option key={c}>{c}</option>)}</select></label>
          <label>Most negative direction<select value={filters.direction} onChange={set("direction")} className={field}><option value="">All</option>
            {Object.entries(DIRECTIONS).map(([k, label]) => <option key={k} value={k}>{label}</option>)}</select></label>
        </div>
        <div className="overflow-x-auto rounded-lg border border-line bg-white">
          <table className="w-full min-w-[760px] text-left text-sm">
            <thead className="border-b border-line text-muted"><tr>
              {["Created", "Status", "Files", "Comments", "Most negative direction", "Time", "Report"].map((h) => <th key={h} className="px-4 py-3 font-medium">{h}</th>)}
            </tr></thead>
            <tbody>
              {shown.map((r) => (
                <tr key={r.run_id} className={`border-b border-line last:border-0 ${r === current || r.run_id === current?.run_id ? "bg-blue-50/60" : ""}`}>
                  <td className="whitespace-nowrap px-4 py-3"><button className="font-medium text-accent hover:underline" onClick={() => setSelected(r.run_id)}>
                    {new Date(r.created_at * 1000).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}</button></td>
                  <td className="px-4 py-3"><Badge status={r.status} /></td>
                  <td className="max-w-56 px-4 py-3"><span className="block truncate" title={r.agency_name}>{r.agency_name}</span><span className="block truncate" title={r.client_name}>{r.client_name}</span></td>
                  <td className="px-4 py-3">{r.summary?.overall.total ?? ""}</td>
                  <td className="px-4 py-3">{r.most_critical.length > 1 ? "Equal" : DIRECTIONS[r.most_critical[0]] ?? ""}</td>
                  <td className="px-4 py-3">{r.elapsed_seconds ? clock(r.elapsed_seconds) : ""}</td>
                  <td className="whitespace-nowrap px-4 py-3">{r.artifacts.map((a) => <a key={a.id} href={a.url} className="font-medium text-accent hover:underline">Download PPT</a>)}</td>
                </tr>
              ))}
              {loaded && !shown.length && <tr><td colSpan={7} className="px-4 py-8 text-center text-muted">{runs.length ? "No runs match these filters." : "Finished reports will appear here."}</td></tr>}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
