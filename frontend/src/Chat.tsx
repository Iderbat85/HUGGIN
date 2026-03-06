import { useState, useEffect, useRef, useImperativeHandle, forwardRef } from "react";
import * as api from "./api";
import type { ExtractionResult, ContentSuggestion } from "./api";
import { stripTimestamps, formatTime, TypingIndicator, ContentCard, ExtractionSummary } from "./ChatHelpers";

interface Message {
  role: "assistant" | "user" | "content" | "game_invite" | "game_result";
  content: string;
  contentData?: ContentSuggestion;
  gameType?: string;
  timestamp?: number;
}

export interface ChatHandle {
  endSession: () => void;
  getSessionId: () => string | null;
}

interface ChatProps {
  onNeedApiKey: () => void;
  onGameSignal?: (gameType: string) => void;
  onOpenGameMenu?: () => void;
}

const Chat = forwardRef<ChatHandle, ChatProps>(function Chat(
  { onNeedApiKey, onGameSignal, onOpenGameMenu },
  ref,
) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [contentLoading, setContentLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sessionEnded, setSessionEnded] = useState(false);
  const [extraction, setExtraction] = useState<ExtractionResult | null>(null);
  const [vocabStats, setVocabStats] = useState<{ active: number; passive: number } | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const endSessionRef = useRef(endSession);
  endSessionRef.current = endSession;
  useImperativeHandle(ref, () => ({
    endSession: () => endSessionRef.current(),
    getSessionId: () => sessionId,
  }), [sessionId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading, contentLoading]);

  useEffect(() => {
    startSession();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function startSession() {
    setLoading(true);
    setError(null);
    setSessionEnded(false);
    setExtraction(null);
    setMessages([]);
    try {
      const data = await api.newSession();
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
    if (!text || !sessionId || loading || sessionEnded) return;

    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text, timestamp: Date.now() }]);
    setLoading(true);
    setError(null);

    try {
      const data = await api.chat(sessionId, text);
      setMessages((prev) => [...prev, { role: "assistant", content: data.reply, timestamp: Date.now() }]);
      // Handle game signal from character
      if (data.game_signal?.game_type) {
        setMessages((prev) => [
          ...prev,
          { role: "game_invite", content: data.reply, gameType: data.game_signal!.game_type, timestamp: Date.now() },
        ]);
        // Auto-trigger after a short delay
        setTimeout(() => onGameSignal?.(data.game_signal!.game_type), 500);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e));
    }

    setLoading(false);
    inputRef.current?.focus();
  }

  async function fetchContent() {
    if (!sessionId || contentLoading || loading) return;
    setContentLoading(true);
    setError(null);

    try {
      const data = await api.suggestContent(sessionId);
      setMessages((prev) => [
        ...prev,
        { role: "content", content: data.rewrite, contentData: data, timestamp: Date.now() },
      ]);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e));
    }

    setContentLoading(false);
  }

  async function endSession() {
    if (!sessionId || loading) return;
    setLoading(true);
    setError(null);

    try {
      const data = await api.endSession(sessionId);
      setExtraction(data.extraction);
      setVocabStats(data.vocab_stats);
      setSessionEnded(true);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : String(e));
    }

    setLoading(false);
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
        {messages.length === 0 && !loading && !error && (
          <div className="flex items-center justify-center h-full">
            <p className="text-zinc-600 text-sm">Starting conversation...</p>
          </div>
        )}

        {messages.map((msg, i) => {
          if (msg.role === "game_invite" && msg.gameType) {
            return (
              <div key={i} className="flex">
                <button
                  onClick={() => onGameSignal?.(msg.gameType!)}
                  className="max-w-[80%] px-4 py-3 bg-indigo-900/40 border border-indigo-500/30 rounded-2xl rounded-bl-sm hover:bg-indigo-900/60 transition-colors text-left"
                >
                  <div className="text-xs text-indigo-400 font-medium mb-1">Game Challenge</div>
                  <div className="text-sm text-zinc-200">
                    {msg.gameType.replace("_", " ").replace(/\b\w/g, (c) => c.toUpperCase())}
                  </div>
                  <div className="text-xs text-indigo-400/70 mt-1">Tap to play</div>
                </button>
              </div>
            );
          }

          if (msg.role === "content" && msg.contentData) {
            return (
              <div key={i} className="flex">
                <ContentCard data={msg.contentData} />
              </div>
            );
          }

          if (msg.role === "assistant") {
            const parts = stripTimestamps(msg.content).split(/\n\n+/).filter((p) => p.trim());
            return parts.map((part, j) => (
              <div key={`${i}-${j}`} className="flex flex-col items-start">
                <div className="max-w-[80%] px-4 py-2.5 text-[15px] leading-relaxed whitespace-pre-wrap bg-zinc-800/80 text-zinc-100 rounded-2xl rounded-bl-sm">
                  {part.trim()}
                </div>
                {j === parts.length - 1 && msg.timestamp && (
                  <div className="text-[10px] text-zinc-600 mt-0.5 ml-1">
                    {formatTime(msg.timestamp)}
                  </div>
                )}
              </div>
            ));
          }
          return (
            <div key={i} className="flex flex-col items-end">
              <div className="max-w-[80%] px-4 py-2.5 text-[15px] leading-relaxed whitespace-pre-wrap bg-indigo-600 text-white rounded-2xl rounded-br-sm">
                {msg.content}
              </div>
              {msg.timestamp && (
                <div className="text-[10px] text-zinc-600 mt-0.5 mr-1">
                  {formatTime(msg.timestamp)}
                </div>
              )}
            </div>
          );
        })}

        {(loading || contentLoading) && <TypingIndicator />}

        {error && (
          <div className="flex">
            <div className="max-w-[80%] px-4 py-2.5 text-sm text-red-400 bg-red-900/20 rounded-2xl rounded-bl-sm border border-red-800/30">
              {error}
            </div>
          </div>
        )}

        {/* Session end card */}
        {sessionEnded && (
          <div className="mx-auto max-w-md bg-zinc-800/60 rounded-2xl p-5 border border-zinc-700/40 space-y-4">
            <div className="text-center">
              <div className="text-zinc-400 text-xs uppercase tracking-wider mb-1">Session ended</div>
              {vocabStats && (
                <div className="text-zinc-500 text-xs">
                  {vocabStats.active} active / {vocabStats.passive} passive words
                </div>
              )}
            </div>
            {extraction && <ExtractionSummary data={extraction} />}
            <button
              onClick={startSession}
              className="w-full bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium py-2.5 rounded-xl transition-colors"
            >
              New Session
            </button>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input area */}
      {!sessionEnded && (
        <div className="px-4 py-3 border-t border-zinc-800/60">
          <div className="flex gap-2">
            {/* Game menu trigger */}
            <button
              onClick={onOpenGameMenu}
              disabled={!sessionId || loading}
              className="text-zinc-500 hover:text-indigo-400 disabled:text-zinc-700 transition-colors p-3 shrink-0"
              title="Play games"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <rect x="2" y="6" width="20" height="12" rx="2" />
                <path d="M6 12h4M8 10v4" />
                <circle cx="17" cy="10" r="1" fill="currentColor" />
                <circle cx="15" cy="13" r="1" fill="currentColor" />
              </svg>
            </button>

            {/* Content trigger */}
            <button
              onClick={fetchContent}
              disabled={!sessionId || loading || contentLoading || messages.length < 3}
              className="text-zinc-500 hover:text-indigo-400 disabled:text-zinc-700 transition-colors p-3 shrink-0"
              title="Find related content"
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <polygon points="23 7 16 12 23 17 23 7" />
                <rect x="1" y="5" width="15" height="14" rx="2" ry="2" />
              </svg>
            </button>

            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Type here..."
              disabled={!sessionId || loading}
              className="flex-1 bg-zinc-800/60 text-[15px] text-zinc-100 rounded-full px-5 py-3 border border-zinc-700/50 focus:border-indigo-500/50 focus:outline-none placeholder:text-zinc-600 disabled:opacity-40"
            />
            <button
              onClick={sendMessage}
              disabled={!input.trim() || !sessionId || loading}
              className="bg-indigo-600 hover:bg-indigo-500 disabled:bg-zinc-700 disabled:text-zinc-500 text-white w-12 h-12 rounded-full flex items-center justify-center transition-colors shrink-0"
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
});

export default Chat;
