import type {
  BackendPlanResponse,
  BackendPreviewResponse,
  ThinkingUpdate,
} from "@/lib/seed-data";

interface JobStartResponse {
  job_id: string;
  status: string;
  progress: number;
  messages: JobMessage[];
}

interface JobMessage {
  timestamp: string;
  stage: string;
  event: string;
  text: string;
}

interface JobPollResponse {
  job_id: string;
  status: "queued" | "running" | "success" | "error";
  progress: number;
  created_at: string;
  updated_at: string;
  messages: JobMessage[];
  result: BackendPlanResponse | null;
  error: string | null;
  log_path: string | null;
}

async function requestJson<T>(input: string, init?: RequestInit): Promise<T> {
  const response = await fetch(input, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    let message = `${response.status} ${response.statusText}`;
    try {
      const payload = (await response.json()) as { error?: string };
      if (payload.error) {
        message = payload.error;
      }
    } catch {
      // Keep the HTTP status text fallback.
    }
    throw new Error(message);
  }

  return (await response.json()) as T;
}

export async function runQc(question: string): Promise<BackendPreviewResponse> {
  return requestJson<BackendPreviewResponse>("/api/qc", {
    method: "POST",
    body: JSON.stringify({ question }),
  });
}

export async function startPlan(question: string): Promise<JobStartResponse> {
  return requestJson<JobStartResponse>("/api/plan", {
    method: "POST",
    body: JSON.stringify({ question }),
  });
}

export async function pollJob(jobId: string): Promise<JobPollResponse> {
  return requestJson<JobPollResponse>(`/api/jobs/${jobId}`);
}

export function mapJobMessages(messages: JobMessage[]): ThinkingUpdate[] {
  return messages.map((message, index) => ({
    id: `${message.stage}-${message.event}-${index}`,
    text: message.text,
    timestamp: new Date(message.timestamp).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    }),
  }));
}
