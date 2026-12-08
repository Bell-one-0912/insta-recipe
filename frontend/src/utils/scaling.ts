export function scaleAmount(amount: string, unit: string, scale: number): string {
  const raw = amount.trim();
  if (!raw) return unit.trim();
  if (Math.abs(scale - 1) < 1e-6) return `${raw}${unit}`.trim();

  let num: number | null = null;
  const frac = raw.match(/^(\d+)\s*\/\s*(\d+)$/);
  if (frac) {
    const denom = Number(frac[2]);
    if (denom) num = Number(frac[1]) / denom;
  } else if (!Number.isNaN(Number(raw))) {
    num = Number(raw);
  }

  if (num === null) return `${raw}${unit}`.trim();
  const scaled = num * scale;
  const formatted = Number.isInteger(scaled)
    ? String(scaled)
    : scaled.toFixed(1).replace(/\.0$/, "");
  return `${formatted}${unit}`.trim();
}

export function getWeekDates(baseDate = new Date()): { dateStr: string; dayLabel: string; shortDate: string; isToday: boolean }[] {
  const d = new Date(baseDate);
  const day = d.getDay(); // 0=Sun..6=Sat
  const diffToMonday = day === 0 ? -6 : 1 - day;
  const monday = new Date(d);
  monday.setDate(d.getDate() + diffToMonday);

  const todayStr = formatDateISO(new Date());
  const labels = ["월", "화", "수", "목", "금", "토", "일"];

  return labels.map((dayLabel, idx) => {
    const cur = new Date(monday);
    cur.setDate(monday.getDate() + idx);
    const dateStr = formatDateISO(cur);
    return {
      dateStr,
      dayLabel,
      shortDate: `${cur.getMonth() + 1}/${cur.getDate()}`,
      isToday: dateStr === todayStr,
    };
  });
}

export function formatDateISO(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}
