import { request } from "../api";
import type {
  GameType,
  GameStartResponse,
  GameResultResponse,
  GameInfo,
} from "./types";

export function startGame(gameType: GameType, config?: Partial<{ rounds_count: number; difficulty: number; mobile: boolean }>) {
  return request<GameStartResponse>("/api/game/start", {
    game_type: gameType,
    config: config || null,
  });
}

export function submitResult(data: {
  game_id: string;
  game_type: string;
  score: number;
  words_correct: string[];
  words_wrong: string[];
  rounds_total: number;
  rounds_correct: number;
  duration: number;
  chat_session_id?: string;
}) {
  return request<GameResultResponse>("/api/game/result", data);
}

export function getProgress() {
  return request<Record<string, unknown>[]>("/api/game/progress");
}

export function getAvailable() {
  return request<GameInfo[]>("/api/game/available");
}

export function getGameReaction(sessionId: string, result: GameResultResponse) {
  return request<{ reply: string }>("/api/game/reaction", {
    session_id: sessionId,
    result,
  });
}
