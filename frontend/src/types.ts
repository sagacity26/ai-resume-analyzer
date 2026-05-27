// Mirrors the Pydantic schemas in backend/app/schemas/*.
// Kept hand-written so we don't need a build-time codegen step;
// if either side drifts, TS will yell on the next compile.

export interface BasicInfo {
  name?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
}

export interface JobIntent {
  target_position?: string | null;
  expected_salary?: string | null;
}

export interface EducationItem {
  school?: string | null;
  degree?: string | null;
  major?: string | null;
  start_date?: string | null;
  end_date?: string | null;
}

export interface WorkExperienceItem {
  company?: string | null;
  title?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  description?: string | null;
}

export interface ProjectItem {
  name?: string | null;
  role?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  description?: string | null;
  tech_stack: string[];
}

export interface Background {
  years_of_experience?: number | null;
  education: EducationItem[];
  work_experiences: WorkExperienceItem[];
  projects: ProjectItem[];
}

export interface ResumeData {
  basic_info: BasicInfo;
  job_intent: JobIntent;
  background: Background;
  skills: string[];
  summary?: string | null;
}

export interface ResumeUploadResponse {
  resume_id: string;
  cached: boolean;
  raw_text_length: number;
  page_count: number;
  data: ResumeData;
}

export interface JobRequirements {
  title?: string | null;
  required_skills: string[];
  preferred_skills: string[];
  min_years_experience?: number | null;
  min_education?: string | null;
  responsibilities: string[];
  keywords: string[];
}

export interface ScoreBreakdown {
  skill_match: number;
  experience_match: number;
  education_match: number;
  keyword_overlap: number;
  llm_qualitative?: number | null;
}

export interface MatchResponse {
  resume_id?: string | null;
  cached: boolean;
  total_score: number;
  grade: 'A' | 'B' | 'C' | 'D';
  breakdown: ScoreBreakdown;
  matched_skills: string[];
  missing_skills: string[];
  job_requirements: JobRequirements;
  explanation: string;
}

export interface ApiError {
  error: string;
  message: string;
  detail?: unknown;
}
