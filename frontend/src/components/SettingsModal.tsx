import { useState } from "react";
import { ExternalLink, KeyRound, X } from "lucide-react";
import { api, getStoredPasscode, setStoredPasscode } from "../api/client";
import type { CoupleSettings } from "../types";

interface SettingsModalProps {
  settings: CoupleSettings;
  onClose: () => void;
  onSaved: (next: CoupleSettings) => void;
}

export function SettingsModal({ settings, onClose, onSaved }: SettingsModalProps) {
  const [coupleName, setCoupleName] = useState(settings.couple_name);
  const [partnerAName, setPartnerAName] = useState(settings.partner_a_name);
  const [partnerAEmoji, setPartnerAEmoji] = useState(settings.partner_a_emoji);
  const [partnerBName, setPartnerBName] = useState(settings.partner_b_name);
  const [partnerBEmoji, setPartnerBEmoji] = useState(settings.partner_b_emoji);
  const [geminiApiKey, setGeminiApiKey] = useState("");
  const [geminiModel, setGeminiModel] = useState(settings.gemini_model || "gemini-4-hydrogen");
  const [passcode, setPasscode] = useState(getStoredPasscode());
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      setStoredPasscode(passcode.trim());
      const payload: Partial<CoupleSettings> & { gemini_api_key?: string } = {
        couple_name: coupleName.trim() || "우리 집 레시피북",
        partner_a_name: partnerAName.trim() || "남편",
        partner_a_emoji: partnerAEmoji.trim() || "🧑‍🍳",
        partner_b_name: partnerBName.trim() || "아내",
        partner_b_emoji: partnerBEmoji.trim() || "👩‍🍳",
        gemini_model: geminiModel,
      };
      if (geminiApiKey.trim()) {
        payload.gemini_api_key = geminiApiKey.trim();
      }
      const updated = await api.updateCoupleSettings(payload);
      onSaved(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "설정을 저장하지 못했습니다.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" style={{ maxWidth: 480 }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2 className="modal-title">부부 레시피북 설정</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="닫기">
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSave}>
          <div className="modal-body">
            {error && <div className="error-banner">{error}</div>}

            <div className="section-card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <label
                  htmlFor="gemini-api-key-input"
                  style={{ display: "inline-flex", alignItems: "center", gap: 6, fontWeight: 700, fontSize: "0.9rem" }}
                >
                  <KeyRound size={16} /> Gemini API 키
                </label>
                <a
                  href="https://aistudio.google.com/apikey"
                  target="_blank"
                  rel="noreferrer"
                  style={{
                    fontSize: "0.78rem",
                    color: "var(--accent)",
                    display: "inline-flex",
                    alignItems: "center",
                    gap: 3,
                    textDecoration: "none",
                    fontWeight: 600,
                  }}
                >
                  무료 키 발급 <ExternalLink size={12} />
                </a>
              </div>
              <input
                id="gemini-api-key-input"
                className="input"
                type="password"
                value={geminiApiKey}
                onChange={(e) => setGeminiApiKey(e.target.value)}
                placeholder={
                  settings.gemini_configured
                    ? `연결됨 (${settings.gemini_key_masked || "설정됨"}) · 변경 시 새 키 입력`
                    : "AIza... 로 시작하는 키를 붙여넣으세요"
                }
              />

              <div className="field">
                <label htmlFor="gemini-model-select" style={{ fontSize: "0.8rem" }}>
                  AI 모델 선택
                </label>
                <select
                  id="gemini-model-select"
                  className="select"
                  value={geminiModel}
                  onChange={(e) => setGeminiModel(e.target.value)}
                >
                  <option value="gemini-4-hydrogen">Gemini 4 Hydrogen (권장 · 무료 티어 최신)</option>
                  <option value="gemini-3.6-flash">Gemini 3.6 Flash (고속 백업 모델)</option>
                </select>
              </div>

              <span style={{ fontSize: "0.76rem", color: "var(--text-muted)" }}>
                키를 저장하면 .env 파일 편집 없이 바로 Gemini AI 레시피 추출이 켜집니다.
              </span>
            </div>

            <div className="field">
              <label>레시피북 이름</label>
              <input
                className="input"
                value={coupleName}
                onChange={(e) => setCoupleName(e.target.value)}
              />
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "80px 1fr", gap: 8 }}>
              <div className="field">
                <label>이모지 A</label>
                <input
                  className="input"
                  value={partnerAEmoji}
                  onChange={(e) => setPartnerAEmoji(e.target.value)}
                />
              </div>
              <div className="field">
                <label>파트너 A 애칭</label>
                <input
                  className="input"
                  value={partnerAName}
                  onChange={(e) => setPartnerAName(e.target.value)}
                />
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "80px 1fr", gap: 8 }}>
              <div className="field">
                <label>이모지 B</label>
                <input
                  className="input"
                  value={partnerBEmoji}
                  onChange={(e) => setPartnerBEmoji(e.target.value)}
                />
              </div>
              <div className="field">
                <label>파트너 B 애칭</label>
                <input
                  className="input"
                  value={partnerBName}
                  onChange={(e) => setPartnerBName(e.target.value)}
                />
              </div>
            </div>

            {settings.passcode_required && (
              <div className="field">
                <label>부부 공유 패스코드</label>
                <input
                  className="input"
                  type="password"
                  value={passcode}
                  onChange={(e) => setPasscode(e.target.value)}
                  placeholder="서버에 설정된 패스코드 입력"
                />
              </div>
            )}
          </div>

          <div className="modal-footer">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              취소
            </button>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? "저장 중..." : "저장"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
