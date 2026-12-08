import { BookHeart, Settings, Share2 } from "lucide-react";
import type { CoupleSettings, PartnerId } from "../types";

interface HeaderProps {
  settings: CoupleSettings;
  activePartner: PartnerId;
  onChangePartner: (partner: PartnerId) => void;
  onOpenShareSetup: () => void;
  onOpenSettings: () => void;
}

export function Header({
  settings,
  activePartner,
  onChangePartner,
  onOpenShareSetup,
  onOpenSettings,
}: HeaderProps) {
  const modelLabel =
    settings.gemini_model === "gemini-3.6-flash"
      ? "Gemini 3.6 Flash"
      : settings.gemini_model || "Gemini 4 Hydrogen";

  return (
    <header className="top-header">
      <div className="header-inner">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            <BookHeart size={20} />
          </div>
          <div style={{ minWidth: 0 }}>
            <h1 className="brand-title">{settings.couple_name}</h1>
            <p className="brand-sub">
              인스타 릴스 · {settings.gemini_configured ? `${modelLabel} 연결됨` : "API 키 미설정"}
            </p>
          </div>
        </div>

        <div className="header-actions">
          <div className="partner-switcher" role="group" aria-label="현재 사용자 선택">
            <button
              id="partner-a-switch"
              type="button"
              className={`partner-btn ${activePartner === "partner_a" ? "active" : ""}`}
              onClick={() => onChangePartner("partner_a")}
            >
              <span>{settings.partner_a_emoji}</span>
              <span>{settings.partner_a_name}</span>
            </button>
            <button
              id="partner-b-switch"
              type="button"
              className={`partner-btn ${activePartner === "partner_b" ? "active" : ""}`}
              onClick={() => onChangePartner("partner_b")}
            >
              <span>{settings.partner_b_emoji}</span>
              <span>{settings.partner_b_name}</span>
            </button>
          </div>

          <button
            id="open-share-setup-btn"
            type="button"
            className="icon-btn"
            onClick={onOpenShareSetup}
            aria-label="인스타 바로 공유 설정"
            title="인스타 바로 공유 설정"
          >
            <Share2 size={17} />
          </button>

          <button
            id="open-settings-btn"
            type="button"
            className="icon-btn"
            onClick={onOpenSettings}
            aria-label="부부 설정 열기"
            title="부부 설정"
          >
            <Settings size={18} />
          </button>
        </div>
      </div>
    </header>
  );
}
