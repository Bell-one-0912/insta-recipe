from fastapi import Header, HTTPException, status

from app.config import get_settings


def verify_passcode_header(x_couple_passcode: str | None = Header(default=None)) -> None:
    settings = get_settings()
    expected = settings.couple_passcode.strip()
    if not expected:
        return
    if (x_couple_passcode or "").strip() != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="부부 공유 패스코드가 올바르지 않습니다.",
        )
