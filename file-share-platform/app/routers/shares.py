from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.services.share import ShareService
from app.schemas.requests.share import ShareLinkCreate, ShareLinkUpdate
from app.schemas.responses.share import (
    ShareLinkResponse,
    ShareLinkWithUrl,
    SharedFileInfo
)
from app.schemas.responses.file import MessageResponse
import os


router = APIRouter(prefix="/shares", tags=["Shares"])


def build_share_url(request: Request, token: str) -> str:
    """공유 URL 생성"""
    base_url = str(request.base_url).rstrip('/')
    return f"{base_url}/api/v1/shares/public/{token}"


@router.post("/", response_model=ShareLinkWithUrl, status_code=status.HTTP_201_CREATED)
async def create_share_link(
    share_data: ShareLinkCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    파일 공유 링크 생성

    - **file_id**: 공유할 파일 ID
    - **permission**: 권한 (read 또는 write)
    - **is_public**: 공개 여부
    - **expires_at**: 만료 일시 (선택사항)
    """
    share_link = await ShareService.create_share_link(
        db,
        share_data.file_id,
        current_user,
        share_data.permission,
        share_data.is_public,
        share_data.expires_at
    )

    # URL 포함하여 반환
    return {
        "id": share_link.id,
        "file_id": share_link.file_id,
        "share_token": share_link.share_token,
        "share_url": build_share_url(request, share_link.share_token),
        "permission": share_link.permission,
        "is_public": share_link.is_public,
        "expires_at": share_link.expires_at,
        "created_at": share_link.created_at
    }


@router.get("/", response_model=List[ShareLinkWithUrl])
async def list_share_links(
    request: Request,
    file_id: Optional[int] = Query(None, description="특정 파일의 공유 링크만 조회"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    사용자의 공유 링크 목록 조회

    - **file_id**: 선택적으로 특정 파일의 공유 링크만 조회
    """
    share_links = await ShareService.list_share_links(db, current_user.id, file_id)

    # URL 포함하여 반환
    return [
        {
            "id": link.id,
            "file_id": link.file_id,
            "share_token": link.share_token,
            "share_url": build_share_url(request, link.share_token),
            "permission": link.permission,
            "is_public": link.is_public,
            "expires_at": link.expires_at,
            "created_at": link.created_at
        }
        for link in share_links
    ]


@router.get("/{share_id}", response_model=ShareLinkWithUrl)
async def get_share_link(
    share_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """공유 링크 정보 조회"""
    share_link = await ShareService.get_share_link(db, share_id, current_user.id)

    if not share_link:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="공유 링크를 찾을 수 없습니다"
        )

    return {
        "id": share_link.id,
        "file_id": share_link.file_id,
        "share_token": share_link.share_token,
        "share_url": build_share_url(request, share_link.share_token),
        "permission": share_link.permission,
        "is_public": share_link.is_public,
        "expires_at": share_link.expires_at,
        "created_at": share_link.created_at
    }


@router.patch("/{share_id}", response_model=ShareLinkWithUrl)
async def update_share_link(
    share_id: int,
    share_update: ShareLinkUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    공유 링크 수정

    - **permission**: 권한 변경
    - **is_public**: 공개 여부 변경
    - **expires_at**: 만료 시간 변경
    """
    updated_link = await ShareService.update_share_link(
        db,
        share_id,
        current_user.id,
        share_update.permission,
        share_update.is_public,
        share_update.expires_at
    )

    if not updated_link:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="공유 링크를 찾을 수 없습니다"
        )

    return {
        "id": updated_link.id,
        "file_id": updated_link.file_id,
        "share_token": updated_link.share_token,
        "share_url": build_share_url(request, updated_link.share_token),
        "permission": updated_link.permission,
        "is_public": updated_link.is_public,
        "expires_at": updated_link.expires_at,
        "created_at": updated_link.created_at
    }


@router.delete("/{share_id}", response_model=MessageResponse)
async def delete_share_link(
    share_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """공유 링크 삭제"""
    success = await ShareService.delete_share_link(db, share_id, current_user.id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="공유 링크를 찾을 수 없습니다"
        )

    return {"message": "공유 링크가 삭제되었습니다"}


@router.delete("/file/{file_id}/revoke-all", response_model=MessageResponse)
async def revoke_all_file_shares(
    file_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """파일의 모든 공유 링크 삭제"""
    count = await ShareService.revoke_all_file_shares(db, file_id, current_user.id)

    return {"message": f"{count}개의 공유 링크가 삭제되었습니다"}


# ===== 공개 접근 엔드포인트 (인증 불필요) =====

@router.get("/public/{token}/info", response_model=SharedFileInfo)
async def get_shared_file_info(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """
    공유 링크로 파일 정보 조회 (인증 불필요)

    - **token**: 공유 토큰
    """
    file, share_link = await ShareService.get_file_by_share_token(db, token)

    return {
        "id": file.id,
        "original_filename": file.original_filename,
        "file_size": file.file_size,
        "mime_type": file.mime_type,
        "created_at": file.created_at,
        "permission": share_link.permission
    }


@router.get("/public/{token}/download")
async def download_shared_file(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """
    공유 링크로 파일 다운로드 (인증 불필요)

    - **token**: 공유 토큰
    """
    file, share_link = await ShareService.get_file_by_share_token(db, token)

    # 파일 경로 확인
    if not os.path.exists(file.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="파일을 디스크에서 찾을 수 없습니다"
        )

    return FileResponse(
        path=file.file_path,
        filename=file.original_filename,
        media_type=file.mime_type
    )
