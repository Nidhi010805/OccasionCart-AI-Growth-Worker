"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import {
  AlertTriangle,
  Check,
  CheckCircle2,
  CircleSlash,
  FlaskConical,
  KeyRound,
  LoaderCircle,
  Pause,
  Play,
  RefreshCcw,
  RotateCcw,
  Send,
  Sparkles,
  Target,
  X,
} from "lucide-react";

import {
  growthApi,
  setMerchantKey,
  type GeneratorMode,
  type GoalInfo,
  type GrowthGoal,
  type GrowthMetrics,
  type TaskDetail,
  type WorkerEvent,
  type WorkerRun,
  type WorkerTask,
} from "@/lib/api/growth";

const inr = (paise: number | null | undefined) =>
  paise == null ? "—" : `₹${(paise / 100).toLocaleString("en-IN")}`;

const pct = (v: number | null | undefined) => (v == null ? "—" : `${Math.round(v * 100)}%`);

const time = (iso: string | null) =>
  iso ? new Date(iso).toLocaleTimeString("en-IN", { hour12: false }) : "—";

const STATUS_TONE: Record<string, string> = {
  AWAITING_APPROVAL: "warn",
  APPROVED: "info",
  SENDING: "info",
  RETRYING: "warn",
  SENT: "ok",
  FAILED: "bad",
  REJECTED: "muted",
  STALE: "bad",
  SKIPPED: "muted",
  RUNNING: "info",
  PAUSED: "warn",
  COMPLETED: "ok",
  CONVERTED: "ok",
  NO_CONVERSION: "muted",
  OPTED_OUT: "bad",
};

function Badge({ value }: { value: string | null | undefined }) {
  if (!value) return <span className="gw-badge muted">—</span>;
  return <span className={`gw-badge ${STATUS_TONE[value] ?? "muted"}`}>{value}</span>;
}

