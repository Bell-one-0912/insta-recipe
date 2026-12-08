import { useCallback, useEffect, useMemo, useState } from "react";
import { Dices, Heart, Plus, Search } from "lucide-react";
import { api, getStoredPasscode, setStoredPasscode } from "./api/client";
import { AddRecipeModal } from "./components/AddRecipeModal";
import { BottomNav, type TabId } from "./components/BottomNav";
import { CookModeModal } from "./components/CookModeModal";
import { GroceryView } from "./components/GroceryView";
import { Header } from "./components/Header";
import { MealPlanView } from "./components/MealPlanView";
import { RecipeCard } from "./components/RecipeCard";
import { RecipeDetailModal } from "./components/RecipeDetailModal";
import { SettingsModal } from "./components/SettingsModal";
import { ShareSetupModal } from "./components/ShareSetupModal";
import {
  CATEGORIES,
  type CoupleSettings,
  type GroceryItem,
  type MealPlan,
  type PartnerId,
  type Recipe,
} from "./types";
import { getWeekDates } from "./utils/scaling";

const PARTNER_STORAGE_KEY = "insta_recipe_active_partner";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

const DEFAULT_SETTINGS: CoupleSettings = {
  couple_name: "우리 집 레시피북",
  partner_a_name: "남편",
  partner_a_emoji: "🧑‍🍳",
  partner_b_name: "아내",
  partner_b_emoji: "👩‍🍳",
  passcode_required: false,
  gemini_configured: false,
  gemini_model: "gemini-4-hydrogen",
};

