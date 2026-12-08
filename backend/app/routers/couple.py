from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import CoupleSettings
from app.routers.auth import verify_passcode_header
from app.schemas import CoupleSettingsRead, CoupleSettingsUpdate, PasscodeVerifyRequest

router = APIRouter(prefix="/api/couple", tags=["couple"])


def get_or_create_settings(db: Session) -> CoupleSettings:
    row = db.get(CoupleSettings, 1)
    if not row:
        row = CoupleSettings(id=1)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def _mask_key(key: str) -> str:
    clean = key.strip()
    if not clean:
        return ""
    if len(clean) <= 8:
        return "••••"
    return f"{clean[:4]}••••{clean[-4:]}"


def _serialize_settings(row: CoupleSettings) -> CoupleSettingsRead:
    app_settings = get_settings()
    effective_key = (row.gemini_api_key or "").strip() or app_settings.gemini_api_key.strip()
    effective_model = (row.gemini_model or "").strip() or app_settings.gemini_model.strip() or "gemini-4-hydrogen"
    return CoupleSettingsRead(
        couple_name=row.couple_name,
        partner_a_name=row.partner_a_name,
        partner_a_emoji=row.partner_a_emoji,
        partner_b_name=row.partner_b_name,
        partner_b_emoji=row.partner_b_emoji,
        passcode_required=bool(app_settings.couple_passcode.strip()),
        gemini_configured=bool(effective_key),
        gemini_key_masked=_mask_key(effective_key),
        gemini_model=effective_model,
    )


@router.get("/settings", response_model=CoupleSettingsRead)
def read_couple_settings(db: Session = Depends(get_db)):
    row = get_or_create_settings(db)
    return _serialize_settings(row)


@router.patch(
    "/settings",
    response_model=CoupleSettingsRead,
    dependencies=[Depends(verify_passcode_header)],
)
def update_couple_settings(payload: CoupleSettingsUpdate, db: Session = Depends(get_db)):
    row = get_or_create_settings(db)
    updates = payload.model_dump(exclude_unset=True)
    if "gemini_api_key" in updates and updates["gemini_api_key"] is not None:
        updates["gemini_api_key"] = updates["gemini_api_key"].strip()
    if "gemini_model" in updates and updates["gemini_model"] is not None:
        updates["gemini_model"] = updates["gemini_model"].strip() or "gemini-4-hydrogen"
    for field, value in updates.items():
        setattr(row, field, value)
    db.commit()
    db.refresh(row)
    return _serialize_settings(row)


@router.post("/verify-passcode")
def verify_passcode(payload: PasscodeVerifyRequest):
    expected = get_settings().couple_passcode.strip()
    if not expected:
        return {"ok": True}
    if payload.passcode.strip() != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="패스코드가 일치하지 않습니다.",
        )
    return {"ok": True}
