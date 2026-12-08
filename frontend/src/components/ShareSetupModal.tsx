import { useState } from "react";
import { Check, Copy, Download, Share2, Smartphone, X } from "lucide-react";

interface ShareSetupModalProps {
  canInstallPwa: boolean;
  onInstallPwa: () => Promise<void>;
  onClose: () => void;
}

export function ShareSetupModal({
  canInstallPwa,
  onInstallPwa,
  onClose,
}: ShareSetupModalProps) {
  const [copiedMode, setCopiedMode] = useState<"review" | "autosave" | null>(null);
  const origin = window.location.origin;
  const reviewUrlTemplate = `${origin}/?auto=1&shared_text=`;
  const autoSaveUrlTemplate = `${origin}/?auto=1&auto_save=1&shared_text=`;

  const copyText = async (text: string, mode: "review" | "autosave") => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedMode(mode);
      window.setTimeout(() => setCopiedMode(null), 2200);
    } catch {
      // ignore clipboard errors
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-panel" style={{ maxWidth: 540 }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2 className="modal-title" style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <Share2 size={19} /> 인스타 릴스 바로 공유 설정
          </h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="닫기">
            <X size={18} />
          </button>
        </div>

        <div className="modal-body">
          <p style={{ fontSize: "0.88rem", color: "var(--text-muted)" }}>
            링크를 복사·붙여넣기 할 필요 없이, 인스타그램 앱의 <strong>공유하기(종이비행기 → 공유)</strong>{" "}
            버튼 한 번으로 레시피북에 바로 보내고 자동 정리까지 실행할 수 있습니다.
          </p>

          {/* Android / Galaxy */}
          <div className="section-card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
              <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <Smartphone size={16} /> 갤럭시 / Android (가장 쉬움)
              </strong>
              {canInstallPwa && (
                <button type="button" className="btn btn-primary btn-sm" onClick={onInstallPwa}>
                  <Download size={14} /> 앱 설치하기
                </button>
              )}
            </div>
            <ol style={{ paddingLeft: 18, fontSize: "0.86rem", display: "flex", flexDirection: "column", gap: 5 }}>
              <li>
                크롬(Chrome)에서 이 페이지를 <strong>홈 화면에 추가 / 앱 설치</strong>합니다.
              </li>
              <li>
                인스타그램 릴스에서 <strong>공유(종이비행기) → 공유 대상(외부 공유)</strong>을 누릅니다.
              </li>
              <li>
                목록에서 <strong>레시피북</strong>을 선택하면 앱이 열리며 <strong>자동으로 AI 추출</strong>이 시작됩니다!
              </li>
            </ol>
          </div>

          {/* iPhone / iOS */}
          <div className="section-card" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <strong style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
              <Smartphone size={16} /> 아이폰 / iOS (단축어 30초 등록)
            </strong>
            <p style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
              아이폰은 애플 정책상 웹앱이 공유 시트에 직접 뜨지 않으므로, 기본 <strong>단축어(Shortcuts)</strong>{" "}
              앱에 아래 3단계만 한 번 등록하면 인스타 공유 시트에 바로 뜹니다.
            </p>
            <ol style={{ paddingLeft: 18, fontSize: "0.85rem", display: "flex", flexDirection: "column", gap: 6 }}>
              <li>
                아이폰 <strong>단축어</strong> 앱 → 우측 상단 <strong>+</strong> → 이름: <code>레시피북 저장</code>
              </li>
              <li>
                하단 ⓘ(정보) → <strong>공유 시트에서 보기</strong> 켜기 (입력: URL 및 텍스트)
              </li>
              <li>
                동작 추가: <strong>URL 인코딩</strong>(단축어 입력) → <strong>URL 열기</strong>에 아래 주소 뒤에{" "}
                <code>[URL 인코딩된 텍스트]</code> 붙이기
              </li>
            </ol>

            <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 4 }}>
              <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                <input className="input" readOnly value={reviewUrlTemplate} style={{ fontSize: "0.8rem" }} />
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  style={{ whiteSpace: "nowrap" }}
                  onClick={() => copyText(reviewUrlTemplate, "review")}
                >
                  {copiedMode === "review" ? <Check size={14} /> : <Copy size={14} />}
                  {copiedMode === "review" ? "복사됨" : "확인 후 저장"}
                </button>
              </div>
              <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                <input className="input" readOnly value={autoSaveUrlTemplate} style={{ fontSize: "0.8rem" }} />
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  style={{ whiteSpace: "nowrap" }}
                  onClick={() => copyText(autoSaveUrlTemplate, "autosave")}
                >
                  {copiedMode === "autosave" ? <Check size={14} /> : <Copy size={14} />}
                  {copiedMode === "autosave" ? "복사됨" : "즉시 자동저장"}
                </button>
              </div>
            </div>
          </div>
        </div>

        <div className="modal-footer">
          <button type="button" className="btn btn-primary" onClick={onClose}>
            확인
          </button>
        </div>
      </div>
    </div>
  );
}
