// Keys are stored server-side in SQLite. Local cache for the current session only.
let _cachedApiKey = "";
let _cachedYtKey = "";

export function getApiKey(): string {
  return _cachedApiKey;
}

export function setApiKey(key: string) {
  _cachedApiKey = key;
}

export function getYoutubeKey(): string {
  return _cachedYtKey;
}

export function setYoutubeKey(key: string) {
  _cachedYtKey = key;
}

// --- Settings (server-persisted) ---

export interface SettingsResponse {
  deepseek_api_key: string;
  youtube_api_key: string;
  has_deepseek_key: boolean;
  has_youtube_key: boolean;
}

export async function loadSettings(): Promise<SettingsResponse> {
  const resp = await fetch("/api/settings");
  return resp.json();
}

export async function saveSettings(keys: { deepseek_api_key?: string; youtube_api_key?: string }) {
  await fetch("/api/settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(keys),
  });
}

export async function request<T>(path: string, body?: object): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  const key = getApiKey();
  if (key) headers["X-API-Key"] = key;
  const ytKey = getYoutubeKey();
  if (ytKey) headers["X-YouTube-Key"] = ytKey;

  const resp = await fetch(path, {
    method: body ? "POST" : "GET",
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new Error(err.detail || `Request failed (${resp.status})`);
  }
  return resp.json();
}

interface SessionResponse {
  session_id: string;
  reply: string;
  game_signal?: { game_type: string } | null;
}

export function newSession() {
  return request<SessionResponse>("/api/session/new", {});
}

export function chat(sessionId: string, message: string) {
  return request<SessionResponse>("/api/chat", {
    session_id: sessionId,
    message,
  });
}

export interface ExtractionResult {
  people?: { name: string; relationship: string; details: string }[];
  moments?: { description: string }[];
  schemes?: { description: string }[];
  feelings?: { description: string }[];
  words_produced?: string[];
  topics?: string[];
  mood?: string;
}

export interface EndSessionResponse {
  extraction: ExtractionResult;
  vocab_stats: { total: number; active: number; passive: number; recent_active: string[] };
}

export function endSession(sessionId: string) {
  return request<EndSessionResponse>(`/api/session/${sessionId}/end`, {});
}

export interface ContentVideo {
  video_id: string;
  title: string;
  channel: string;
  thumbnail: string;
  start_time: number;
  end_time: number;
}

export interface ContentSuggestion {
  query: string;
  intro: string;
  rewrite: string;
  original_text: string;
  video: ContentVideo;
  comprehension: number;
  word_count: number;
}

export function suggestContent(sessionId: string) {
  return request<ContentSuggestion>("/api/content/suggest", {
    session_id: sessionId,
  });
}

// --- Interview API ---

export function interviewStart() {
  return request<SessionResponse>("/api/interview/start", {});
}

export function interviewChat(sessionId: string, message: string) {
  return request<SessionResponse>("/api/interview/chat", {
    session_id: sessionId,
    message,
  });
}

export interface StudentProfile {
  name?: string;
  age?: number;
  sex?: string;
  interests?: string[];
  content_preferences?: string[];
  personality?: string;
  communication_style?: string;
  triggers_positive?: string[];
  triggers_negative?: string[];
  english_exposure?: string;
  motivation?: string;
  social?: { best_friend?: string; siblings?: string };
  red_lines?: string[];
  suggested_opening_topics?: string[];
  suggested_persona_traits?: string;
}

export function interviewEnd(sessionId: string) {
  return request<{ profile: StudentProfile }>("/api/interview/end", {
    session_id: sessionId,
  });
}

export async function getProfile(): Promise<StudentProfile | null> {
  try {
    return await request<StudentProfile>("/api/profile");
  } catch {
    return null;
  }
}

export async function deleteProfile(): Promise<void> {
  const headers: Record<string, string> = {};
  const key = getApiKey();
  if (key) headers["X-API-Key"] = key;

  const resp = await fetch("/api/profile", { method: "DELETE", headers });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new Error(err.detail || `Delete failed (${resp.status})`);
  }
}
