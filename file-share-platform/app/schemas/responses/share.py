from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional


class ShareLinkResponse(BaseModel):
    """공유 링크 응답"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    file_id: int
    share_token: str
    permission: str
    is_public: bool
    expires_at: Optional[datetime] = None
    created_at: datetime


class ShareLinkWithUrl(BaseModel):
    """URL이 포함된 공유 링크 응답"""
    id: int
    file_id: int
    share_token: str
    share_url: str
    permission: str
    is_public: bool
    expires_at: Optional[datetime] = None
    created_at: datetime


class SharedFileInfo(BaseModel):
    """공유된 파일 정보"""
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    file_size: int
    mime_type: str
    created_at: datetime
    permission: str  # 현재 공유 링크의 권한
