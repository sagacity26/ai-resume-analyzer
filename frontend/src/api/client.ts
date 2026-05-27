import type {
  ApiError,
  MatchResponse,
  ResumeData,
  ResumeUploadResponse,
} from '../types';

// Configure at build time: VITE_API_BASE=https://your-fc-url.run npm run build
const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? '';

async function handleResponse<T>(res: Response): Promise<T> {
  if (res.ok) {
    return res.json() as Promise<T>;
  }
  let detail: ApiError | undefined;
  try {
    detail = (await res.json()) as ApiError;
  } catch {
    /* ignore — non-JSON error body */
  }
  const message = detail?.message ?? `Request failed (${res.status})`;
  throw new Error(message);
}

export async function uploadResume(file: File): Promise<ResumeUploadResponse> {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(`${API_BASE}/api/v1/resume/upload`, {
    method: 'POST',
    body: form,
  });
  return handleResponse<ResumeUploadResponse>(res);
}

export async function matchResume(args: {
  jobDescription: string;
  resumeId?: string;
  resumeData?: ResumeData;
}): Promise<MatchResponse> {
  const res = await fetch(`${API_BASE}/api/v1/match`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      job_description: args.jobDescription,
      resume_id: args.resumeId,
      resume_data: args.resumeData,
    }),
  });
  return handleResponse<MatchResponse>(res);
}
