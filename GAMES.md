# HUGINN Game System

## Philosophy

HUGINN is a **chat app that triggers games**. Chat is the hub. The character is the game master. Games are full-screen experiences launched from conversation, with results feeding back into chat.

The student doesn't think "I'm studying English." They think "I need to get past wave 15."

Words are **ammo, fuel, building blocks** — not flashcard content.

## Vocabulary Context

- **1,285 words HUGINN must teach** (224 basics + 1,061 ESL)
- **2,308 manga words** for reinforcement
- **3,593 total** in huginn.db
- Games pull words from the vocabulary pipeline based on what the student needs to learn next

## The Games

### 1. Scrabble
The anchor game. Always available. Turn-based against the character.
- Character is opponent AND coach
- Plays words from target vocabulary (modeling)
- Reacts in Mongolian when student plays a word
- Deliberately sets up the board so target words become playable
- Adjusts difficulty by how hard it plays
- The game IS the conversation — no separate mode

### 2. Zombie Horde — Fog of War Shooter
Unknown/clouded figures approach through fog. Mongolian word appears — type the English to identify friend or foe.
- Correct match on zombie = kill. Points.
- Correct match on civilian = spare them. Points.
- **Wrong match = kill a civilian.** Moral penalty, not just score penalty.
- Forces ACCURACY + speed. Can't just spam.
- Wave system. Boss waves need full sentences.

### 3. Word Drop — Tetris Fragment
Word fragments sit at the bottom. A letter piece drops. Place it in the right slot.
- `ELE___NT` + dropping `PHA` → drop in slot → "ELEPHANT" → clear → next
- No grid management, no rotation. Pure recognition speed.
- Faster placement = more points. Slow = piece lands wrong = damage.
- Speed increases over time.

### 4. Zombie Escape — Endless Door Runner
Prince of Persia meets dungeon escape. Zombies chase you. Doors are locked.
- Each door = word puzzle. Solve it = sprint through.
- Next door = harder word. Zombies always getting closer.
- **You always die eventually.** Score = how many doors deep.
- Instant respawn. "One more try" loop. Temple Run / Flappy Bird addiction.
- No loot, no leveling, no complexity. Pure survival.

### 5. Word Search — Swipe Grid
Instagram "find the first word" mechanic. Grid of letters.
- Mongolian word appears → swipe/draw line through the English translation in the grid
- Timer running. Streak bonuses. Grid refreshes as you clear words.
- The **bathroom game**. 2 minutes, no commitment, pure reflex.

### 6. Bridge Run — Crumbling Path
Avatar runs forward automatically. Bridge crumbles behind.
- Mongolian word flashes → type the English → bridge extends → keep running
- Too slow → stone crumbles → fall → death
- Frequent death expected. Instant respawn. Visual urgency (you SEE the floor disappearing).
- High score = distance. Daily challenges.

### 7. Lava Tower — Inverted Matching
**Pick the WRONG matches to climb.** Inverted logic.
- Grid of word pairs. Most are correct. A few are wrong.
- Identify the incorrect pairs → climb one level → escape the lava
- Pick a correct pair by mistake → step in lava → lose a level
- Forces DEEPER processing: must know what's right to identify what's wrong
- Rising lava. Clock ticking. Too many mistakes = cooked.

### 8. Crossword Sudoku — Logic Grid
Grid puzzle. Row clues = Mongolian definitions. Column clues = categories.
- Fill grid with English words satisfying both constraints. One valid solution.
- Daily puzzle. Difficulty tiers. Streak tracking.
- No time pressure. Deep thinking. Satisfying "aha" moments.

### Future Candidates (not in v1)
- **Battle Cards** — Slay the Spire deck builder. Words are cards. Category synergies.
- **Rhythm Type** — Guitar Hero with words synced to music beats.
- **Word Royale** — Multiplayer. Same letters, form words, elimination rounds.
- **Escape Room** — Themed puzzle sequences requiring English comprehension.

## Architecture

### Chat-Game Loop
```
Character in chat: "Зомбинууд ирж байна! 🧟 Тэднийг зогсоож чадах уу?"
  → Game launches (full-screen)
  → Student plays → results
  → Return to chat
  → Character reacts: "Өө 23 хаалга! Шинэ рекорд! 🔥"
```

### Shared Engine (build once, all games use)
- **Word Picker** — selects words based on what student needs to learn next (basics > esl > manga priority)
- **Difficulty Scaler** — adjusts based on performance history
- **Score/Progress Tracker** — persists in huginn.db (game_sessions, game_scores tables)
- **Result Reporter** — feeds game outcomes back to chat LLM as context
- **Reward System** — XP, streaks, unlocks across all games

### Translation Pipeline (required for games)
- Each word needs: Mongolian translation, example sentence, category (for distractors)
- LLM batch job to generate translations, stored in huginn.db vocabulary table
- New columns: `translation_mn`, `example_sentence`, `category`

### Game Trigger Protocol
- LLM response can include a game signal detected by the harness
- Harness builds game data deterministically (rounds, distractors, config)
- Frontend detects game data → launches full-screen game component
- Game results POST back to API → injected into conversation context

### Data Model
```sql
-- New tables in huginn.db
CREATE TABLE game_sessions (
    id TEXT PRIMARY KEY,
    game_type TEXT NOT NULL,
    started_at TEXT NOT NULL,
    ended_at TEXT,
    score INTEGER DEFAULT 0,
    words_tested TEXT,    -- JSON array
    words_correct TEXT,   -- JSON array
    words_wrong TEXT,     -- JSON array
    high_score BOOLEAN DEFAULT 0
);

CREATE TABLE game_progress (
    game_type TEXT PRIMARY KEY,
    high_score INTEGER DEFAULT 0,
    total_plays INTEGER DEFAULT 0,
    total_words_correct INTEGER DEFAULT 0,
    last_played TEXT
);

-- New columns on vocabulary table
ALTER TABLE vocabulary ADD COLUMN translation_mn TEXT;
ALTER TABLE vocabulary ADD COLUMN example_sentence TEXT;
ALTER TABLE vocabulary ADD COLUMN category TEXT;
```

### Frontend Structure
```
frontend/src/games/
  ├── GameLauncher.tsx      -- Detects game signal, launches full-screen
  ├── GameResult.tsx        -- Score screen, feeds back to chat
  ├── shared/
  │   ├── Timer.tsx
  │   ├── ScoreDisplay.tsx
  │   └── WordDisplay.tsx
  ├── Scrabble/
  ├── ZombieHorde/
  ├── WordDrop/
  ├── ZombieEscape/
  ├── WordSearch/
  ├── BridgeRun/
  ├── LavaTower/
  └── CrosswordSudoku/
```

## Build Order
1. **Translation pipeline** — batch-generate Mongolian translations + categories for all 3,593 words
2. **Shared game engine** — word picker, difficulty scaler, score tracker, result reporter
3. **Scrabble** — the anchor game, always available
4. **Zombie Horde** or **Bridge Run** — first action game (high engagement, medium complexity)
5. **Word Search** — the casual/mobile game
6. **Remaining games** — one at a time based on student feedback
