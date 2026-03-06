import { useState, useRef, useCallback } from "react";

interface WordSearchGridProps {
  grid: string[][];
  gridSize: number;
  targetWord: string;
  onWordFound: (word: string) => void;
}

interface Cell {
  row: number;
  col: number;
}

export default function WordSearchGrid({ grid, gridSize, targetWord, onWordFound }: WordSearchGridProps) {
  const [selecting, setSelecting] = useState(false);
  const [selectedCells, setSelectedCells] = useState<Cell[]>([]);
  const [foundCells, setFoundCells] = useState<Set<string>>(new Set());
  const [wrongFlash, setWrongFlash] = useState(false);
  const gridRef = useRef<HTMLDivElement>(null);

  const cellKey = (r: number, c: number) => `${r},${c}`;

  const getCellFromPoint = useCallback((clientX: number, clientY: number): Cell | null => {
    const gridEl = gridRef.current;
    if (!gridEl) return null;
    const rect = gridEl.getBoundingClientRect();
    const cellW = rect.width / gridSize;
    const cellH = rect.height / gridSize;
    const col = Math.floor((clientX - rect.left) / cellW);
    const row = Math.floor((clientY - rect.top) / cellH);
    if (row < 0 || row >= gridSize || col < 0 || col >= gridSize) return null;
    return { row, col };
  }, [gridSize]);

  function isValidSelection(cells: Cell[]): boolean {
    if (cells.length < 2) return true;
    const dr = cells[1].row - cells[0].row;
    const dc = cells[1].col - cells[0].col;
    for (let i = 2; i < cells.length; i++) {
      if (cells[i].row - cells[i - 1].row !== dr || cells[i].col - cells[i - 1].col !== dc) {
        return false;
      }
    }
    return true;
  }

  function getSelectedWord(cells: Cell[]): string {
    return cells.map((c) => grid[c.row]?.[c.col] || "").join("");
  }

  function handleStart(cell: Cell) {
    setSelecting(true);
    setSelectedCells([cell]);
    setWrongFlash(false);
  }

  function handleMove(cell: Cell) {
    if (!selecting) return;
    const last = selectedCells[selectedCells.length - 1];
    if (!last || (last.row === cell.row && last.col === cell.col)) return;

    const start = selectedCells[0];
    const dr = Math.sign(cell.row - start.row);
    const dc = Math.sign(cell.col - start.col);
    if (dr === 0 && dc === 0) return;

    const newCells: Cell[] = [];
    let r = start.row, c = start.col;
    while (r >= 0 && r < gridSize && c >= 0 && c < gridSize) {
      newCells.push({ row: r, col: c });
      if (r === cell.row && c === cell.col) break;
      r += dr;
      c += dc;
      if (newCells.length > gridSize) break;
    }

    if (isValidSelection(newCells)) {
      setSelectedCells(newCells);
    }
  }

  function handleEnd() {
    if (!selecting) return;
    setSelecting(false);
    const word = getSelectedWord(selectedCells);
    if (word === targetWord) {
      setFoundCells(new Set(selectedCells.map((c) => cellKey(c.row, c.col))));
      onWordFound(word);
    } else if (selectedCells.length > 1) {
      setWrongFlash(true);
      setTimeout(() => setWrongFlash(false), 300);
    }
    setSelectedCells([]);
  }

  function onMouseDown(e: React.MouseEvent) {
    const cell = getCellFromPoint(e.clientX, e.clientY);
    if (cell) handleStart(cell);
  }
  function onMouseMove(e: React.MouseEvent) {
    if (!selecting) return;
    const cell = getCellFromPoint(e.clientX, e.clientY);
    if (cell) handleMove(cell);
  }
  function onTouchStart(e: React.TouchEvent) {
    const cell = getCellFromPoint(e.touches[0].clientX, e.touches[0].clientY);
    if (cell) handleStart(cell);
  }
  function onTouchMove(e: React.TouchEvent) {
    e.preventDefault();
    const cell = getCellFromPoint(e.touches[0].clientX, e.touches[0].clientY);
    if (cell) handleMove(cell);
  }

  const selectedSet = new Set(selectedCells.map((c) => cellKey(c.row, c.col)));
  const cellSize = `min(${88 / gridSize}vw, ${88 / gridSize}vh, 42px)`;

  return (
    <div
      ref={gridRef}
      className={`inline-grid select-none touch-none rounded-lg p-1 transition-colors duration-150 ${
        wrongFlash ? "bg-red-900/40" : "bg-zinc-900/80"
      }`}
      style={{
        gridTemplateColumns: `repeat(${gridSize}, ${cellSize})`,
        gridTemplateRows: `repeat(${gridSize}, ${cellSize})`,
        gap: "3px",
        boxShadow: "0 0 30px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255,255,255,0.05)",
        border: "1px solid rgba(63, 63, 70, 0.5)",
      }}
      onMouseDown={onMouseDown}
      onMouseMove={onMouseMove}
      onMouseUp={handleEnd}
      onMouseLeave={handleEnd}
      onTouchStart={onTouchStart}
      onTouchMove={onTouchMove}
      onTouchEnd={handleEnd}
    >
      {grid.map((row, r) =>
        row.map((letter, c) => {
          const key = cellKey(r, c);
          const isSelected = selectedSet.has(key);
          const isFound = foundCells.has(key);

          return (
            <div
              key={key}
              className={`flex items-center justify-center font-bold rounded transition-all duration-100 cursor-pointer ${
                isFound
                  ? "bg-emerald-500 text-white shadow-lg shadow-emerald-500/30 scale-105"
                  : isSelected
                    ? "bg-indigo-500 text-white shadow-md shadow-indigo-500/20 scale-105"
                    : "bg-zinc-800/90 text-zinc-300 hover:bg-zinc-700/90 border border-zinc-700/50"
              }`}
              style={{
                width: cellSize,
                height: cellSize,
                fontSize: `calc(${cellSize} * 0.48)`,
                fontFamily: "'Courier New', Courier, monospace",
                letterSpacing: "0.05em",
                textShadow: isSelected || isFound ? "0 1px 2px rgba(0,0,0,0.3)" : "none",
              }}
            >
              {letter}
            </div>
          );
        })
      )}
    </div>
  );
}
