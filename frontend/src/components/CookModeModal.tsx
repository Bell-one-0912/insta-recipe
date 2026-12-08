import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw, Timer, X } from "lucide-react";
import type { Recipe } from "../types";

interface CookModeModalProps {
  recipe: Recipe;
  onClose: () => void;
}

export function CookModeModal({ recipe, onClose }: CookModeModalProps) {
  const [stepIdx, setStepIdx] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [timerRunning, setTimerRunning] = useState(false);
  const [wakeLocked, setWakeLocked] = useState(false);

  const steps = recipe.steps.length
    ? recipe.steps
    : [{ step_number: 1, instruction: "등록된 조리 순서가 없습니다.", tip: "" }];
  const current = steps[stepIdx];

  // Keep phone screen awake during Cook Mode if supported
  useEffect(() => {
    let sentinel: { release: () => Promise<void> } | null = null;
    const nav = navigator as Navigator & {
      wakeLock?: { request: (type: "screen") => Promise<{ release: () => Promise<void> }> };
    };
    if (nav.wakeLock) {
      nav.wakeLock
        .request("screen")
        .then((s) => {
          sentinel = s;
          setWakeLocked(true);
        })
        .catch(() => setWakeLocked(false));
    }
    return () => {
      sentinel?.release().catch(() => {});
    };
  }, []);

  useEffect(() => {
    if (!timerRunning || secondsLeft <= 0) return;
    const id = window.setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          setTimerRunning(false);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(id);
  }, [timerRunning, secondsLeft]);

  const startPreset = (mins: number) => {
    setSecondsLeft(mins * 60);
    setTimerRunning(true);
  };

  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const ss = String(secondsLeft % 60).padStart(2, "0");

  return (
    <div className="cook-mode-overlay" role="dialog" aria-modal="true" aria-label="요리 모드">
      <div className="cook-mode-top">
        <div>
          <strong style={{ fontSize: "1rem" }}>{recipe.title}</strong>
          <div style={{ fontSize: "0.78rem", color: "#b5aca0" }}>
            {wakeLocked ? "화면 꺼짐 방지 켜짐" : "요리 모드"} · {stepIdx + 1} / {steps.length} 단계
          </div>
        </div>
        <button
          type="button"
          className="icon-btn"
          style={{ background: "rgba(255,255,255,0.12)", color: "#fff", border: "none" }}
          onClick={onClose}
          aria-label="요리 모드 종료"
        >
          <X size={20} />
        </button>
      </div>

      <div className="cook-mode-content">
        <div className="cook-step-badge">STEP {current.step_number}</div>
        <p className="cook-step-text">{current.instruction}</p>
        {current.tip && <div className="cook-step-tip">💡 {current.tip}</div>}

        <div className="cook-timer-bar">
          <Timer size={18} />
          <strong style={{ fontSize: "1.15rem", fontVariantNumeric: "tabular-nums", minWidth: 64 }}>
            {mm}:{ss}
          </strong>
          {[1, 3, 5, 10].map((m) => (
            <button
              key={m}
              type="button"
              className="btn btn-sm"
              style={{ background: "rgba(255,255,255,0.14)", color: "#fff" }}
              onClick={() => startPreset(m)}
            >
              +{m}분
            </button>
          ))}
          {secondsLeft > 0 && (
            <>
              <button
                type="button"
                className="btn btn-sm btn-primary"
                onClick={() => setTimerRunning((r) => !r)}
              >
                {timerRunning ? <Pause size={14} /> : <Play size={14} />}
              </button>
              <button
                type="button"
                className="btn btn-sm"
                style={{ background: "rgba(255,255,255,0.14)", color: "#fff" }}
                onClick={() => {
                  setTimerRunning(false);
                  setSecondsLeft(0);
                }}
              >
                <RotateCcw size={14} />
              </button>
            </>
          )}
        </div>
      </div>

      <div className="cook-mode-bottom">
        <button
          type="button"
          className="btn"
          style={{ background: "rgba(255,255,255,0.12)", color: "#fff", flex: 1 }}
          disabled={stepIdx === 0}
          onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
        >
          <ChevronLeft size={18} /> 이전 단계
        </button>
        {stepIdx < steps.length - 1 ? (
          <button
            type="button"
            className="btn btn-primary"
            style={{ flex: 1 }}
            onClick={() => setStepIdx((i) => Math.min(steps.length - 1, i + 1))}
          >
            다음 단계 <ChevronRight size={18} />
          </button>
        ) : (
          <button type="button" className="btn btn-sage" style={{ flex: 1 }} onClick={onClose}>
            요리 완료!
          </button>
        )}
      </div>
    </div>
  );
}
