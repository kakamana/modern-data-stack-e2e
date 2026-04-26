"use client";

import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API ?? "http://localhost:8000";

type IngestResponse = {
  bronze_loaded: number;
  silver_built: number;
  gold_built: number;
  run_id: string;
  freshness_sec: number;
  quality_gates: Record<string, boolean>;
};

type Lineage = {
  table_lineage: { from: string; to: string }[];
  column_lineage: { from: string; to: string }[];
};

export default function Home() {
  const [ingest, setIngest] = useState<IngestResponse | null>(null);
  const [lineage, setLineage] = useState<Lineage | null>(null);
  const [loading, setLoading] = useState(false);

  async function runIngest() {
    setLoading(true);
    const res = await fetch(`${API}/ingest`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ seed: 42, n_rows: 100000 }),
    });
    setIngest(await res.json());
    setLoading(false);
  }

  async function loadLineage() {
    const res = await fetch(`${API}/lineage`);
    setLineage(await res.json());
  }

  return (
    <main className="min-h-screen p-8 max-w-4xl mx-auto">
      <h1 className="text-3xl font-bold">Modern Data Stack — Pipeline Cockpit</h1>
      <p className="opacity-70 mb-6">
        Bronze, silver, gold — with column-level lineage.
      </p>

      <div className="flex gap-3">
        <button
          onClick={runIngest}
          disabled={loading}
          className="rounded-xl px-4 py-2 bg-black text-white disabled:opacity-50"
        >
          {loading ? "Running..." : "Run pipeline"}
        </button>
        <button
          onClick={loadLineage}
          className="rounded-xl px-4 py-2 border"
        >
          Load lineage
        </button>
      </div>

      {ingest && (
        <>
          <div className="mt-8 grid grid-cols-3 gap-4">
            <Stat label="Bronze rows" value={ingest.bronze_loaded.toLocaleString()} />
            <Stat label="Silver rows" value={ingest.silver_built.toLocaleString()} />
            <Stat label="Gold rows"   value={ingest.gold_built.toLocaleString()} />
          </div>
          <div className="mt-6 rounded-2xl border p-4">
            <div className="text-xs uppercase opacity-60">Quality gates</div>
            <ul className="mt-2 text-sm space-y-1">
              {Object.entries(ingest.quality_gates).map(([k, v]) => (
                <li key={k}>
                  <span className={v ? "text-green-600" : "text-red-600"}>
                    {v ? "PASS" : "FAIL"}
                  </span>{" "}
                  {k}
                </li>
              ))}
            </ul>
            <div className="mt-3 text-xs opacity-60">
              run_id: {ingest.run_id} · freshness {ingest.freshness_sec}s
            </div>
          </div>
        </>
      )}

      {lineage && (
        <div className="mt-8 rounded-2xl border p-4">
          <div className="text-xs uppercase opacity-60">Lineage (table-level)</div>
          <ul className="mt-2 text-sm space-y-1">
            {lineage.table_lineage.map((e, i) => (
              <li key={i}>
                <code>{e.from}</code> → <code>{e.to}</code>
              </li>
            ))}
          </ul>
          <div className="mt-4 text-xs uppercase opacity-60">
            Column-level edges ({lineage.column_lineage.length})
          </div>
          <ul className="mt-2 text-xs space-y-0.5 max-h-48 overflow-y-auto">
            {lineage.column_lineage.map((e, i) => (
              <li key={i}>
                <code>{e.from}</code> → <code>{e.to}</code>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-10 rounded-2xl border p-4 bg-white">
        <div className="text-xs uppercase opacity-60">Sample BI dashboard</div>
        <p className="text-sm mt-1 opacity-80">
          Drop the gold tables into Metabase, Superset, or Looker Studio. The
          notebook track persists them as parquet under{" "}
          <code>data/processed/</code>.
        </p>
      </div>
    </main>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border p-4 bg-white">
      <div className="text-xs uppercase tracking-wide opacity-60">{label}</div>
      <div className="text-2xl font-semibold mt-1">{value}</div>
    </div>
  );
}
