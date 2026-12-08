import { useCallback, useEffect, useRef, useState } from "react";
import { Plus, Sparkles, Trash2, X } from "lucide-react";
import { api } from "../api/client";
import {
  CATEGORIES,
  INGREDIENT_CATEGORIES,
  type PartnerId,
  type Recipe,
  type RecipeDraft,
} from "../types";

interface AddRecipeModalProps {
  activePartner: PartnerId;
  initialUrl?: string;
  initialCaption?: string;
  autoExtract?: boolean;
  autoSave?: boolean;
  onClose: () => void;
  onSaved: (recipe: Recipe) => void;
}

export function AddRecipeModal({
  activePartner,
  initialUrl = "",
  initialCaption = "",
  autoExtract = false,
  autoSave = false,
  onClose,
  onSaved,
}: AddRecipeModalProps) {
  const [url, setUrl] = useState(initialUrl);
  const [captionText, setCaptionText] = useState(initialCaption);
  const [extracting, setExtracting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [draft, setDraft] = useState<RecipeDraft | null>(null);
  const didAutoRun = useRef(false);

  const runExtract = useCallback(
    async (targetUrl: string, targetCaption: string, saveImmediately = false) => {
      setError("");
      setNote("");
      if (!targetUrl.trim() && !targetCaption.trim()) {
        setError("인스타 릴스 링크나 캡션 내용을 입력해 주세요.");
        return;
      }
      setExtracting(true);
      try {
        const res = await api.extractFromReels({
          url: targetUrl.trim(),
          caption_text: targetCaption.trim(),
          added_by: activePartner,
          save_immediately: saveImmediately,
        });
        if (saveImmediately && res.saved_recipe) {
          onSaved(res.saved_recipe);
          return;
        }
        setDraft(res.draft);
        setNote(res.extraction_note);
      } catch (err) {
        setError(err instanceof Error ? err.message : "추출에 실패했습니다.");
      } finally {
        setExtracting(false);
      }
    },
    [activePartner, onSaved]
  );

  useEffect(() => {
    if (autoExtract && !didAutoRun.current && (initialUrl.trim() || initialCaption.trim())) {
      didAutoRun.current = true;
      void runExtract(initialUrl, initialCaption, autoSave);
    }
  }, [autoExtract, autoSave, initialUrl, initialCaption, runExtract]);

  const handleExtract = () => runExtract(url, captionText, false);

  const handleStartBlank = () => {
    setDraft({
      title: "",
      summary: "",
      category: "한식",
      cook_time_minutes: 15,
      servings: 2,
      difficulty: "쉬움",
      ingredients: [{ name: "", amount: "", unit: "", category: "채소·과일" }],
      steps: [{ step_number: 1, instruction: "", tip: "" }],
      tags: [],
      source_url: url.trim(),
      author_handle: "",
      thumbnail_url: "",
      raw_caption: captionText.trim(),
      added_by: activePartner,
    });
  };

  const handleSave = async () => {
    if (!draft) return;
    if (!draft.title.trim()) {
      setError("요리 이름을 입력해 주세요.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const cleaned: RecipeDraft = {
        ...draft,
        ingredients: draft.ingredients.filter((i) => i.name.trim()),
        steps: draft.steps
          .filter((s) => s.instruction.trim())
          .map((s, idx) => ({ ...s, step_number: idx + 1 })),
        added_by: activePartner,
      };
      const created = await api.createRecipe(cleaned);
      onSaved(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "저장에 실패했습니다.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2 className="modal-title">인스타 릴스 레시피 추가</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="닫기">
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          {error && <div className="error-banner">{error}</div>}
          {note && (
            <div className="info-banner">
              <Sparkles size={16} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{note}</span>
            </div>
          )}

          {!draft ? (
            <>
              <div className="field">
                <label htmlFor="reels-url-input">인스타그램 릴스 링크</label>
                <input
                  id="reels-url-input"
                  className="input"
                  type="url"
                  placeholder="https://www.instagram.com/reel/..."
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                />
              </div>

              <div className="field">
                <label htmlFor="reels-caption-input">
                  릴스 캡션 또는 메모 (선택 · 인스타 차단 시 붙여넣으면 정확도 UP!)
                </label>
                <textarea
                  id="reels-caption-input"
                  className="textarea"
                  rows={6}
                  placeholder={"예)\n초간단 10분 스팸 마요 덮밥!\n재료: 스팸 반 캔, 계란 2개, 양파 1/2개, 간장 2큰술...\n1. 양파를 채 썰어 볶는다..."}
                  value={captionText}
                  onChange={(e) => setCaptionText(e.target.value)}
                />
              </div>

              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <button
                  id="extract-reels-btn"
                  type="button"
                  className="btn btn-primary"
                  style={{ flex: 1 }}
                  onClick={handleExtract}
                  disabled={extracting}
                >
                  <Sparkles size={16} />
                  {extracting ? "Gemini가 레시피 정리 중..." : "Gemini로 레시피 자동 추출"}
                </button>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={handleStartBlank}
                >
                  직접 입력
                </button>
              </div>
            </>
          ) : (
            <>
              <div className="field">
                <label>요리 이름</label>
                <input
                  className="input"
                  value={draft.title}
                  onChange={(e) => setDraft({ ...draft, title: e.target.value })}
                  placeholder="예: 대패삼겹 숙주볶음"
                />
              </div>

              <div className="field">
                <label>한 줄 요약</label>
                <input
                  className="input"
                  value={draft.summary}
                  onChange={(e) => setDraft({ ...draft, summary: e.target.value })}
                  placeholder="퇴근 후 10분 만에 만드는 메뉴"
                />
              </div>

              <div className="form-grid-3">
                <div className="field">
                  <label>카테고리</label>
                  <select
                    className="select"
                    value={draft.category}
                    onChange={(e) => setDraft({ ...draft, category: e.target.value })}
                  >
                    {CATEGORIES.filter((c) => c !== "전체").map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>조리시간 (분)</label>
                  <input
                    className="input"
                    type="number"
                    min={1}
                    value={draft.cook_time_minutes}
                    onChange={(e) =>
                      setDraft({ ...draft, cook_time_minutes: Number(e.target.value) || 15 })
                    }
                  />
                </div>
                <div className="field">
                  <label>기준 인분</label>
                  <input
                    className="input"
                    type="number"
                    min={1}
                    value={draft.servings}
                    onChange={(e) =>
                      setDraft({ ...draft, servings: Number(e.target.value) || 2 })
                    }
                  />
                </div>
              </div>

              <div className="section-card">
                <div className="section-header">
                  <span className="section-title">재료 ({draft.ingredients.length})</span>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() =>
                      setDraft({
                        ...draft,
                        ingredients: [
                          ...draft.ingredients,
                          { name: "", amount: "", unit: "", category: "기타" },
                        ],
                      })
                    }
                  >
                    <Plus size={14} /> 재료 추가
                  </button>
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {draft.ingredients.map((ing, idx) => (
                    <div
                      key={idx}
                      style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr 1.3fr auto", gap: 6 }}
                    >
                      <input
                        className="input"
                        placeholder="재료명"
                        value={ing.name}
                        onChange={(e) => {
                          const next = [...draft.ingredients];
                          next[idx] = { ...ing, name: e.target.value };
                          setDraft({ ...draft, ingredients: next });
                        }}
                      />
                      <input
                        className="input"
                        placeholder="양"
                        value={ing.amount}
                        onChange={(e) => {
                          const next = [...draft.ingredients];
                          next[idx] = { ...ing, amount: e.target.value };
                          setDraft({ ...draft, ingredients: next });
                        }}
                      />
                      <input
                        className="input"
                        placeholder="단위"
                        value={ing.unit}
                        onChange={(e) => {
                          const next = [...draft.ingredients];
                          next[idx] = { ...ing, unit: e.target.value };
                          setDraft({ ...draft, ingredients: next });
                        }}
                      />
                      <select
                        className="select"
                        value={ing.category}
                        onChange={(e) => {
                          const next = [...draft.ingredients];
                          next[idx] = { ...ing, category: e.target.value };
                          setDraft({ ...draft, ingredients: next });
                        }}
                      >
                        {INGREDIENT_CATEGORIES.map((c) => (
                          <option key={c} value={c}>
                            {c}
                          </option>
                        ))}
                      </select>
                      <button
                        type="button"
                        className="btn btn-ghost"
                        onClick={() =>
                          setDraft({
                            ...draft,
                            ingredients: draft.ingredients.filter((_, i) => i !== idx),
                          })
                        }
                        aria-label="재료 삭제"
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  ))}
                </div>
              </div>

              <div className="section-card">
                <div className="section-header">
                  <span className="section-title">조리 순서 ({draft.steps.length})</span>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() =>
                      setDraft({
                        ...draft,
                        steps: [
                          ...draft.steps,
                          { step_number: draft.steps.length + 1, instruction: "", tip: "" },
                        ],
                      })
                    }
                  >
                    <Plus size={14} /> 단계 추가
                  </button>
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  {draft.steps.map((st, idx) => (
                    <div key={idx} style={{ display: "flex", gap: 8, alignItems: "flex-start" }}>
                      <span className="step-num">{idx + 1}</span>
                      <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 6 }}>
                        <textarea
                          className="textarea"
                          style={{ minHeight: 58 }}
                          placeholder="조리 설명"
                          value={st.instruction}
                          onChange={(e) => {
                            const next = [...draft.steps];
                            next[idx] = { ...st, instruction: e.target.value };
                            setDraft({ ...draft, steps: next });
                          }}
                        />
                        <input
                          className="input"
                          placeholder="꿀팁 (선택)"
                          value={st.tip}
                          onChange={(e) => {
                            const next = [...draft.steps];
                            next[idx] = { ...st, tip: e.target.value };
                            setDraft({ ...draft, steps: next });
                          }}
                        />
                      </div>
                      <button
                        type="button"
                        className="btn btn-ghost"
                        onClick={() =>
                          setDraft({
                            ...draft,
                            steps: draft.steps.filter((_, i) => i !== idx),
                          })
                        }
                        aria-label="단계 삭제"
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>

        <div className="modal-footer">
          {draft && (
            <button
              type="button"
              className="btn btn-ghost"
              style={{ marginRight: "auto" }}
              onClick={() => setDraft(null)}
            >
              다시 추출하기
            </button>
          )}
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            취소
          </button>
          {draft && (
            <button
              id="save-recipe-btn"
              type="button"
              className="btn btn-primary"
              onClick={handleSave}
              disabled={saving}
            >
              {saving ? "저장 중..." : "우리 집 레시피북에 저장"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
