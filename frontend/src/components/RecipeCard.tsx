import { Clock, Flame, Heart, Star, Users, Utensils } from "lucide-react";
import type { CoupleSettings, PartnerId, Recipe } from "../types";

interface RecipeCardProps {
  recipe: Recipe;
  settings: CoupleSettings;
  activePartner: PartnerId;
  onSelect: (recipe: Recipe) => void;
  onToggleWant: (recipeId: number) => void;
}

export function RecipeCard({
  recipe,
  settings,
  activePartner,
  onSelect,
  onToggleWant,
}: RecipeCardProps) {
  const bothWant = recipe.want_by_a && recipe.want_by_b;
  const iWant = activePartner === "partner_a" ? recipe.want_by_a : recipe.want_by_b;

  return (
    <article
      className="recipe-card"
      onClick={() => onSelect(recipe)}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onSelect(recipe);
        }
      }}
    >
      <div className="recipe-thumb">
        {recipe.thumbnail_url ? (
          <img src={recipe.thumbnail_url} alt={recipe.title} loading="lazy" />
        ) : (
          <div className="recipe-thumb-fallback">
            <Utensils size={28} />
            <span>{recipe.category}</span>
          </div>
        )}
        <div className="thumb-badges">
          <span className="badge">{recipe.category}</span>
          {bothWant && (
            <span className="badge badge-match">
              <Heart size={12} fill="currentColor" /> 둘 다 픽!
            </span>
          )}
        </div>
      </div>

      <div className="recipe-body">
        <h2 className="recipe-title">{recipe.title}</h2>
        {recipe.summary && <p className="recipe-summary">{recipe.summary}</p>}

        <div className="recipe-meta">
          <span>
            <Clock size={14} /> {recipe.cook_time_minutes}분
          </span>
          <span>
            <Users size={14} /> {recipe.servings}인분
          </span>
          <span>
            <Flame size={14} /> {recipe.difficulty}
          </span>
          {recipe.avg_rating !== null && (
            <span style={{ color: "var(--gold)", fontWeight: 600 }}>
              <Star size={14} fill="currentColor" /> {recipe.avg_rating} ({recipe.cook_count})
            </span>
          )}
        </div>

        {recipe.tags.length > 0 && (
          <div className="tag-list">
            {recipe.tags.slice(0, 4).map((tag) => (
              <span key={tag} className="tag">
                #{tag}
              </span>
            ))}
          </div>
        )}

        <div className="recipe-footer">
          <button
            type="button"
            className={`want-btn ${iWant ? "wanted" : ""}`}
            onClick={(e) => {
              e.stopPropagation();
              onToggleWant(recipe.id);
            }}
          >
            <Heart size={14} fill={iWant ? "currentColor" : "none"} />
            <span>먹고 싶어요</span>
          </button>

          <div className="partner-dots" title="먹고 싶어요 표시">
            {recipe.want_by_a && <span>{settings.partner_a_emoji}</span>}
            {recipe.want_by_b && <span>{settings.partner_b_emoji}</span>}
            {!recipe.want_by_a && !recipe.want_by_b && (
              <span style={{ fontSize: "0.74rem" }}>
                {recipe.added_by === "partner_a"
                  ? `${settings.partner_a_emoji} 저장`
                  : `${settings.partner_b_emoji} 저장`}
              </span>
            )}
          </div>
        </div>
      </div>
    </article>
  );
}
