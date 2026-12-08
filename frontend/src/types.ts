export type PartnerId = "partner_a" | "partner_b";
export type CookedBy = "partner_a" | "partner_b" | "both";
export type MealSlot = "brunch" | "lunch" | "dinner";

export interface IngredientItem {
  name: string;
  amount: string;
  unit: string;
  category: string;
}

export interface StepItem {
  step_number: number;
  instruction: string;
  tip: string;
}

export interface CookLog {
  id: number;
  recipe_id: number;
  cooked_by: CookedBy;
  rating: number;
  memo: string;
  cooked_at: string;
}

export interface Recipe {
  id: number;
  title: string;
  summary: string;
  category: string;
  cook_time_minutes: number;
  servings: number;
  difficulty: string;
  ingredients: IngredientItem[];
  steps: StepItem[];
  tags: string[];
  source_url: string;
  author_handle: string;
  thumbnail_url: string;
  raw_caption: string;
  added_by: PartnerId;
  want_by_a: boolean;
  want_by_b: boolean;
  is_favorite: boolean;
  created_at: string;
  updated_at: string;
  cook_logs: CookLog[];
  cook_count: number;
  avg_rating: number | null;
}

export interface RecipeDraft {
  title: string;
  summary: string;
  category: string;
  cook_time_minutes: number;
  servings: number;
  difficulty: string;
  ingredients: IngredientItem[];
  steps: StepItem[];
  tags: string[];
  source_url: string;
  author_handle: string;
  thumbnail_url: string;
  raw_caption: string;
  added_by: PartnerId;
}

export interface ReelsExtractResponse {
  draft: RecipeDraft;
  used_ai: boolean;
  model_used?: string;
  extraction_note: string;
  saved_recipe: Recipe | null;
}

export interface GroceryItem {
  id: number;
  name: string;
  amount: string;
  category: string;
  checked: boolean;
  added_by: PartnerId;
  recipe_id: number | null;
  recipe_title: string;
  created_at: string;
}

export interface MealPlan {
  id: number;
  plan_date: string;
  meal_slot: MealSlot;
  recipe_id: number | null;
  recipe_title: string;
  recipe_thumbnail: string;
  custom_title: string;
  assigned_by: PartnerId;
  note: string;
  created_at: string;
}

export interface CoupleSettings {
  couple_name: string;
  partner_a_name: string;
  partner_a_emoji: string;
  partner_b_name: string;
  partner_b_emoji: string;
  passcode_required: boolean;
  gemini_configured: boolean;
  gemini_key_masked?: string;
  gemini_model?: string;
}

export const CATEGORIES = [
  "전체",
  "한식",
  "양식",
  "일식",
  "중식",
  "분식·야식",
  "반찬",
  "디저트",
  "기타",
] as const;

export const INGREDIENT_CATEGORIES = [
  "채소·과일",
  "육류·해산물",
  "양념·소스",
  "유제품·달걀",
  "면·곡류",
  "기타",
] as const;
