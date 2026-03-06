import { useState, useRef, useEffect } from "react";
import Chat from "./Chat";
import Interview from "./Interview";
import GameOverlay from "./games/GameOverlay";
import GameMenu from "./games/GameMenu";
import GameTestPanel from "./games/GameTestPanel";
import { setApiKey, setYoutubeKey, getProfile, deleteProfile, loadSettings, saveSettings } from "./api";
import type { StudentProfile } from "./api";
import type { GameType, GameResultResponse } from "./games/types";

type View = "loading" | "interview" | "chat" | "game_test";

export default function App() {
  const [showSettings, setShowSettings] = useState(false);
  const [keyInput, setKeyInput] = useState("");
  const [ytKeyInput, setYtKeyInput] = useState("");
  const [maskedKey, setMaskedKey] = useState("");
  const [maskedYtKey, setMaskedYtKey] = useState("");
  const [chatKey, setChatKey] = useState(0);
  const [view, setView] = useState<View>("loading");
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const chatRef = useRef<{ endSession: () => void; getSessionId: () => string | null } | null>(null);
  const [activeGame, setActiveGame] = useState<GameType | null>(null);
  const [showGameMenu, setShowGameMenu] = useState(false);

  useEffect(() => {
    initApp();
  }, []);

  async function initApp() {
    // Load saved keys from server DB
    try {
      const s = await loadSettings();
      setMaskedKey(s.deepseek_api_key);
      setMaskedYtKey(s.youtube_api_key);
    } catch {
      // Server not reachable — will prompt for keys
    }
    checkProfile();
  }

  async function checkProfile() {
    const p = await getProfile();
    if (p) {
      setProfile(p);
      setView("chat");
    } else {
      setView("interview");
    }
  }

  async function handleSaveKeys() {
    const dk = keyInput.trim();
    const yk = ytKeyInput.trim();
    // Save to server DB
    try {
      await saveSettings({
        ...(dk ? { deepseek_api_key: dk } : {}),
        ...(yk ? { youtube_api_key: yk } : {}),
      });
      // Refresh masked display
      const s = await loadSettings();
      setMaskedKey(s.deepseek_api_key);
      setMaskedYtKey(s.youtube_api_key);
    } catch {
      // Fallback: just keep in memory
    }
    if (dk) setApiKey(dk);
    if (yk) setYoutubeKey(yk);
    setKeyInput("");
    setYtKeyInput("");
    setShowSettings(false);
    setChatKey((k) => k + 1);
    if (view === "loading") checkProfile();
  }

  function handleInterviewComplete(p: StudentProfile) {
    setProfile(p);
    setChatKey((k) => k + 1);
    setView("chat");
  }

  async function handleResetProfile() {
    try {
      await deleteProfile();
    } catch {
      // Best effort — proceed even if server unreachable
    }
    setProfile(null);
    setView("interview");
    setChatKey((k) => k + 1);
  }

  const isInterview = view === "interview";

  return (
    <div className={`h-dvh flex flex-col ${isInterview ? "bg-stone-950" : "bg-zinc-950"}`}>
      {/* Header */}
      <header
        className={`flex items-center justify-between px-4 py-3 border-b ${
          isInterview ? "border-amber-900/30" : "border-zinc-800/60"
        }`}
      >
        <div className="flex items-center gap-2.5">
          <div
            className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold ${
              isInterview ? "bg-amber-700" : "bg-indigo-600"
            }`}
          >
            {isInterview ? "I" : "H"}
          </div>
          <div className="text-sm font-semibold text-zinc-100 tracking-wide">
            {isInterview ? "INTERVIEW" : "HUGINN"}
          </div>
          {!isInterview && profile?.name && (
            <div className="text-xs text-zinc-500 ml-1">
              — {profile.name}
            </div>
          )}
        </div>
        <div className="flex items-center gap-1">
          {(view === "chat" || view === "game_test") && (
            <>
              {view === "game_test" ? (
                <button
                  onClick={() => setView("chat")}
                  className="text-zinc-500 hover:text-zinc-300 transition-colors text-xs px-2.5 py-1.5 rounded-lg hover:bg-zinc-800/60"
                  title="Back to chat"
                >
                  Chat
                </button>
              ) : (
                <button
                  onClick={() => setView("game_test")}
                  className="text-indigo-400 hover:text-indigo-300 transition-colors text-xs px-2.5 py-1.5 rounded-lg hover:bg-zinc-800/60"
                  title="Quick game testing"
                >
                  Game Test
                </button>
              )}
              <button
                onClick={() => chatRef.current?.endSession()}
                className="text-zinc-500 hover:text-zinc-300 transition-colors text-xs px-2.5 py-1.5 rounded-lg hover:bg-zinc-800/60"
                title="End session and save memory"
              >
                End
              </button>
              <button
                onClick={handleResetProfile}
                className="text-zinc-500 hover:text-zinc-300 transition-colors text-xs px-2.5 py-1.5 rounded-lg hover:bg-zinc-800/60"
                title="New interview"
              >
                Reset
              </button>
            </>
          )}
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="text-zinc-500 hover:text-zinc-300 transition-colors p-1.5 rounded-lg hover:bg-zinc-800/60"
            title="Settings"
          >
            <svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path d="M10 13a3 3 0 100-6 3 3 0 000 6z" />
              <path d="M16.5 10a6.5 6.5 0 01-.4 2.2l1.5 1.2-1.4 2.4-1.8-.6a6.5 6.5 0 01-1.9 1.1l-.4 1.9H9.9l-.4-1.9a6.5 6.5 0 01-1.9-1.1l-1.8.6-1.4-2.4 1.5-1.2A6.5 6.5 0 015.5 10c0-.8.1-1.5.4-2.2L4.4 6.6 5.8 4.2l1.8.6A6.5 6.5 0 019.5 3.7l.4-1.9h2.2l.4 1.9c.7.3 1.3.6 1.9 1.1l1.8-.6 1.4 2.4-1.5 1.2c.3.7.4 1.4.4 2.2z" />
            </svg>
          </button>
        </div>
      </header>

      {/* Settings */}
      {showSettings && (
        <div className="px-4 py-3 bg-zinc-900 border-b border-zinc-800/60 space-y-3">
          <div>
            <label className="block text-xs text-zinc-400 mb-1.5">
              DeepSeek API Key
              {maskedKey && <span className="text-zinc-600 ml-2">Saved: {maskedKey}</span>}
            </label>
            <input
              type="password"
              value={keyInput}
              onChange={(e) => setKeyInput(e.target.value)}
              placeholder={maskedKey ? "Enter new key to update…" : "sk-..."}
              className="w-full bg-zinc-800 text-sm text-zinc-100 rounded-lg px-3 py-2 border border-zinc-700 focus:border-indigo-500 focus:outline-none placeholder:text-zinc-600"
            />
          </div>
          <div>
            <label className="block text-xs text-zinc-400 mb-1.5">
              YouTube API Key
              {maskedYtKey && <span className="text-zinc-600 ml-2">Saved: {maskedYtKey}</span>}
            </label>
            <input
              type="password"
              value={ytKeyInput}
              onChange={(e) => setYtKeyInput(e.target.value)}
              placeholder={maskedYtKey ? "Enter new key to update…" : "AIza..."}
              className="w-full bg-zinc-800 text-sm text-zinc-100 rounded-lg px-3 py-2 border border-zinc-700 focus:border-indigo-500 focus:outline-none placeholder:text-zinc-600"
            />
            <p className="text-[11px] text-zinc-500 mt-1">
              For real video references. Get one at console.cloud.google.com
            </p>
          </div>
          <button
            onClick={handleSaveKeys}
            className="w-full bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
          >
            Save
          </button>
        </div>
      )}

      {/* Content */}
      {view === "loading" && (
        <div className="flex-1 flex items-center justify-center">
          <p className="text-zinc-600 text-sm">Loading...</p>
        </div>
      )}
      {view === "interview" && (
        <Interview
          key={chatKey}
          onComplete={handleInterviewComplete}
          onNeedApiKey={() => setShowSettings(true)}
        />
      )}
      {view === "chat" && (
        <Chat
          key={chatKey}
          ref={chatRef}
          onNeedApiKey={() => setShowSettings(true)}
          onGameSignal={(gameType) => setActiveGame(gameType as GameType)}
          onOpenGameMenu={() => setShowGameMenu(true)}
        />
      )}
      {view === "game_test" && (
        <GameTestPanel onBack={() => setView("chat")} />
      )}

      {/* Game menu overlay */}
      {showGameMenu && (
        <GameMenu
          onSelectGame={(gameType) => {
            setShowGameMenu(false);
            setActiveGame(gameType);
          }}
          onClose={() => setShowGameMenu(false)}
        />
      )}

      {/* Active game overlay */}
      {activeGame && (
        <GameOverlay
          gameType={activeGame}
          chatSessionId={chatRef.current?.getSessionId() || undefined}
          onClose={() => setActiveGame(null)}
          onResult={(_result: GameResultResponse) => {
            // Game result will be fed back to chat via the Chat component
          }}
        />
      )}
    </div>
  );
}
