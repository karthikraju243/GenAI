export type SecurityLevel = "low" | "medium" | "high";

export interface Citation {
  document_id: string;
  chunk_id: string;
  score: number;
  snippet: string;
}

export interface RagQueryRequest {
  project_id: string;
  query: string;
  top_k: number;
  use_agents: boolean;
}

export interface RagQueryResponse {
  answer: string;
  citations: Citation[];
  security: {
    blocked: boolean;
    risk_level: SecurityLevel;
    reasons: string[];
  };
  usage: {
    prompt_tokens: number;
    completion_tokens: number;
    estimated_cost_usd: number;
  };
  trace_id: string;
}

export interface AgentTaskRequest {
  project_id: string;
  goal: string;
  agent_plan: Array<"researcher" | "writer" | "qa" | "planner">;
  constraints: string[];
}

export interface AgentTaskResponse {
  task_id: string;
  status: "queued" | "running" | "completed" | "failed" | "canceled";
  steps: Array<{ agent: string; status: string; output_ref: string | null }>;
  final_output: string | null;
  error: string | null;
}

export interface StudioResponse {
  module: string;
  summary: string;
  data: unknown;
}

export interface VisionOCRResponse {
  text: string;
  provider: string;
  source: string;
}

export interface VisionDetectResponse {
  objects: string[];
  provider: string;
  source: string;
}

export interface WebRTCSessionResponse {
  session_id: string;
  token: string;
  provider: string;
  source: string;
}
