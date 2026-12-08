import { useState } from "react";
import {
  ChefHat,
  Clock,
  ExternalLink,
  Heart,
  Minus,
  Plus,
  ShoppingBasket,
  Star,
  Trash2,
  X,
} from "lucide-react";
import { api } from "../api/client";
import type { CookedBy, CoupleSettings, PartnerId, Recipe } from "../types";
import { scaleAmount } from "../utils/scaling";

interface RecipeDetailModalProps {
  recipe: Recipe;
  settings: CoupleSettings;
  activePartner: PartnerId;
  onClose: () => void;
  onToggleWant: (recipeId: number) => void;
  onStartCookMode: (recipe: Recipe) => void;
  onAddedToGrocery: (count: number) => void;
  onRecipeUpdated: (recipe: Recipe) => void;
  onDeleted: (recipeId: number) => void;
}

export function RecipeDetailModal({
  recipe,
  settings,
  activePartner,
  onClose,
  onToggleWant,
  onStartCookMode,
  onAddedToGrocery,
  onRecipeUpdated,
  onDeleted,
}: RecipeDetailModalProps) {
  const [servings, setServings] = useState(recipe.servings || 2);
  const [addingGrocery, setAddingGrocery] = useState(false);

  // Cook log form state
  const [cookedBy, setCookedBy] = useState<CookedBy>("both");
  const [rating, setRating] = useState(5);
  const [memo, setMemo] = useState("");
  const [logging, setLogging] = useState(false);

  const scale = servings / (recipe.servings || 2);
  const iWant = activePartner === "partner_a" ? recipe.want_by_a : recipe.want_by_b;

  const handleAddGrocery = async () => {
    setAddingGrocery(true);
    try {
      const items = await api.addGroceryFromRecipe({
        recipe_id: recipe.id,
        servings_scale: scale,
        added_by: activePartner,
      });
      onAddedToGrocery(items.length);
    } finally {
      setAddingGrocery(false);
    }
  };

  const handleAddLog = async (e: React.FormEvent) => {
    e.preventDefault();
    setLogging(true);
    try {
      const newLog = await api.addCookLog(recipe.id, { cooked_by: cookedBy, rating, memo });
      const nextLogs = [newLog, ...recipe.cook_logs];
      const nextAvg =
        Math.round((nextLogs.reduce((acc, l) => acc + l.rating, 0) / nextLogs.length) * 10) / 10;
      onRecipeUpdated({
        ...recipe,
        cook_logs: nextLogs,
        cook_count: nextLogs.length,
        avg_rating: nextAvg,
      });
      setMemo("");
    } finally {
      setLogging(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm(`"${recipe.title}" 레시피를 삭제할까요?`)) return;
    await api.deleteRecipe(recipe.id);
    onDeleted(recipe.id);
  };

  const labelCookedBy = (who: string) => {
    if (who === "partner_a") return `${settings.partner_a_emoji} ${settings.partner_a_name}`;
    if (who === "partner_b") return `${settings.partner_b_emoji} ${settings.partner_b_name}`;
    return `${settings.partner_a_emoji}${settings.partner_b_emoji} 함께 요리`;
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <span className="tag" style={{ marginBottom: 4, display: "inline-block" }}>
              {recipe.category} · {recipe.difficulty}
            </span>
            <h2 className="modal-title">{recipe.title}</h2>
          </div>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="닫기">
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          {recipe.summary && <p style={{ color: "var(--text-muted)" }}>{recipe.summary}</p>}

          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => onStartCookMode(recipe)}
            >
              <ChefHat size={16} /> 요리 모드 시작
            </button>
            <button
              type="button"
              className="btn btn-sage"
              onClick={handleAddGrocery}
              disabled={addingGrocery}
            >
              <ShoppingBasket size={16} />
              {addingGrocery ? "담는 중..." : `재료 장보기에 담기 (${servings}인분)`}
            </button>
            <button
              type="button"
              className={`want-btn ${iWant ? "wanted" : ""}`}
              style={{ padding: "10px 14px" }}
              onClick={() => onToggleWant(recipe.id)}
            >
              <Heart size={15} fill={iWant ? "currentColor" : "none"} />
              먹고 싶어요
            </button>
            {recipe.source_url && (
              <a
                href={recipe.source_url}
                target="_blank"
                rel="noreferrer"
                className="btn btn-secondary"
                style={{ textDecoration: "none" }}
              >
                <ExternalLink size={15} /> 원본 릴스
              </a>
            )}
          </div>

          <div className="recipe-meta" style={{ fontSize: "0.86rem" }}>
            <span>
              <Clock size={15} /> 조리시간 {recipe.cook_time_minutes}분
            </span>
            {recipe.author_handle && <span>출처 {recipe.author_handle}</span>}
          </div>

          {/* Ingredients with Serving Scaler */}
          <div className="section-card">
            <div className="section-header">
              <span className="section-title">재료 ({recipe.ingredients.length})</span>
              <div className="scale-control">
                <button
                  type="button"
                  onClick={() => setServings((s) => Math.max(1, s - 1))}
                  aria-label="인분 줄이기"
                >
                  <Minus size={14} />
                </button>
                <span style={{ minWidth: 44, textAlign: "center" }}>{servings}인분</span>
                <button
                  type="button"
                  onClick={() => setServings((s) => Math.min(10, s + 1))}
                  aria-label="인분 늘리기"
                >
                  <Plus size={14} />
                </button>
              </div>
            </div>
            <ul className="ingredient-list">
              {recipe.ingredients.map((ing, idx) => (
                <li key={idx} className="ingredient-item">
                  <span>{ing.name}</span>
                  <span className="ingredient-amount">
                    {scaleAmount(ing.amount, ing.unit, scale)}
                  </span>
                </li>
              ))}
            </ul>
          </div>

          {/* Steps */}
          <div className="section-card">
            <div className="section-header">
              <span className="section-title">조리 순서</span>
            </div>
            <ol className="step-list">
              {recipe.steps.map((step) => (
                <li key={step.step_number} className="step-item">
                  <span className="step-num">{step.step_number}</span>
                  <div style={{ flex: 1 }}>
                    <p>{step.instruction}</p>
                    {step.tip && <div className="step-tip">💡 {step.tip}</div>}
                  </div>
                </li>
              ))}
            </ol>
          </div>

          {/* Couple Cook Logs */}
          <div className="section-card">
            <div className="section-header">
              <span className="section-title">
                부부 요리 후기 ({recipe.cook_logs.length})
              </span>
            </div>

            <form onSubmit={handleAddLog} style={{ display: "flex", flexDirection: "column", gap: 10, marginBottom: 14 }}>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                <select
                  className="select"
                  style={{ width: "auto" }}
                  value={cookedBy}
                  onChange={(e) => setCookedBy(e.target.value as CookedBy)}
                >
                  <option value="both">함께 요리</option>
                  <option value="partner_a">{settings.partner_a_name} 요리</option>
                  <option value="partner_b">{settings.partner_b_name} 요리</option>
                </select>

                <div style={{ display: "inline-flex", gap: 3 }}>
                  {[1, 2, 3, 4, 5].map((n) => (
                    <button
                      key={n}
                      type="button"
                      onClick={() => setRating(n)}
                      aria-label={`별점 ${n}점`}
                      style={{ color: n <= rating ? "var(--gold)" : "#d5cdc0" }}
                    >
                      <Star size={20} fill="currentColor" />
                    </button>
                  ))}
                </div>
              </div>

              <div style={{ display: "flex", gap: 8 }}>
                <input
                  className="input"
                  placeholder="예: 간장 반 스푼 줄이면 딱 좋아요!"
                  value={memo}
                  onChange={(e) => setMemo(e.target.value)}
                />
                <button type="submit" className="btn btn-primary btn-sm" disabled={logging}>
                  해먹었어요!
                </button>
              </div>
            </form>

            {recipe.cook_logs.length > 0 && (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {recipe.cook_logs.map((log) => (
                  <div
                    key={log.id}
                    style={{
                      background: "var(--surface)",
                      border: "1px solid var(--border)",
                      borderRadius: 10,
                      padding: "10px 12px",
                      fontSize: "0.86rem",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                      <strong>{labelCookedBy(log.cooked_by)}</strong>
                      <span style={{ color: "var(--gold)", fontWeight: 600 }}>
                        {"★".repeat(log.rating)}
                      </span>
                    </div>
                    {log.memo && <p style={{ color: "var(--text-muted)" }}>{log.memo}</p>}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="modal-footer">
          <button
            type="button"
            className="btn btn-danger btn-sm"
            style={{ marginRight: "auto" }}
            onClick={handleDelete}
          >
            <Trash2 size={15} /> 레시피 삭제
          </button>
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            닫기
          </button>
        </div>
      </div>
    </div>
  );
}
