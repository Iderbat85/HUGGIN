import { useState, useEffect, useRef } from "react";
import * as api from "./api";
import type { StudentProfile } from "./api";

interface Message {
  role: "assistant" | "user";
  content: string;
  timestamp: number;
}

function formatTime(ts: number): string {
  return new Date(ts).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

function TypingIndicator() {
  return (
    <div className="flex">
      <div className="bg-amber-900/30 rounded-2xl rounded-bl-sm px-4 py-3">
        <div className="flex gap-1">
          <div className="w-2 h-2 bg-amber-600/60 rounded-full dot-1" />
          <div className="w-2 h-2 bg-amber-600/60 rounded-full dot-2" />
          <div className="w-2 h-2 bg-amber-600/60 rounded-full dot-3" />
        </div>
      </div>
    </div>
  );
}

function ProfileCard({ profile }: { profile: StudentProfile }) {
  return (
    <div className="mx-auto max-w-md bg-amber-950/40 rounded-2xl p-5 border border-amber-800/30 space-y-3">
      <div className="text-center">
        <div className="text-amber-400/80 text-xs uppercase tracking-wider mb-1">
          Student Profile
        </div>
        {profile.name && (
          <div className="text-amber-100 text-lg font-medium">{profile.name}</div>
        )}
        {profile.age && profile.sex && (
          <div className="text-amber-400/60 text-sm">
            {profile.age} years old, {profile.sex}
          </div>
        )}
      </div>

      <div className="space-y-2 text-sm">
        {profile.interests?.length ? (
          <div>
            <span className="text-amber-500">Interests:</span>{" "}
            <span className="text-amber-200">{profile.interests.join(", ")}</span>
          </div>
        ) : null}
        {profile.personality && (
          <div>
            <span className="text-amber-500">Personality:</span>{" "}
            <span className="text-amber-200">{profile.personality}</span>
          </div>
        )}
        {profile.english_exposure && (
          <div>
            <span className="text-amber-500">English:</span>{" "}
            <span className="text-amber-200">{profile.english_exposure}</span>
          </div>
        )}
        {profile.motivation && (
          <div>
            <span className="text-amber-500">Motivation:</span>{" "}
            <span className="text-amber-200">{profile.motivation}</span>
          </div>
        )}
        {profile.suggested_opening_topics?.length ? (
          <div>
            <span className="text-amber-500">Openers:</span>{" "}
            <span className="text-amber-200">
              {profile.suggested_opening_topics.join(", ")}
            </span>
          </div>
        ) : null}
      </div>
    </div>
  );
}

export default function Interview({
  onComplete,
  onNeedApiKey,
}: {
  onComplete: (profile: StudentProfile) => void;
  onNeedApiKey: () => void;
}) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [extracting, setExtracting] = useState(false);
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  useEffect(() => {
    startInterview();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function startInterview() {
    setLoading(true);
    setError(null);
    try {
      const data = await api.interviewStart();
      setSessionId(data.session_id);
      setMessages([{ role: "assistant", content: data.reply, timestamp: Date.now() }]);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : String(e);
      setError(msg);
      if (msg.toLowerCase().includes("api key")) onNeedApiKey();
    }
    setLoading(false);
    inputRef.current?.focus();
  }

  async function sendMessage() {
    const text = input.trim();
    if (!text || !sessionId || loading || extracting) return;

    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text, timestamp: Date.now() }]);
    setLoading(true);
    setError(null);

    try {
      const data = await api.interviewChat(sessionId, text);
      setMessages((prev) => [...prev, { role: "assistant", content: data.reply, timestamp: Date.now() }]);

      // Check for completion signal
      if (data.reply.includes("Бүх юм бэлэн боллоо")) {
        await endInterview();
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e));
    }

    setLoading(false);
    inputRef.current?.focus();
  }

  async function endInterview() {
    if (!sessionId) return;
    setExtracting(true);
    setError(null);

    try {
      const data = await api.interviewEnd(sessionId);
      setProfile(data.profile);
    } catch {
      // Session may have been lost (server restart/hot reload).
      // Check if profile was already saved from a previous attempt.
      try {
        const existing = await api.getProfile();
        if (existing) {
          setProfile(existing);
        } else {
          setError("Ярилцлага дууссан боловч профайл хадгалагдсангүй. Дахин оролдоно уу.");
        }
      } catch {
        setError("Ярилцлага дууссан боловч профайл хадгалагдсангүй. Дахин оролдоно уу.");
      }
    } finally {
      setExtracting(false);
    }
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  }

  return (
    <>
      {/* Messages */}
      <div className="flex-1 overflow-y-auto hide-scrollbar px-4 py-4 space-y-3">
        {/* Intro banner */}
        {messages.length === 0 && !loading && !error && (
          <div className="flex items-center justify-center h-full">
            <p className="text-amber-600/60 text-sm">Starting interview...</p>
          </div>
        )}

        {messages.flatMap((msg, i) => {
          // Split assistant messages on double newlines into separate chat bubbles
          if (msg.role === "assistant") {
            const parts = msg.content.split(/\n\n+/).filter((p) => p.trim());
            return parts.map((part, j) => (
              <div key={`${i}-${j}`} className="flex flex-col items-start">
                <div className="max-w-[80%] px-4 py-2.5 text-[15px] leading-relaxed whitespace-pre-wrap bg-amber-900/30 text-amber-100 rounded-2xl rounded-bl-sm">
                  {part.trim()}
                </div>
                {j === parts.length - 1 && (
                  <div className="text-[10px] text-amber-700/50 mt-0.5 ml-1">
                    {formatTime(msg.timestamp)}
                  </div>
                )}
              </div>
            ));
          }
          return (
            <div key={i} className="flex flex-col items-end">
              <div className="max-w-[80%] px-4 py-2.5 text-[15px] leading-relaxed whitespace-pre-wrap bg-amber-700/40 text-amber-50 rounded-2xl rounded-br-sm">
                {msg.content}
              </div>
              <div className="text-[10px] text-amber-700/50 mt-0.5 mr-1">
                {formatTime(msg.timestamp)}
              </div>
            </div>
          );
        })}

        {loading && <TypingIndicator />}

        {extracting && (
          <div className="flex items-center justify-center py-4">
            <div className="text-amber-500/60 text-sm">
              Extracting student profile...
            </div>
          </div>
        )}

        {error && (
          <div className="flex">
            <div className="max-w-[80%] px-4 py-2.5 text-sm text-red-400 bg-red-900/20 rounded-2xl rounded-bl-sm border border-red-800/30">
              {error}
            </div>
          </div>
        )}

        {/* Profile card + Start button */}
        {profile && (
          <div className="space-y-4">
            <ProfileCard profile={profile} />
            <div className="flex justify-center">
              <button
                onClick={() => onComplete(profile)}
                className="bg-amber-600 hover:bg-amber-500 text-white text-sm font-medium px-8 py-3 rounded-xl transition-colors"
              >
                Start Learning
              </button>
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input area */}
      {!profile && (
        <div className="px-4 py-3 border-t border-amber-900/30">
          <div className="flex gap-2">
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Хариулаа бичнэ үү..."
              disabled={!sessionId || loading || extracting}
              className="flex-1 bg-amber-950/30 text-[15px] text-amber-100 rounded-full px-5 py-3 border border-amber-800/30 focus:border-amber-600/50 focus:outline-none placeholder:text-amber-700/50 disabled:opacity-40"
            />
            <button
              onClick={sendMessage}
              disabled={!input.trim() || !sessionId || loading || extracting}
              className="bg-amber-600 hover:bg-amber-500 disabled:bg-amber-900/40 disabled:text-amber-700/40 text-white w-12 h-12 rounded-full flex items-center justify-center transition-colors shrink-0"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
              </svg>
            </button>
          </div>
        </div>
      )}
    </>
  );
}