export function App() {
  const [settings, setSettings] = useState<CoupleSettings>(DEFAULT_SETTINGS);
  const [locked, setLocked] = useState(false);
  const [passcodeInput, setPasscodeInput] = useState("");
  const [passcodeError, setPasscodeError] = useState("");

  const [activePartner, setActivePartner] = useState<PartnerId>(() => {
    const saved = localStorage.getItem(PARTNER_STORAGE_KEY);
    return saved === "partner_b" ? "partner_b" : "partner_a";
  });
  const [activeTab, setActiveTab] = useState<TabId>("recipes");

  const [recipes, setRecipes] = useState<Recipe[]>([]);
  const [grocery, setGrocery] = useState<GroceryItem[]>([]);
  const [mealPlans, setMealPlans] = useState<MealPlan[]>([]);
  const [loading, setLoading] = useState(true);

  // Filters
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<string>("전체");
  const [wantFilter, setWantFilter] = useState<"all" | "both" | "mine">("all");

  // Modals & PWA install
  const [showAddModal, setShowAddModal] = useState(false);
  const [sharedInitial, setSharedInitial] = useState<{
    url: string;
    caption: string;
    autoExtract: boolean;
    autoSave: boolean;
  }>({
    url: "",
    caption: "",
    autoExtract: false,
    autoSave: false,
  });
  const [selectedRecipe, setSelectedRecipe] = useState<Recipe | null>(null);
  const [cookModeRecipe, setCookModeRecipe] = useState<Recipe | null>(null);
  const [showSettings, setShowSettings] = useState(false);
  const [showShareSetup, setShowShareSetup] = useState(false);
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [toast, setToast] = useState("");

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    window.setTimeout(() => setToast(""), 2800);
  }, []);

  useEffect(() => {
    const handler = (e: Event) => {
      e.preventDefault();
      setInstallPrompt(e as BeforeInstallPromptEvent);
    };
    window.addEventListener("beforeinstallprompt", handler);
    return () => window.removeEventListener("beforeinstallprompt", handler);
  }, []);

  const weekRange = useMemo(() => {
    const week = getWeekDates();
    return { start: week[0].dateStr, end: week[week.length - 1].dateStr };
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const coupleSettings = await api.getCoupleSettings();
      setSettings(coupleSettings);

      if (coupleSettings.passcode_required && !getStoredPasscode()) {
        setLocked(true);
        setLoading(false);
        return;
      }

      const [r, g, mp] = await Promise.all([
        api.listRecipes(),
        api.listGrocery(),
        api.listMealPlans(weekRange.start, weekRange.end),
      ]);
      setRecipes(r);
      setGrocery(g);
      setMealPlans(mp);
      setLocked(false);
    } catch (err) {
      if (err instanceof Error && err.message.includes("패스코드")) {
        setLocked(true);
      } else {
        showToast("서버에 연결할 수 없습니다. 백엔드가 실행 중인지 확인해 주세요.");
      }
    } finally {
      setLoading(false);
    }
  }, [weekRange.end, weekRange.start, showToast]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  // Handle PWA Web Share Target & iOS Shortcut (?shared_url=...&shared_text=...&auto=1&auto_save=1)
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const sharedUrl = params.get("shared_url") || "";
    const sharedText = params.get("shared_text") || "";
    const sharedTitle = params.get("shared_title") || "";
    const autoSave = params.get("auto_save") === "1";

    if (sharedUrl || sharedText || sharedTitle) {
      const combined = `${sharedUrl} ${sharedText}`;
      const urlMatch = combined.match(
        /https?:\/\/(?:www\.|m\.)?(?:instagram\.com|instagr\.am)\/[^\s<>"]+/i
      );
      const extractedUrl = urlMatch ? urlMatch[0].replace(/[.,;)]+$/, "") : sharedUrl;
      // Strip the URL itself from caption so only real extra text remains
      const cleanedCaption = [sharedTitle, sharedText]
        .filter(Boolean)
        .join("\n")
        .replace(extractedUrl, "")
        .trim();

      setSharedInitial({
        url: extractedUrl,
        caption: cleanedCaption,
        autoExtract: true,
        autoSave,
      });
      setShowAddModal(true);
      window.history.replaceState({}, "", "/");
    }
  }, []);

  const handleChangePartner = (p: PartnerId) => {
    setActivePartner(p);
    localStorage.setItem(PARTNER_STORAGE_KEY, p);
  };

  const handleUnlock = async (e: React.FormEvent) => {
    e.preventDefault();
    setPasscodeError("");
    try {
      await api.verifyPasscode(passcodeInput.trim());
      setStoredPasscode(passcodeInput.trim());
      setLocked(false);
      await loadAll();
    } catch {
      setPasscodeError("패스코드가 일치하지 않습니다.");
    }
  };

  const handleToggleWant = async (recipeId: number) => {
    const updated = await api.toggleWant(recipeId, activePartner);
    setRecipes((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
    if (selectedRecipe?.id === updated.id) {
      setSelectedRecipe(updated);
    }
  };

  const handleRandomPick = async () => {
    try {
      const picked = await api.pickRandomRecipe(wantFilter === "both");
      setSelectedRecipe(picked);
      showToast(`오늘의 추천 메뉴: ${picked.title}`);
    } catch {
      showToast("추천할 레시피가 아직 없어요!");
    }
  };

  const filteredRecipes = useMemo(() => {
    return recipes.filter((r) => {
      if (selectedCategory !== "전체" && r.category !== selectedCategory) return false;
      if (wantFilter === "both" && !(r.want_by_a && r.want_by_b)) return false;
      if (wantFilter === "mine") {
        const iWant = activePartner === "partner_a" ? r.want_by_a : r.want_by_b;
        if (!iWant) return false;
      }
      if (searchQuery.trim()) {
        const q = searchQuery.trim().toLowerCase();
        const hay = [
          r.title,
          r.summary,
          r.author_handle,
          ...r.tags,
          ...r.ingredients.map((i) => i.name),
        ]
          .join(" ")
          .toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [recipes, selectedCategory, wantFilter, activePartner, searchQuery]);

  const uncheckedGroceryCount = useMemo(
    () => grocery.filter((g) => !g.checked).length,
    [grocery]
  );

  if (locked) {
    return (
      <div className="modal-backdrop" style={{ background: "var(--bg)" }}>
        <form
          className="panel-card"
          style={{ width: "100%", maxWidth: 380, display: "flex", flexDirection: "column", gap: 14 }}
          onSubmit={handleUnlock}
        >
          <h1 className="brand-title" style={{ textAlign: "center" }}>
            {settings.couple_name}
          </h1>
          <p className="brand-sub" style={{ textAlign: "center" }}>
            부부 공유 패스코드를 입력해 입장해 주세요.
          </p>
          {passcodeError && <div className="error-banner">{passcodeError}</div>}
          <input
            className="input"
            type="password"
            placeholder="패스코드 입력"
            value={passcodeInput}
            onChange={(e) => setPasscodeInput(e.target.value)}
            autoFocus
          />
          <button type="submit" className="btn btn-primary">
            입장하기
          </button>
        </form>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <Header
        settings={settings}
        activePartner={activePartner}
        onChangePartner={handleChangePartner}
        onOpenShareSetup={() => setShowShareSetup(true)}
        onOpenSettings={() => setShowSettings(true)}
      />

      <main className="main-container">
        {!loading && !settings.gemini_configured && (
          <div
            className="info-banner"
            style={{
              marginBottom: 16,
              alignItems: "center",
              justifyContent: "space-between",
              flexWrap: "wrap",
              gap: 10,
            }}
          >
            <span>
              <strong>Gemini API 키</strong>만 입력하면 <strong>Gemini 4 Hydrogen</strong>으로 인스타 릴스 자동 정리가 켜집니다.
            </span>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => setShowSettings(true)}
            >
              API 키 입력하기
            </button>
          </div>
        )}

        {activeTab === "recipes" && (
          <>
            <div className="hero-bar">
              <div className="search-box">
                <Search size={18} />
                <input
                  id="recipe-search-input"
                  className="search-input"
                  placeholder="요리명, 재료(예: 숙주, 명란), 태그 검색..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>

              <div className="hero-buttons">
                <button
                  id="random-pick-btn"
                  type="button"
                  className="btn btn-secondary"
                  onClick={handleRandomPick}
                >
                  <Dices size={17} /> 오늘 뭐 먹지?
                </button>
                <button
                  id="add-recipe-btn"
                  type="button"
                  className="btn btn-primary"
                  onClick={() => {
                    setSharedInitial({
                      url: "",
                      caption: "",
                      autoExtract: false,
                      autoSave: false,
                    });
                    setShowAddModal(true);
                  }}
                >
                  <Plus size={17} /> 릴스 추가
                </button>
              </div>
            </div>

            <div className="filter-row" role="group" aria-label="부부 픽 필터">
              <button
                type="button"
                className={`chip chip-want ${wantFilter === "all" ? "active" : ""}`}
                onClick={() => setWantFilter("all")}
              >
                전체 ({recipes.length})
              </button>
              <button
                type="button"
                className={`chip chip-want ${wantFilter === "both" ? "active" : ""}`}
                onClick={() => setWantFilter("both")}
              >
                <Heart size={13} /> 둘 다 먹고 싶은 메뉴 (
                {recipes.filter((r) => r.want_by_a && r.want_by_b).length})
              </button>
              <button
                type="button"
                className={`chip chip-want ${wantFilter === "mine" ? "active" : ""}`}
                onClick={() => setWantFilter("mine")}
              >
                내가 찜한 메뉴
              </button>
            </div>

            <div className="filter-row" role="group" aria-label="카테고리 필터">
              {CATEGORIES.map((cat) => (
                <button
                  key={cat}
                  type="button"
                  className={`chip ${selectedCategory === cat ? "active" : ""}`}
                  onClick={() => setSelectedCategory(cat)}
                >
                  {cat}
                </button>
              ))}
            </div>

            {loading ? (
              <div className="empty-state">레시피를 불러오는 중...</div>
            ) : filteredRecipes.length === 0 ? (
              <div className="empty-state">
                <p style={{ marginBottom: 14 }}>조건에 맞는 레시피가 아직 없어요.</p>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => setShowAddModal(true)}
                >
                  <Plus size={16} /> 첫 인스타 릴스 추가하기
                </button>
              </div>
            ) : (
              <section className="recipe-grid" aria-label="저장된 레시피 목록">
                {filteredRecipes.map((recipe) => (
                  <RecipeCard
                    key={recipe.id}
                    recipe={recipe}
                    settings={settings}
                    activePartner={activePartner}
                    onSelect={setSelectedRecipe}
                    onToggleWant={handleToggleWant}
                  />
                ))}
              </section>
            )}
          </>
        )}

        {activeTab === "meal-plan" && (
          <MealPlanView
            plans={mealPlans}
            recipes={recipes}
            settings={settings}
            activePartner={activePartner}
            onRefreshPlans={async () => {
              const mp = await api.listMealPlans(weekRange.start, weekRange.end);
              setMealPlans(mp);
            }}
            onExportedGrocery={async (count) => {
              const g = await api.listGrocery();
              setGrocery(g);
              showToast(`식단 재료 ${count}개를 장보기 리스트에 담았습니다!`);
            }}
          />
        )}

        {activeTab === "grocery" && (
          <GroceryView
            items={grocery}
            settings={settings}
            activePartner={activePartner}
            onRefresh={async () => {
              const g = await api.listGrocery();
              setGrocery(g);
            }}
          />
        )}
      </main>

      <BottomNav
        activeTab={activeTab}
        onChangeTab={setActiveTab}
        uncheckedGroceryCount={uncheckedGroceryCount}
      />

      {showAddModal && (
        <AddRecipeModal
          activePartner={activePartner}
          initialUrl={sharedInitial.url}
          initialCaption={sharedInitial.caption}
          autoExtract={sharedInitial.autoExtract}
          autoSave={sharedInitial.autoSave}
          onClose={() => setShowAddModal(false)}
          onSaved={(created) => {
            setRecipes((prev) => [created, ...prev]);
            setShowAddModal(false);
            setSelectedRecipe(created);
            showToast(`"${created.title}" 레시피가 저장되었습니다!`);
          }}
        />
      )}

      {showShareSetup && (
        <ShareSetupModal
          canInstallPwa={installPrompt !== null}
          onInstallPwa={async () => {
            if (!installPrompt) return;
            await installPrompt.prompt();
            await installPrompt.userChoice;
            setInstallPrompt(null);
          }}
          onClose={() => setShowShareSetup(false)}
        />
      )}

      {selectedRecipe && (
        <RecipeDetailModal
          recipe={selectedRecipe}
          settings={settings}
          activePartner={activePartner}
          onClose={() => setSelectedRecipe(null)}
          onToggleWant={handleToggleWant}
          onStartCookMode={(r) => setCookModeRecipe(r)}
          onAddedToGrocery={async (count) => {
            const g = await api.listGrocery();
            setGrocery(g);
            showToast(`재료 ${count}개를 공유 장보기 리스트에 담았습니다!`);
          }}
          onRecipeUpdated={(updated) => {
            setRecipes((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
            setSelectedRecipe(updated);
            showToast("부부 요리 후기를 기록했어요!");
          }}
          onDeleted={(id) => {
            setRecipes((prev) => prev.filter((r) => r.id !== id));
            setSelectedRecipe(null);
            showToast("레시피가 삭제되었습니다.");
          }}
        />
      )}

      {cookModeRecipe && (
        <CookModeModal recipe={cookModeRecipe} onClose={() => setCookModeRecipe(null)} />
      )}

      {showSettings && (
        <SettingsModal
          settings={settings}
          onClose={() => setShowSettings(false)}
          onSaved={(next) => {
            setSettings(next);
            setShowSettings(false);
            showToast("설정이 저장되었습니다.");
          }}
        />
      )}

      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}

export default App;
