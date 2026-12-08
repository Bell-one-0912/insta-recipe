import type {
  CookedBy,
  CookLog,
  CoupleSettings,
  GroceryItem,
  MealPlan,
  MealSlot,
  PartnerId,
  Recipe,
  RecipeDraft,
  ReelsExtractResponse,
} from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";
const PASSCODE_STORAGE_KEY = "insta_recipe_passcode";

export function getStoredPasscode(): string {
  return localStorage.getItem(PASSCODE_STORAGE_KEY) || "";
}

export function setStoredPasscode(code: string): void {
  if (code) {
    localStorage.setItem(PASSCODE_STORAGE_KEY, code);
  } else {
    localStorage.removeItem(PASSCODE_STORAGE_KEY);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(init?.headers as Record<string, string> | undefined),
  };
  const passcode = getStoredPasscode();
  if (passcode) {
    headers["X-Couple-Passcode"] = passcode;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    let detail = `요청 실패 (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) detail = String(err.detail);
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  getCoupleSettings: () => request<CoupleSettings>("/api/couple/settings"),

  updateCoupleSettings: (payload: Partial<CoupleSettings> & { gemini_api_key?: string }) =>
    request<CoupleSettings>("/api/couple/settings", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  verifyPasscode: (passcode: string) =>
    request<{ ok: boolean }>("/api/couple/verify-passcode", {
      method: "POST",
      body: JSON.stringify({ passcode }),
    }),

  listRecipes: (params?: {
    q?: string;
    category?: string;
    want?: string;
    favorite_only?: boolean;
  }) => {
    const sp = new URLSearchParams();
    if (params?.q) sp.set("q", params.q);
    if (params?.category && params.category !== "전체") sp.set("category", params.category);
    if (params?.want && params.want !== "all") sp.set("want", params.want);
    if (params?.favorite_only) sp.set("favorite_only", "true");
    const qs = sp.toString();
    return request<Recipe[]>(`/api/recipes${qs ? `?${qs}` : ""}`);
  },

  pickRandomRecipe: (bothWantOnly = false) =>
    request<Recipe>(`/api/recipes/random?both_want_only=${bothWantOnly}`),

  extractFromReels: (payload: {
    url: string;
    caption_text: string;
    added_by: PartnerId;
    save_immediately?: boolean;
  }) =>
    request<ReelsExtractResponse>("/api/recipes/extract", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createRecipe: (payload: RecipeDraft) =>
    request<Recipe>("/api/recipes", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  deleteRecipe: (id: number) =>
    request<void>(`/api/recipes/${id}`, { method: "DELETE" }),

  toggleWant: (id: number, partner: PartnerId) =>
    request<Recipe>(`/api/recipes/${id}/want`, {
      method: "POST",
      body: JSON.stringify({ partner }),
    }),

  toggleFavorite: (id: number) =>
    request<Recipe>(`/api/recipes/${id}/favorite`, { method: "POST" }),

  addCookLog: (
    recipeId: number,
    payload: { cooked_by: CookedBy; rating: number; memo: string }
  ) =>
    request<CookLog>(`/api/recipes/${recipeId}/cook-logs`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listGrocery: () => request<GroceryItem[]>("/api/grocery"),

  addGroceryItem: (payload: {
    name: string;
    amount: string;
    category: string;
    added_by: PartnerId;
  }) =>
    request<GroceryItem>("/api/grocery", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  addGroceryFromRecipe: (payload: {
    recipe_id: number;
    servings_scale: number;
    added_by: PartnerId;
  }) =>
    request<GroceryItem[]>("/api/grocery/from-recipe", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateGroceryItem: (id: number, payload: Partial<GroceryItem>) =>
    request<GroceryItem>(`/api/grocery/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteGroceryItem: (id: number) =>
    request<void>(`/api/grocery/${id}`, { method: "DELETE" }),

  clearCheckedGrocery: () =>
    request<{ deleted: number }>("/api/grocery/checked", { method: "DELETE" }),

  listMealPlans: (startDate: string, endDate: string) =>
    request<MealPlan[]>(
      `/api/meal-plans?start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`
    ),

  createMealPlan: (payload: {
    plan_date: string;
    meal_slot: MealSlot;
    recipe_id: number | null;
    custom_title: string;
    assigned_by: PartnerId;
    note: string;
  }) =>
    request<MealPlan>("/api/meal-plans", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  deleteMealPlan: (id: number) =>
    request<void>(`/api/meal-plans/${id}`, { method: "DELETE" }),

  exportMealPlanToGrocery: (startDate: string, endDate: string, addedBy: PartnerId) =>
    request<{ added_count: number }>(
      `/api/meal-plans/export-grocery?start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}&added_by=${addedBy}`,
      { method: "POST" }
    ),
};
