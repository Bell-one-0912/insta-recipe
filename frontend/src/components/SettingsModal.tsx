import { useState } from "react";
import { X } from "lucide-react";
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
  const [passcode, setPasscode] = useState(getStoredPasscode());
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      setStoredPasscode(passcode.trim());
      const updated = await api.updateCoupleSettings({
        couple_name: coupleName.trim() || "우리 집 레시피북",
        partner_a_name: partnerAName.trim() || "남편",
        partner_a_emoji: partnerAEmoji.trim() || "🧑‍🍳",
        partner_b_name: partnerBName.trim() || "아내",
        partner_b_emoji: partnerBEmoji.trim() || "👩‍🍳",
      });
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