export default function GrowthWorkerPage() {
  const [goals, setGoals] = useState<GoalInfo[]>([]);
  const [goal, setGoal] = useState<GrowthGoal>("RECOVER_ABANDONED_CARTS");
  const [generator, setGenerator] = useState<GeneratorMode>("template");
  const [runs, setRuns] = useState<WorkerRun[]>([]);
  const [runId, setRunId] = useState<string | null>(null);
  const [tasks, setTasks] = useState<WorkerTask[]>([]);
  const [metrics, setMetrics] = useState<GrowthMetrics | null>(null);
  const [events, setEvents] = useState<WorkerEvent[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [detail, setDetail] = useState<TaskDetail | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ tone: "ok" | "bad"; text: string } | null>(null);
  const [keyInput, setKeyInput] = useState("");
  const [outage, setOutage] = useState(false);

  const run = runs.find((r) => r.id === runId) ?? null;
  const queue = useMemo(() => tasks.filter((t) => t.status === "AWAITING_APPROVAL"), [tasks]);

  const refresh = useCallback(async (selected?: string | null) => {
    const allRuns = await growthApi.runs();
    setRuns(allRuns);
    const id = selected === undefined ? allRuns[0]?.id ?? null : selected;
    setRunId(id);
    if (id) {
      const [r, m, e] = await Promise.all([
        growthApi.run(id),
        growthApi.metrics(id),
        growthApi.events(id),
      ]);
      setTasks(r.tasks);
      setMetrics(m);
      setEvents(e);
    } else {
      setTasks([]);
      setMetrics(null);
      setEvents([]);
    }
  }, []);

  useEffect(() => {
    (async () => {
      try {
        setGoals(await growthApi.goals());
        await refresh();
      } catch (err) {
        setNotice({ tone: "bad", text: (err as Error).message });
      }
    })();
  }, [refresh]);

  async function act(label: string, fn: () => Promise<unknown>, okText?: (r: unknown) => string) {
    setBusy(label);
    setNotice(null);
    try {
      const result = await fn();
      if (okText) setNotice({ tone: "ok", text: okText(result) });
      await refresh(runId);
      if (detail) setDetail(await growthApi.task(detail.id));
    } catch (err) {
      setNotice({ tone: "bad", text: (err as Error).message });
      await refresh(runId).catch(() => undefined);
    } finally {
      setBusy(null);
    }
  }

  const summary = (r: unknown) =>
    Object.keys(r as object).length
      ? Object.entries(r as Record<string, unknown>)
          .map(([k, v]) => `${k}: ${typeof v === "object" ? JSON.stringify(v) : v}`)
          .join(" · ")
      : "Nothing to do.";

  async function startRun() {
    setBusy("start");
    setNotice(null);
    try {
      const created = await growthApi.startRun(goal, generator);
      await refresh(created.id);
      setNotice({ tone: "ok", text: `Run started with ${created.llm_mode}.` });
    } catch (err) {
      setNotice({ tone: "bad", text: (err as Error).message });
    } finally {
      setBusy(null);
    }
  }

  async function openTask(id: string) {
    try {
      setDetail(await growthApi.task(id));
    } catch (err) {
      setNotice({ tone: "bad", text: (err as Error).message });
    }
  }

  const goalInfo = goals.find((g) => g.goal === goal);
  const dod = metrics?.definition_of_done;

  return (
    <main className="gw-page">
      <header className="gw-head">
        <div>
          <span className="gw-eyebrow">
            <Sparkles size={13} /> AUTONOMOUS AI WORKER
          </span>
          <h1>Growth Worker</h1>
          <p>
            Finds customers worth a follow-up, drafts a message from real store data, waits for
            your approval, sends it, and measures whether it led to a purchase.
          </p>
        </div>
        <div className="gw-key">
          <KeyRound size={15} />
          <input
            type="password"
            placeholder="Merchant key (blank in dev)"
            value={keyInput}
            onChange={(e) => setKeyInput(e.target.value)}
          />
          <button
            className="gw-btn ghost"
            onClick={() => {
              setMerchantKey(keyInput);
              void act("key", () => refresh(runId));
            }}
          >
            Use
          </button>
        </div>
      </header>

      <div className="gw-sim-banner">
        <FlaskConical size={15} />
        Demo mode: every customer, message and purchase here is <b>synthetic</b>. Messages are
        written to a simulated WhatsApp tool, not sent to real phones.
      </div>

      {notice && (
        <div className={`gw-notice ${notice.tone}`}>
          {notice.tone === "ok" ? <CheckCircle2 size={16} /> : <AlertTriangle size={16} />}
          {notice.text}
        </div>
      )}

      {/* -------- controls -------- */}
      <section className="gw-card gw-controls">
        <div className="gw-field">
          <label>Goal</label>
          <select value={goal} onChange={(e) => setGoal(e.target.value as GrowthGoal)}>
            <option value="RECOVER_ABANDONED_CARTS">Recover abandoned carts</option>
            <option value="INCREASE_REPEAT_PURCHASES">Increase repeat purchases</option>
          </select>
          {goalInfo && <small>{goalInfo.success_metric}</small>}
        </div>
        <div className="gw-field">
          <label>Message writer</label>
          <select
            value={generator}
            onChange={(e) => setGenerator(e.target.value as GeneratorMode)}
          >
            <option value="template">Template only (no AI)</option>
            <option value="primary">Primary LLM → template</option>
            <option value="secondary">Secondary LLM → template</option>
            <option value="chain">Primary → secondary → template</option>
          </select>
          <small>Code decides who and when. The writer only drafts wording.</small>
        </div>
        <div className="gw-actions">
          <button className="gw-btn primary" disabled={!!busy} onClick={startRun}>
            {busy === "start" ? <LoaderCircle className="spin" size={15} /> : <Play size={15} />}
            Start run
          </button>
          <button
            className="gw-btn"
            disabled={!!busy}
            onClick={() => act("exec", growthApi.execute, (r) => `Execute: ${summary(r)}`)}
          >
            <Send size={15} /> Send approved
          </button>
          <button
            className="gw-btn"
            disabled={!!busy}
            onClick={() => act("attr", growthApi.attribute, (r) => `Outcomes: ${summary(r)}`)}
          >
            <Target size={15} /> Measure outcomes
          </button>
          <button
            className="gw-btn"
            disabled={!!busy}
            onClick={() => act("rec", growthApi.recover, (r) => `Recovery: ${summary(r)}`)}
          >
            <RotateCcw size={15} /> Recover
          </button>
          <button className="gw-btn ghost" disabled={!!busy} onClick={() => act("r", () => refresh(runId))}>
            <RefreshCcw size={15} />
          </button>
        </div>
      </section>

      {/* -------- runs -------- */}
      <section className="gw-runs">
        {runs.length === 0 && <p className="gw-empty">No runs yet. Start one above.</p>}
        {runs.slice(0, 8).map((r) => (
          <button
            key={r.id}
            className={`gw-run ${r.id === runId ? "active" : ""}`}
            onClick={() => act("sel", () => refresh(r.id))}
          >
            <Badge value={r.status} />
            <span>{r.goal === "RECOVER_ABANDONED_CARTS" ? "Cart recovery" : "Repeat purchase"}</span>
            <small>
              {time(r.created_at)} · {r.llm_mode}
            </small>
          </button>
        ))}
      </section>

      {run && (
        <>
          {/* -------- metrics -------- */}
          <section className="gw-metrics">
            {[
              ["Evaluated", metrics?.funnel.candidates_evaluated],
              ["Skipped (rules)", metrics?.funnel.skipped],
              ["Awaiting you", metrics?.funnel.awaiting_approval],
              ["Sent", metrics?.funnel.sent],
              ["Blocked stale", metrics?.funnel.stale_blocked],
              ["Converted", metrics?.outcomes.converted],
              ["Conversion", pct(metrics?.rates.conversion_rate)],
              ["Recovered value", inr(metrics?.outcomes.converted_value_paise)],
            ].map(([label, value]) => (
              <div className="gw-metric" key={label as string}>
                <span>{label}</span>
                <strong>{value ?? "—"}</strong>
              </div>
            ))}
          </section>

          <div className="gw-grid">
            {/* -------- approval queue -------- */}
            <section className="gw-card">
              <div className="gw-card-head">
                <h2>Approval queue ({queue.length})</h2>
                {run.status === "PAUSED" ? (
                  <button className="gw-btn" onClick={() => act("res", () => growthApi.resume(run.id), () => "Run resumed.")}>
                    <Play size={14} /> Resume
                  </button>
                ) : run.status !== "COMPLETED" ? (
                  <button className="gw-btn" onClick={() => act("pau", () => growthApi.pause(run.id), () => "Run paused. Nothing will be sent.")}>
                    <Pause size={14} /> Pause
                  </button>
                ) : null}
              </div>
              {queue.length === 0 && (
                <p className="gw-empty">Nothing waiting. Every drafted message has a decision.</p>
              )}
              {queue.map((t) => {
                const text = drafts[t.id] ?? t.message_text ?? "";
                const changed = text.trim() !== (t.message_text ?? "").trim();
                return (
                  <article className="gw-approval" key={t.id}>
                    <div className="gw-approval-top">
                      <b>
                        {t.customer_name ?? "(no name on file)"} · {t.customer_ref}
                      </b>
                      <span>
                        {inr(t.cart_value_paise)} · by {t.generated_by}
                      </span>
                    </div>
                    <p className="gw-why">Why: {t.reason}</p>
                    <textarea
                      value={text}
                      rows={3}
                      onChange={(e) => setDrafts({ ...drafts, [t.id]: e.target.value })}
                    />
                    <div className="gw-approval-actions">
                      <button
                        className="gw-btn primary"
                        disabled={!!busy}
                        onClick={() =>
                          act("ap", () => growthApi.approve(t.id, changed ? text : undefined), () =>
                            changed ? "Edited and approved." : "Approved."
                          )
                        }
                      >
                        <Check size={14} /> {changed ? "Approve edited" : "Approve"}
                      </button>
                      <button
                        className="gw-btn danger"
                        disabled={!!busy}
                        onClick={() => {
                          const reason = window.prompt("Reason for rejecting (optional)") ?? "";
                          void act("rj", () => growthApi.reject(t.id, reason), () => "Rejected.");
                        }}
                      >
                        <X size={14} /> Reject
                      </button>
                      <button className="gw-btn ghost" onClick={() => openTask(t.id)}>
                        Details
                      </button>
                    </div>
                  </article>
                );
              })}
            </section>

            {/* -------- definition of done -------- */}
            <section className="gw-card">
              <h2>Definition of Done</h2>
              {dod &&
                (
                  [
                    ["every_candidate_has_a_decision", "Every candidate evaluated"],
                    ["no_task_waiting_on_merchant_or_tool", "Nothing waiting on you or the tool"],
                    ["no_unauthorised_send", "Every send had your approval"],
                    ["every_sent_message_measured", "Every sent message measured"],
                    ["target_met", `Conversion ≥ ${pct(dod.target_conversion_rate as number)} (assumption)`],
                  ] as const
                ).map(([k, label]) => (
                  <div className="gw-dod" key={k}>
                    {dod[k] ? <CheckCircle2 size={16} className="ok" /> : <CircleSlash size={16} className="muted" />}
                    {label}
                  </div>
                ))}
              <p className="gw-note">{metrics?.note}</p>

              <h2 className="gw-mt">Demo: break things</h2>
              <p className="gw-note">Development only. Changes synthetic data.</p>
              <div className="gw-dev">
                <button
                  className={`gw-btn ${outage ? "danger" : ""}`}
                  onClick={() =>
                    act("out", async () => {
                      await growthApi.dev.toolOutage(outage ? 0 : 1);
                      setOutage(!outage);
                    }, () => (outage ? "Messaging tool healthy again." : "Messaging tool is DOWN."))
                  }
                >
                  {outage ? "End tool outage" : "Simulate tool outage"}
                </button>
                <button
                  className="gw-btn"
                  onClick={() => act("seed", () => growthApi.dev.seed(true), () => "Synthetic data reset.")}
                >
                  Reset demo data
                </button>
              </div>
              <p className="gw-note">Price, stock, purchase and opt-out controls are on each task’s details.</p>
            </section>
          </div>

          {/* -------- all tasks -------- */}
          <section className="gw-card">
            <h2>Every customer the worker considered</h2>
            <div className="gw-table-wrap">
              <table className="gw-table">
                <thead>
                  <tr>
                    <th>Customer</th>
                    <th>Status</th>
                    <th>Rule result</th>
                    <th>Attempts</th>
                    <th>Outcome</th>
                    <th>Last error / reason</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {tasks.map((t) => (
                    <tr key={t.id}>
                      <td>
                        <b>{t.customer_ref}</b>
                        <br />
                        <small>{t.customer_name ?? "no name"}</small>
                      </td>
                      <td>
                        <Badge value={t.status} />
                      </td>
                      <td>{t.eligibility_code}</td>
                      <td>
                        {t.attempt_count}/{t.max_attempts}
                      </td>
                      <td>
                        <Badge value={t.outcome} />
                        {t.outcome_value_paise ? <small> {inr(t.outcome_value_paise)}</small> : null}
                      </td>
                      <td className="gw-clip">{t.last_error ?? (t.status === "SKIPPED" ? t.reason : "")}</td>
                      <td>
                        <button className="gw-btn ghost" onClick={() => openTask(t.id)}>
                          Details
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* -------- event log -------- */}
          <section className="gw-card">
            <h2>Execution log</h2>
            <ol className="gw-events">
              {events
                .filter((e) => e.event_type !== "CANDIDATE_EVALUATED")
                .map((e) => (
                <li key={e.id} className={e.level.toLowerCase()}>
                  <span>{time(e.created_at)}</span>
                  <code>{e.event_type}</code>
                  <em>{e.actor}</em>
                  <p>{e.message}</p>
                </li>
              ))}
            </ol>
          </section>
        </>
      )}

      {/* -------- task drawer -------- */}
      {detail && (
        <div className="gw-drawer-bg" onClick={() => setDetail(null)}>
          <aside className="gw-drawer" onClick={(e) => e.stopPropagation()}>
            <div className="gw-card-head">
              <h2>
                {detail.customer_ref} <Badge value={detail.status} />
              </h2>
              <button className="gw-btn ghost" onClick={() => setDetail(null)}>
                <X size={16} />
              </button>
            </div>

            {detail.message_text && <blockquote>{detail.message_text}</blockquote>}
            {detail.edited && (
              <p className="gw-note">Original draft: “{detail.original_message_text}”</p>
            )}

            <h3>Rules checked</h3>
            <ul className="gw-checks">
              {detail.eligibility.checks?.map((c) => (
                <li key={c.rule} className={c.passed ? "ok" : "bad"}>
                  {c.passed ? <Check size={13} /> : <X size={13} />} <b>{c.rule}</b> {c.detail}
                </li>
              ))}
            </ul>

            {(detail.context_snapshot.data_gaps?.length ?? 0) +
              (detail.context_snapshot.contradictions?.length ?? 0) >
              0 && (
              <>
                <h3>What the worker does NOT know</h3>
                <ul className="gw-checks">
                  {[...(detail.context_snapshot.data_gaps ?? []), ...(detail.context_snapshot.contradictions ?? [])].map(
                    (g) => (
                      <li key={g.code} className="warn">
                        <AlertTriangle size={13} /> <b>{g.code}</b> {g.detail}
                      </li>
                    )
                  )}
                </ul>
              </>
            )}

            {Array.isArray(detail.recommendation.generation_trail) && (
              <>
                <h3>Who wrote the message</h3>
                <ul className="gw-checks">
                  {(detail.recommendation.generation_trail as { generator: string; ok: boolean; error?: string }[]).map(
                    (s, i) => (
                      <li key={i} className={s.ok ? "ok" : "bad"}>
                        <b>{s.generator}</b> {s.ok ? "used" : s.error}
                      </li>
                    )
                  )}
                </ul>
              </>
            )}

            <h3>Simulate the world (synthetic)</h3>
            <div className="gw-dev">
              {Object.entries(detail.price_snapshot).slice(0, 1).map(([sku, price]) => (
                <span key={sku} className="gw-dev">
                  <button className="gw-btn" onClick={() => act("p", () => growthApi.dev.price(sku, Math.round(price * 1.1)), () => `${sku} price +10%.`)}>
                    Raise price +10%
                  </button>
                  <button className="gw-btn" onClick={() => act("s", () => growthApi.dev.stock(sku, 0), () => `${sku} sold out.`)}>
                    Sell out item
                  </button>
                </span>
              ))}
              <button className="gw-btn" onClick={() => act("b", () => growthApi.dev.purchaseCart(detail.customer_ref), () => "Customer bought the cart.")}>
                Customer buys cart
              </button>
              <button className="gw-btn" onClick={() => act("o", () => growthApi.dev.optOut(detail.customer_ref), () => "Customer opted out.")}>
                Customer opts out
              </button>
            </div>

            {detail.outbound_messages.length > 0 && (
              <>
                <h3>Simulated deliveries</h3>
                {detail.outbound_messages.map((m) => (
                  <p className="gw-note" key={m.id}>
                    <Badge value={m.status} /> attempt {m.attempt} · {m.provider_message_id ?? m.error} · key{" "}
                    <code>{m.idempotency_key}</code>
                  </p>
                ))}
              </>
            )}

            <h3>Timeline</h3>
            <ol className="gw-events">
              {detail.events.map((e) => (
                <li key={e.id} className={e.level.toLowerCase()}>
                  <span>{time(e.created_at)}</span>
                  <code>{e.event_type}</code>
                  <em>{e.actor}</em>
                  <p>{e.message}</p>
                </li>
              ))}
            </ol>
          </aside>
        </div>
      )}

      <style jsx global>{`
        .gw-page { padding: 32px 36px 60px; max-width: 1240px; margin: 0 auto; }
        .gw-head { display: flex; justify-content: space-between; gap: 24px; align-items: flex-start; }
        .gw-head h1 { font-size: 30px; margin: 6px 0 6px; color: var(--foreground); }
        .gw-head p { color: var(--muted); max-width: 620px; margin: 0; }
        .gw-eyebrow { display: inline-flex; gap: 6px; align-items: center; font-size: 11px; letter-spacing: .08em; font-weight: 700; color: var(--brand); }
        .gw-key { display: flex; align-items: center; gap: 8px; color: var(--muted); }
        .gw-key input { border: 1px solid var(--border); border-radius: 10px; padding: 8px 10px; background: #fff; width: 210px; }
        .gw-sim-banner { margin: 18px 0 12px; display: flex; gap: 8px; align-items: center; padding: 10px 14px; border-radius: 12px; background: #fff7e8; border: 1px solid #f0dcb6; color: #7a5310; }
        .gw-notice { display: flex; gap: 8px; align-items: center; padding: 10px 14px; border-radius: 12px; margin-bottom: 12px; }
        .gw-notice.ok { background: #eaf6ee; color: var(--success); }
        .gw-notice.bad { background: #fbecef; color: var(--danger); }
        .gw-card { background: var(--surface-strong); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 18px 20px; box-shadow: var(--shadow-card); margin-bottom: 16px; }
        .gw-card h2 { font-size: 16px; margin: 0 0 12px; display: flex; gap: 8px; align-items: center; }
        .gw-card h3 { font-size: 13px; margin: 16px 0 8px; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
        .gw-card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
        .gw-card-head h2 { margin: 0; }
        .gw-controls { display: grid; grid-template-columns: 1fr 1fr auto; gap: 18px; align-items: end; }
        .gw-field { display: flex; flex-direction: column; gap: 6px; }
        .gw-field label { font-weight: 700; font-size: 12px; }
        .gw-field select { border: 1px solid var(--border); border-radius: 10px; padding: 9px 10px; background: #fff; }
        .gw-field small { color: var(--muted); font-size: 12px; }
        .gw-actions, .gw-dev, .gw-approval-actions { display: flex; gap: 8px; flex-wrap: wrap; }
        .gw-btn { display: inline-flex; align-items: center; gap: 6px; border: 1px solid var(--border); background: #fff; color: var(--foreground); padding: 8px 12px; border-radius: 10px; font-weight: 600; cursor: pointer; font-size: 13px; }
        .gw-btn:hover:not(:disabled) { border-color: var(--brand); }
        .gw-btn:disabled { opacity: .55; cursor: not-allowed; }
        .gw-btn.primary { background: var(--brand); color: #fff; border-color: var(--brand); }
        .gw-btn.primary:hover:not(:disabled) { background: var(--brand-hover); }
        .gw-btn.danger { color: var(--danger); border-color: #efc9d1; }
        .gw-btn.ghost { border-color: transparent; background: transparent; }
        .gw-runs { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 6px; margin-bottom: 14px; }
        .gw-run { display: flex; flex-direction: column; gap: 4px; align-items: flex-start; min-width: 190px; text-align: left; border: 1px solid var(--border); background: #fff; border-radius: 12px; padding: 10px 12px; cursor: pointer; }
        .gw-run.active { border-color: var(--brand); box-shadow: 0 0 0 2px var(--brand-soft); }
        .gw-run small { color: var(--muted); font-size: 11px; }
        .gw-metrics { display: grid; grid-template-columns: repeat(8, 1fr); gap: 10px; margin-bottom: 16px; }
        .gw-metric { background: #fff; border: 1px solid var(--border); border-radius: 12px; padding: 12px; }
        .gw-metric span { display: block; font-size: 11px; color: var(--muted); }
        .gw-metric strong { font-size: 20px; }
        .gw-grid { display: grid; grid-template-columns: 1.6fr 1fr; gap: 16px; }
        .gw-approval { border: 1px solid var(--border); border-radius: 12px; padding: 12px; margin-bottom: 10px; background: var(--surface); }
        .gw-approval-top { display: flex; justify-content: space-between; gap: 10px; font-size: 13px; }
        .gw-approval-top span { color: var(--muted); font-size: 12px; }
        .gw-why { color: var(--muted); font-size: 12px; margin: 6px 0; }
        .gw-approval textarea { width: 100%; border: 1px solid var(--border); border-radius: 10px; padding: 9px; font: inherit; margin-bottom: 8px; background: #fff; resize: vertical; }
        .gw-dod { display: flex; gap: 8px; align-items: center; padding: 5px 0; }
        .ok { color: var(--success); } .muted { color: var(--muted); } .bad { color: var(--danger); } .warn { color: var(--warning); }
        .gw-note { color: var(--muted); font-size: 12px; }
        .gw-mt { margin-top: 20px !important; }
        .gw-empty { color: var(--muted); }
        .gw-badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; background: #f2eeec; color: var(--muted); }
        .gw-badge.ok { background: #e3f3e8; color: var(--success); }
        .gw-badge.warn { background: #fdf1dc; color: var(--warning); }
        .gw-badge.bad { background: #fbe5ea; color: var(--danger); }
        .gw-badge.info { background: #e8eefb; color: #2f4d8f; }
        .gw-table-wrap { overflow-x: auto; }
        .gw-table { width: 100%; border-collapse: collapse; font-size: 13px; }
        .gw-table th { text-align: left; font-size: 11px; color: var(--muted); padding: 6px 8px; border-bottom: 1px solid var(--border); }
        .gw-table td { padding: 8px; border-bottom: 1px solid #f3ece9; vertical-align: top; }
        .gw-clip { max-width: 320px; color: var(--muted); font-size: 12px; }
        .gw-events { list-style: none; padding: 0; margin: 0; max-height: 380px; overflow-y: auto; font-size: 12px; }
        .gw-events li { display: grid; grid-template-columns: 70px 190px 110px 1fr; gap: 8px; padding: 5px 0; border-bottom: 1px dashed #f0e6e2; }
        .gw-events li p { margin: 0; }
        .gw-events li.warn code { color: var(--warning); } .gw-events li.error code { color: var(--danger); }
        .gw-events em { color: var(--muted); font-style: normal; }
        .gw-drawer-bg { position: fixed; inset: 0; background: rgba(36, 21, 22, .28); display: flex; justify-content: flex-end; z-index: 1000; }
        .gw-drawer { width: min(620px, 100%); height: 100%; overflow-y: auto; background: #fff; padding: 22px; }
        .gw-drawer blockquote { margin: 8px 0; padding: 12px; border-left: 3px solid var(--brand); background: var(--surface); border-radius: 8px; }
        .gw-drawer .gw-events li { grid-template-columns: 70px 170px 100px 1fr; }
        .gw-checks { list-style: none; padding: 0; margin: 0; font-size: 12px; }
        .gw-checks li { padding: 3px 0; display: flex; gap: 6px; align-items: baseline; }
        .gw-checks li svg { flex-shrink: 0; position: relative; top: 2px; }
        .spin { animation: gw-spin 1s linear infinite; }
        @keyframes gw-spin { to { transform: rotate(360deg); } }
        @media (max-width: 1000px) {
          .gw-controls, .gw-grid { grid-template-columns: 1fr; }
          .gw-metrics { grid-template-columns: repeat(4, 1fr); }
          .gw-head { flex-direction: column; }
          .gw-events li { grid-template-columns: 60px 1fr; }
        }
      `}</style>
    </main>
  );
}
