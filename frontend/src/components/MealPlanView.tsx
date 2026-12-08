import { useState } from "react";
import { Plus, ShoppingBasket, Trash2 } from "lucide-react";
import { api } from "../api/client";
import type { CoupleSettings, MealPlan, MealSlot, PartnerId, Recipe } from "../types";
import { getWeekDates } from "../utils/scaling";

interface MealPlanViewProps {
  plans: MealPlan[];
  recipes: Recipe[];
  settings: CoupleSettings;
  activePartner: PartnerId;
  onRefreshPlans: () => Promise<void>;
  onExportedGrocery: (count: number) => void;
}

const SLOT_LABELS: Record<MealSlot, string> = {
  brunch: "아침·브런치",
  lunch: "점심",
  dinner: "저녁",
};

export function MealPlanView({
  plans,
  recipes,
  settings,
  activePartner,
  onRefreshPlans,
  onExportedGrocery,
}: MealPlanViewProps) {
  const week = getWeekDates();
  const [selectedDate, setSelectedDate] = useState(week[0].dateStr);
  const [slot, setSlot] = useState<MealSlot>("dinner");
  const [recipeId, setRecipeId] = useState<string>("");
  const [customTitle, setCustomTitle] = useState("");
  const [saving, setSaving] = useState(false);
  const [exporting, setExporting] = useState(false);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!recipeId && !customTitle.trim()) return;
    setSaving(true);
    try {
      await api.createMealPlan({
        plan_date: selectedDate,
        meal_slot: slot,
        recipe_id: recipeId ? Number(recipeId) : null,
        custom_title: customTitle.trim(),
        assigned_by: activePartner,
        note: "",
      });
      setRecipeId("");
      setCustomTitle("");
      await onRefreshPlans();
    } finally {
      setSaving(false);
    }
  };

  const handleExport = async () => {
    setExporting(true);
    try {
      const res = await api.exportMealPlanToGrocery(
        week[0].dateStr,
        week[week.length - 1].dateStr,
        activePartner
      );
      onExportedGrocery(res.added_count);
    } finally {
      setExporting(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div className="panel-card">
        <div className="section-header" style={{ flexWrap: "wrap" }}>
          <div>
            <h2 className="modal-title">이번 주 부부 식단표</h2>
            <p className="brand-sub">
              {week[0].shortDate} (월) ~ {week[6].shortDate} (일)
            </p>
          </div>
          <button
            type="button"
            className="btn btn-sage btn-sm"
            onClick={handleExport}
            disabled={exporting}
          >
            <ShoppingBasket size={15} />
            {exporting ? "내보내는 중..." : "이번 주 식단 재료 장보기에 담기"}
          </button>
        </div>

        <form
          onSubmit={handleAdd}
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
            gap: 8,
            marginTop: 12,
          }}
        >
          <select
            className="select"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
          >
            {week.map((d) => (
              <option key={d.dateStr} value={d.dateStr}>
                {d.shortDate} ({d.dayLabel}) {d.isToday ? "· 오늘" : ""}
              </option>
            ))}
          </select>

          <select
            className="select"
            value={slot}
            onChange={(e) => setSlot(e.target.value as MealSlot)}
          >
            <option value="dinner">저녁</option>
            <option value="lunch">점심</option>
            <option value="brunch">아침·브런치</option>
          </select>

          <select
            className="select"
            value={recipeId}
            onChange={(e) => setRecipeId(e.target.value)}
          >
            <option value="">저장된 레시피 선택...</option>
            {recipes.map((r) => (
              <option key={r.id} value={r.id}>
                {r.title}
              </option>
            ))}
          </select>

          <input
            className="input"
            placeholder="또는 직접 입력 (외식 등)"
            value={customTitle}
            onChange={(e) => setCustomTitle(e.target.value)}
          />

          <button type="submit" className="btn btn-primary" disabled={saving}>
            <Plus size={16} /> 식단 추가
          </button>
        </form>
      </div>

      <div className="week-grid">
        {week.map((day) => {
          const dayPlans = plans.filter((p) => p.plan_date === day.dateStr);
          return (
            <div key={day.dateStr} className={`day-card ${day.isToday ? "today" : ""}`}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong>
                  {day.shortDate} ({day.dayLabel})
                </strong>
                {day.isToday && <span className="badge badge-match">오늘</span>}
              </div>

              {dayPlans.length === 0 ? (
                <p style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
                  아직 정해진 메뉴가 없어요
                </p>
              ) : (
                dayPlans.map((p) => (
                  <div
                    key={p.id}
                    style={{
                      background: "var(--bg)",
                      border: "1px solid var(--border)",
                      borderRadius: 10,
                      padding: "8px 10px",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: 8,
                    }}
                  >
                    <div>
                      <div style={{ fontSize: "0.74rem", color: "var(--sage)", fontWeight: 700 }}>
                        {SLOT_LABELS[p.meal_slot]}{" "}
                        {p.assigned_by === "partner_a"
                          ? settings.partner_a_emoji
                          : settings.partner_b_emoji}
                      </div>
                      <div style={{ fontSize: "0.88rem", fontWeight: 600 }}>
                        {p.recipe_title || p.custom_title}
                      </div>
                    </div>
                    <button
                      type="button"
                      className="btn btn-ghost"
                      onClick={async () => {
                        await api.deleteMealPlan(p.id);
                        await onRefreshPlans();
                      }}
                      aria-label="식단 삭제"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                ))
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
