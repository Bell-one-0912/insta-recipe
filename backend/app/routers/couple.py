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


@router.get("/settings", response_model=CoupleSettingsRead)
def read_couple_settings(db: Session = Depends(get_db)):
    row = get_or_create_settings(db)
    app_settings = get_settings()
    return CoupleSettingsRead(
        couple_name=row.couple_name,
        partner_a_name=row.partner_a_name,
        partner_a_emoji=row.partner_a_emoji,
        partner_b_name=row.partner_b_name,
        partner_b_emoji=row.partner_b_emoji,
        passcode_required=bool(app_settings.couple_passcode.strip()),
        gemini_configured=bool(app_settings.gemini_api_key.strip()),
    )


@router.patch(
    "/settings",
    response_model=CoupleSettingsRead,
    dependencies=[Depends(verify_passcode_header)],
)
def update_couple_settings(payload: CoupleSettingsUpdate, db: Session = Depends(get_db)):
    row = get_or_create_settings(db)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, field, value)
    db.commit()
    db.refresh(row)
    app_settings = get_settings()
    return CoupleSettingsRead(
        couple_name=row.couple_name,
        partner_a_name=row.partner_a_name,
        partner_a_emoji=row.partner_a_emoji,
        partner_b_name=row.partner_b_name,
        partner_b_emoji=row.partner_b_emoji,
        passcode_required=bool(app_settings.couple_passcode.strip()),
        gemini_configured=bool(app_settings.gemini_api_key.strip()),
    )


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
