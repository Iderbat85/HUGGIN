import type { ExtractionResult, ContentSuggestion } from "./api";

export function stripTimestamps(text: string): string {
  return text.replace(/\(?\d{1,2}:\d{2}\s*(?:AM|PM|am|pm)\)?\s*/g, "").trim();
}

export function formatTime(ts?: number): string {
  if (!ts) return "";
  const d = new Date(ts);
  return d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

export function TypingIndicator() {
  return (
    <div className="flex">
      <div className="bg-zinc-800/80 rounded-2xl rounded-bl-sm px-4 py-3">
        <div className="flex gap-1">
          <div className="w-2 h-2 bg-zinc-500 rounded-full dot-1" />
          <div className="w-2 h-2 bg-zinc-500 rounded-full dot-2" />
          <div className="w-2 h-2 bg-zinc-500 rounded-full dot-3" />
        </div>
      </div>
    </div>
  );
}

export function ContentCard({ data }: { data: ContentSuggestion }) {
  const pct = Math.round(data.comprehension * 100);
  const startSec = Math.floor(data.video.start_time);

  return (
    <div className="max-w-[85%] bg-zinc-800/60 rounded-2xl rounded-bl-sm overflow-hidden border border-zinc-700/30">
      {data.intro && (
        <div className="px-4 pt-3 pb-2 text-[15px] leading-relaxed text-zinc-100 whitespace-pre-wrap">
          {data.intro}
        </div>
      )}
      <div className="px-4 py-2 text-[15px] leading-relaxed text-zinc-200 whitespace-pre-wrap bg-zinc-800/40">
        {data.rewrite}
      </div>
      <div className="aspect-video">
        <iframe
          src={`https://www.youtube.com/embed/${data.video.video_id}?start=${startSec}`}
          className="w-full h-full"
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
          allowFullScreen
          title={data.video.title}
        />
      </div>
      <div className="px-4 py-2.5 flex items-center justify-between text-xs text-zinc-500">
        <span>{data.video.channel}</span>
        <span>{pct}% comprehension</span>
      </div>
    </div>
  );
}

export function ExtractionSummary({ data }: { data: ExtractionResult }) {
  const sections: { label: string; items: string[] }[] = [];

  if (data.people?.length)
    sections.push({ label: "People", items: data.people.map((p) => `${p.name}: ${p.details}`) });
  if (data.moments?.length)
    sections.push({ label: "Moments", items: data.moments.map((m) => m.description) });
  if (data.schemes?.length)
    sections.push({ label: "Schemes", items: data.schemes.map((s) => s.description) });
  if (data.words_produced?.length)
    sections.push({ label: "English words used", items: [data.words_produced.join(", ")] });
  if (data.mood)
    sections.push({ label: "Mood", items: [data.mood] });

  if (!sections.length) return null;

  return (
    <div className="space-y-2 text-sm">
      {sections.map((s) => (
        <div key={s.label}>
          <span className="text-zinc-400">{s.label}:</span>{" "}
          <span className="text-zinc-300">{s.items.join(" / ")}</span>
        </div>
      ))}
    </div>
  );
}
