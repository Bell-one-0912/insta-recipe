import { BookOpen, CalendarDays, ShoppingBasket } from "lucide-react";

export type TabId = "recipes" | "meal-plan" | "grocery";

interface BottomNavProps {
  activeTab: TabId;
  onChangeTab: (tab: TabId) => void;
  uncheckedGroceryCount: number;
}

export function BottomNav({
  activeTab,
  onChangeTab,
  uncheckedGroceryCount,
}: BottomNavProps) {
  return (
    <nav className="bottom-nav" aria-label="주요 메뉴">
      <div className="bottom-nav-inner">
        <button
          id="nav-recipes"
          type="button"
          className={`nav-item ${activeTab === "recipes" ? "active" : ""}`}
          onClick={() => onChangeTab("recipes")}
        >
          <BookOpen size={20} />
          <span>레시피북</span>
        </button>
        <button
          id="nav-meal-plan"
          type="button"
          className={`nav-item ${activeTab === "meal-plan" ? "active" : ""}`}
          onClick={() => onChangeTab("meal-plan")}
        >
          <CalendarDays size={20} />
          <span>주간 식단</span>
        </button>
        <button
          id="nav-grocery"
          type="button"
          className={`nav-item ${activeTab === "grocery" ? "active" : ""}`}
          onClick={() => onChangeTab("grocery")}
        >
          <ShoppingBasket size={20} />
          <span>장보기</span>
          {uncheckedGroceryCount > 0 && (
            <span className="nav-count">{uncheckedGroceryCount}</span>
          )}
        </button>
      </div>
    </nav>
  );
}
