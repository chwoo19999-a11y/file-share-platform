from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class ShareLinkCreate(BaseModel):
    """공유 링크 생성 요청"""
    file_id: int = Field(..., description="공유할 파일 ID")
    permission: str = Field("read", description="권한 (read 또는 write)")
    is_public: bool = Field(True, description="공개 여부")
    expires_at: Optional[datetime] = Field(None, description="만료 일시 (없으면 무기한)")

    class Config:
        json_schema_extra = {
            "example": {
                "file_id": 1,
                "permission": "read",
                "is_public": True,
                "expires_at": "2024-12-31T23:59:59"
            }
        }


class ShareLinkUpdate(BaseModel):
    """공유 링크 수정 요청"""
    permission: Optional[str] = Field(None, description="권한 (read 또는 write)")
    is_public: Optional[bool] = Field(None, description="공개 여부")
    expires_at: Optional[datetime] = Field(None, description="만료 일시")
