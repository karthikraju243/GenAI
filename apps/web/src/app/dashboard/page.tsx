"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import Link from "next/link";

import { apiRequest, clearTokens, getAccessToken } from "@/lib/api-client";

type Citation = {
  document_id: string;
  chunk_id: string;
  score: number;
  snippet: string;
};

type AgentTask = {
  task_id: string;
  status: string;
  steps: Array<{ agent: string; status: string; output_ref: string | null }>;
  final_output: string | null;
  error: string | null;
};

type VoiceSynthesisResponse = {
  audio_base64: string;
  format: string;
  provider: string;
  note: string;
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function DashboardPage() {
  const [token, setToken] = useState<string | null>(null);
  const [me, setMe] = useState<{ id: string; email: string; role: string } | null>(null);
  const [projectId, setProjectId] = useState("");
  const [query, setQuery] = useState("Summarize my uploaded docs.");
  const [ragAnswer, setRagAnswer] = useState("");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [goal, setGoal] = useState("Research and produce a concise brief.");
  const [task, setTask] = useState<AgentTask | null>(null);
  const [metrics, setMetrics] = useState<Record<string, number> | null>(null);

  const [ttsText, setTtsText] = useState("Hello from SmartWork voice synthesis.");
  const [ttsResult, setTtsResult] = useState<VoiceSynthesisResponse | null>(null);
  const [transcript, setTranscript] = useState("");
  const [visionPrompt, setVisionPrompt] = useState("Describe the image and list key entities.");
  const [visionResult, setVisionResult] = useState("");
  const [weatherCity, setWeatherCity] = useState("New York");
  const [stockSymbol, setStockSymbol] = useState("AAPL");
  const [newsTopic, setNewsTopic] = useState("AI");
  const [weatherData, setWeatherData] = useState("");
  const [stockData, setStockData] = useState("");
  const [newsData, setNewsData] = useState("");

  const [status, setStatus] = useState("Ready");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<Record<string, boolean>>({});

  const authHeader = useMemo(() => token ?? undefined, [token]);
  const isAdmin = me?.role === "admin";

  function markBusy(key: string, value: boolean) {
    setBusy((prev) => ({ ...prev, [key]: value }));
  }

  useEffect(() => {
    const access = getAccessToken();
    setToken(access);
    if (!access) return;
    apiRequest<{ id: string; email: string; role: string }>("/v1/auth/me", {}, access)
      .then(setMe)
      .catch(() => {
        clearTokens();
        setToken(null);
      });
  }, []);

  async function authorizedMultipart(path: string, payload: FormData): Promise<any> {
    if (!token) {
      throw new Error("Missing auth token");
    }
    const response = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: payload,
    });
    if (!response.ok) {
      throw new Error(await response.text());
    }
    return response.json();
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) return;

    const form = event.currentTarget;
    const fileInput = form.elements.namedItem("file") as HTMLInputElement;
    const file = fileInput.files?.[0];
    if (!file) {
      setStatus("Select a file first");
      return;
    }

    setError(null);
    markBusy("upload", true);
    try {
      const payload = new FormData();
      payload.append("file", file);
      if (projectId) payload.append("project_id", projectId);

      const body = await authorizedMultipart("/v1/documents", payload);
      setProjectId(body.project_id);
      setStatus(`Uploaded ${body.filename}`);
    } catch (err) {
      setError((err as Error).message);
      setStatus("Upload failed");
    } finally {
      markBusy("upload", false);
    }
  }

  async function handleRagQuery(event: FormEvent) {
    event.preventDefault();
    if (!authHeader || !projectId) {
      setStatus("Login and upload at least one file to create a project context.");
      return;
    }

    setError(null);
    setStatus("Running RAG query...");
    markBusy("rag", true);
    try {
      const response = await apiRequest<{ answer: string; citations: Citation[] }>(
        "/v1/rag/query",
        {
          method: "POST",
          body: JSON.stringify({ project_id: projectId, query, top_k: 6, use_agents: false }),
        },
        authHeader,
      );
      setRagAnswer(response.answer);
      setCitations(response.citations);
      setStatus("RAG query completed");
    } catch (err) {
      setError((err as Error).message);
      setStatus("RAG query failed");
    } finally {
      markBusy("rag", false);
    }
  }

  async function handleCreateTask(event: FormEvent) {
    event.preventDefault();
    if (!authHeader || !projectId) {
      setStatus("Need auth and project_id before creating tasks.");
      return;
    }

    setError(null);
    markBusy("taskCreate", true);
    try {
      const created = await apiRequest<AgentTask>(
        "/v1/agents/tasks",
        {
          method: "POST",
          body: JSON.stringify({
            project_id: projectId,
            goal,
            agent_plan: ["researcher", "writer", "qa"],
            constraints: ["Return concise bullet points"],
          }),
        },
        authHeader,
      );
      setTask(created);
      setStatus("Task queued");
    } catch (err) {
      setError((err as Error).message);
      setStatus("Task creation failed");
    } finally {
      markBusy("taskCreate", false);
    }
  }

  async function pollTask() {
    if (!authHeader || !task) return;

    setError(null);
    markBusy("taskRefresh", true);
    try {
      const latest = await apiRequest<AgentTask>(`/v1/agents/tasks/${task.task_id}`, {}, authHeader);
      setTask(latest);
      setStatus("Task refreshed");
    } catch (err) {
      setError((err as Error).message);
      setStatus("Task refresh failed");
    } finally {
      markBusy("taskRefresh", false);
    }
  }

  async function loadMetrics() {
    if (!authHeader || !isAdmin) return;

    setError(null);
    markBusy("metrics", true);
    try {
      const data = await apiRequest<Record<string, number>>("/v1/admin/metrics", {}, authHeader);
      setMetrics(data);
      setStatus("Metrics loaded");
    } catch (err) {
      setError((err as Error).message);
      setStatus("Admin metrics unavailable");
    } finally {
      markBusy("metrics", false);
    }
  }

  async function handleVoiceTranscribe(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fileInput = event.currentTarget.elements.namedItem("audio_file") as HTMLInputElement;
    const file = fileInput.files?.[0];
    if (!file) {
      setStatus("Select an audio file");
      return;
    }

    setError(null);
    markBusy("transcribe", true);
    try {
      const payload = new FormData();
      payload.append("file", file);
      const response = await authorizedMultipart("/v1/phase2/voice/transcribe", payload);
      setTranscript(response.text ?? "");
      setStatus(`Voice transcription completed (${response.provider})`);
    } catch (err) {
      setError((err as Error).message);
      setStatus("Voice transcription failed");
    } finally {
      markBusy("transcribe", false);
    }
  }

  async function handleVoiceSynthesize(event: FormEvent) {
    event.preventDefault();
    if (!authHeader) return;

    setError(null);
    markBusy("tts", true);
    try {
      const response = await apiRequest<VoiceSynthesisResponse>(
        "/v1/phase2/voice/synthesize",
        {
          method: "POST",
          body: JSON.stringify({ text: ttsText, voice: "alloy" }),
        },
        authHeader,
      );
      setTtsResult(response);
      setStatus(`Voice synthesis completed (${response.provider})`);
    } catch (err) {
      setError((err as Error).message);
      setStatus("Voice synthesis failed");
    } finally {
      markBusy("tts", false);
    }
  }

  async function handleVisionAnalyze(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fileInput = event.currentTarget.elements.namedItem("image_file") as HTMLInputElement;
    const file = fileInput.files?.[0];
    if (!file) {
      setStatus("Select an image file");
      return;
    }

    setError(null);
    markBusy("vision", true);
    try {
      const payload = new FormData();
      payload.append("file", file);
      const response = await authorizedMultipart(`/v1/phase2/vision/analyze?prompt=${encodeURIComponent(visionPrompt)}`, payload);
      setVisionResult(response.answer ?? "");
      setStatus(`Vision analysis completed (${response.provider})`);
    } catch (err) {
      setError((err as Error).message);
      setStatus("Vision analysis failed");
    } finally {
      markBusy("vision", false);
    }
  }

  async function loadWeather() {
    if (!authHeader) return;
    setError(null);
    markBusy("weather", true);
    try {
      const response = await apiRequest<{ data: unknown }>(`/v1/phase2/live/weather?city=${encodeURIComponent(weatherCity)}`, {}, authHeader);
      setWeatherData(JSON.stringify(response.data, null, 2));
      setStatus("Weather loaded");
    } catch (err) {
      setError((err as Error).message);
      setStatus("Weather request failed");
    } finally {
      markBusy("weather", false);
    }
  }

  async function loadStocks() {
    if (!authHeader) return;
    setError(null);
    markBusy("stocks", true);
    try {
      const response = await apiRequest<{ data: unknown }>(`/v1/phase2/live/stocks?symbol=${encodeURIComponent(stockSymbol)}`, {}, authHeader);
      setStockData(JSON.stringify(response.data, null, 2));
      setStatus("Stock data loaded");
    } catch (err) {
      setError((err as Error).message);
      setStatus("Stock request failed");
    } finally {
      markBusy("stocks", false);
    }
  }

  async function loadNews() {
    if (!authHeader) return;
    setError(null);
    markBusy("news", true);
    try {
      const response = await apiRequest<{ data: unknown }>(`/v1/phase2/live/news?topic=${encodeURIComponent(newsTopic)}`, {}, authHeader);
      setNewsData(JSON.stringify(response.data, null, 2));
      setStatus("News loaded");
    } catch (err) {
      setError((err as Error).message);
      setStatus("News request failed");
    } finally {
      markBusy("news", false);
    }
  }

  if (!token) {
    return (
      <main>
        <section className="card">
          <h1>Dashboard</h1>
          <p className="small">You are not authenticated.</p>
          <Link href="/login">Go to login</Link>
        </section>
      </main>
    );
  }

  return (
    <main className="grid" style={{ gap: "1.25rem" }}>
      <section className="card">
        <h1>SmartWork Dashboard</h1>
        <p className="small">Signed in as {me?.email ?? "loading..."}</p>
        <p className="small">Role: {me?.role ?? "loading..."}</p>
        <p className="small">Project ID: {projectId || "not set"}</p>
        <p className="small">
          <Link href="/studio">Open Unified Studio</Link>
        </p>
        {error && (
          <div className="small" style={{ border: "1px solid #c33", borderRadius: 10, padding: "0.6rem", background: "#fff3f3" }}>
            Error: {error}
          </div>
        )}
        <button
          className="secondary"
          onClick={() => {
            clearTokens();
            location.href = "/login";
          }}
        >
          Logout
        </button>
      </section>

      <section className="grid two">
        <div className="card">
          <h2>Document Ingestion</h2>
          <form onSubmit={handleUpload} className="grid">
            <input name="file" type="file" required />
            <button type="submit" disabled={busy.upload}>{busy.upload ? "Uploading..." : "Upload Document"}</button>
          </form>
        </div>

        <div className="card">
          <h2>RAG Query</h2>
          <form onSubmit={handleRagQuery} className="grid">
            <textarea value={query} onChange={(e) => setQuery(e.target.value)} rows={4} />
            <button type="submit" disabled={busy.rag}>{busy.rag ? "Running..." : "Run Query"}</button>
          </form>
          {ragAnswer && (
            <div style={{ border: "1px solid var(--border)", borderRadius: 10, padding: "0.6rem" }}>
              <p>{ragAnswer}</p>
            </div>
          )}
          {citations.length > 0 && (
            <ul className="small">
              {citations.map((citation) => (
                <li key={citation.chunk_id}>
                  {citation.document_id} | score {citation.score} | {citation.snippet}
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>

      <section className="grid two">
        <div className="card">
          <h2>Agent Tasks</h2>
          <form onSubmit={handleCreateTask} className="grid">
            <textarea value={goal} onChange={(e) => setGoal(e.target.value)} rows={4} />
            <button type="submit" disabled={busy.taskCreate}>{busy.taskCreate ? "Creating..." : "Create Task"}</button>
          </form>
          <button className="secondary" onClick={pollTask} style={{ marginTop: "0.75rem" }} disabled={busy.taskRefresh}>
            {busy.taskRefresh ? "Refreshing..." : "Refresh Task Status"}
          </button>
          {task && (
            <pre className="small" style={{ whiteSpace: "pre-wrap" }}>
              {JSON.stringify(task, null, 2)}
            </pre>
          )}
        </div>

        <div className="card">
          <h2>Admin Metrics</h2>
          {!isAdmin ? (
            <p className="small">Admin-only section. Current role: {me?.role}</p>
          ) : (
            <>
              <button onClick={loadMetrics} disabled={busy.metrics}>{busy.metrics ? "Loading..." : "Load Metrics"}</button>
              {metrics && (
                <pre className="small" style={{ whiteSpace: "pre-wrap" }}>
                  {JSON.stringify(metrics, null, 2)}
                </pre>
              )}
            </>
          )}
        </div>
      </section>

      <section className="grid two">
        <div className="card">
          <h2>Voice (Phase 2)</h2>
          <form onSubmit={handleVoiceTranscribe} className="grid">
            <input name="audio_file" type="file" accept="audio/*" required />
            <button type="submit" disabled={busy.transcribe}>{busy.transcribe ? "Transcribing..." : "Transcribe Audio"}</button>
          </form>
          {transcript && <p className="small">Transcript: {transcript}</p>}

          <form onSubmit={handleVoiceSynthesize} className="grid" style={{ marginTop: "0.8rem" }}>
            <textarea value={ttsText} onChange={(e) => setTtsText(e.target.value)} rows={3} />
            <button type="submit" disabled={busy.tts}>{busy.tts ? "Generating..." : "Synthesize Voice"}</button>
          </form>
          {ttsResult && (
            <div className="small" style={{ border: "1px solid var(--border)", borderRadius: 10, padding: "0.6rem" }}>
              <p>Provider: {ttsResult.provider}</p>
              <p>{ttsResult.note}</p>
              {ttsResult.format === "mp3" ? (
                <audio controls src={`data:audio/mpeg;base64,${ttsResult.audio_base64}`} />
              ) : (
                <p>Mock audio payload returned (non-mp3 format).</p>
              )}
            </div>
          )}
        </div>

        <div className="card">
          <h2>Vision (Phase 2)</h2>
          <form onSubmit={handleVisionAnalyze} className="grid">
            <textarea value={visionPrompt} onChange={(e) => setVisionPrompt(e.target.value)} rows={3} />
            <input name="image_file" type="file" accept="image/*" required />
            <button type="submit" disabled={busy.vision}>{busy.vision ? "Analyzing..." : "Analyze Image"}</button>
          </form>
          {visionResult && <p className="small">{visionResult}</p>}
        </div>
      </section>

      <section className="grid two">
        <div className="card">
          <h2>Live Data (Phase 2)</h2>
          <div className="grid">
            <input value={weatherCity} onChange={(e) => setWeatherCity(e.target.value)} placeholder="City" />
            <button onClick={loadWeather} disabled={busy.weather}>{busy.weather ? "Loading..." : "Fetch Weather"}</button>
            {weatherData && <pre className="small" style={{ whiteSpace: "pre-wrap" }}>{weatherData}</pre>}

            <input value={stockSymbol} onChange={(e) => setStockSymbol(e.target.value)} placeholder="Symbol" />
            <button onClick={loadStocks} disabled={busy.stocks}>{busy.stocks ? "Loading..." : "Fetch Stock"}</button>
            {stockData && <pre className="small" style={{ whiteSpace: "pre-wrap" }}>{stockData}</pre>}

            <input value={newsTopic} onChange={(e) => setNewsTopic(e.target.value)} placeholder="Topic" />
            <button onClick={loadNews} disabled={busy.news}>{busy.news ? "Loading..." : "Fetch News"}</button>
            {newsData && <pre className="small" style={{ whiteSpace: "pre-wrap" }}>{newsData}</pre>}
          </div>
        </div>

        <div className="card">
          <h2>Runtime Status</h2>
          <p className="small">{status}</p>
        </div>
      </section>
    </main>
  );
}
