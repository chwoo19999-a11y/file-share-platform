import secrets
from typing import Optional, List
from datetime import datetime
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.file import File, SharedLink
from app.models.user import User


class ShareService:
    """공유 링크 관리 서비스"""

    @staticmethod
    def generate_share_token() -> str:
        """공유 토큰 생성 (안전한 랜덤 문자열)"""
        return secrets.token_urlsafe(32)

    @staticmethod
    async def create_share_link(
        db: AsyncSession,
        file_id: int,
        user: User,
        permission: str = "read",
        is_public: bool = True,
        expires_at: Optional[datetime] = None
    ) -> SharedLink:
        """공유 링크 생성"""

        # 파일 존재 및 소유권 확인
        result = await db.execute(
            select(File).where(
                and_(
                    File.id == file_id,
                    File.owner_id == user.id,
                    File.is_deleted == False
                )
            )
        )
        file = result.scalar_one_or_none()

        if not file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="파일을 찾을 수 없거나 접근 권한이 없습니다"
            )

        # 권한 검증
        if permission not in ["read", "write"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="권한은 'read' 또는 'write'만 가능합니다"
            )

        # 만료 시간 검증
        if expires_at and expires_at <= datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="만료 시간은 현재 시간보다 이후여야 합니다"
            )

        # 공유 링크 생성
        share_link = SharedLink(
            file_id=file_id,
            share_token=ShareService.generate_share_token(),
            permission=permission,
            is_public=is_public,
            expires_at=expires_at
        )

        db.add(share_link)
        await db.commit()
        await db.refresh(share_link)

        return share_link

    @staticmethod
    async def get_share_link(
        db: AsyncSession,
        share_id: int,
        user_id: int
    ) -> Optional[SharedLink]:
        """공유 링크 조회 (소유자만)"""
        result = await db.execute(
            select(SharedLink)
            .join(File, SharedLink.file_id == File.id)
            .where(
                and_(
                    SharedLink.id == share_id,
                    File.owner_id == user_id
                )
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_share_link_by_token(
        db: AsyncSession,
        token: str
    ) -> Optional[SharedLink]:
        """토큰으로 공유 링크 조회 (공개 접근)"""
        result = await db.execute(
            select(SharedLink).where(SharedLink.share_token == token)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def validate_share_link(share_link: SharedLink) -> bool:
        """공유 링크 유효성 검증"""

        # 공개 여부 확인
        if not share_link.is_public:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="이 공유 링크는 비공개입니다"
            )

        # 만료 시간 확인
        if share_link.expires_at and share_link.expires_at <= datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="이 공유 링크는 만료되었습니다"
            )

        return True

    @staticmethod
    async def get_file_by_share_token(
        db: AsyncSession,
        token: str
    ) -> tuple[File, SharedLink]:
        """공유 토큰으로 파일 조회"""

        # 공유 링크 조회
        share_link = await ShareService.get_share_link_by_token(db, token)

        if not share_link:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="공유 링크를 찾을 수 없습니다"
            )

        # 유효성 검증
        await ShareService.validate_share_link(share_link)

        # 파일 조회
        result = await db.execute(
            select(File).where(
                and_(
                    File.id == share_link.file_id,
                    File.is_deleted == False
                )
            )
        )
        file = result.scalar_one_or_none()

        if not file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="파일을 찾을 수 없습니다"
            )

        return file, share_link

    @staticmethod
    async def list_share_links(
        db: AsyncSession,
        user_id: int,
        file_id: Optional[int] = None
    ) -> List[SharedLink]:
        """사용자의 공유 링크 목록 조회"""

        conditions = [File.owner_id == user_id]

        if file_id:
            conditions.append(SharedLink.file_id == file_id)

        result = await db.execute(
            select(SharedLink)
            .join(File, SharedLink.file_id == File.id)
            .where(and_(*conditions))
            .order_by(SharedLink.created_at.desc())
        )

        return list(result.scalars().all())

    @staticmethod
    async def update_share_link(
        db: AsyncSession,
        share_id: int,
        user_id: int,
        permission: Optional[str] = None,
        is_public: Optional[bool] = None,
        expires_at: Optional[datetime] = None
    ) -> Optional[SharedLink]:
        """공유 링크 수정"""

        share_link = await ShareService.get_share_link(db, share_id, user_id)

        if not share_link:
            return None

        # 권한 수정
        if permission is not None:
            if permission not in ["read", "write"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="권한은 'read' 또는 'write'만 가능합니다"
                )
            share_link.permission = permission

        # 공개 여부 수정
        if is_public is not None:
            share_link.is_public = is_public

        # 만료 시간 수정
        if expires_at is not None:
            if expires_at <= datetime.utcnow():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="만료 시간은 현재 시간보다 이후여야 합니다"
                )
            share_link.expires_at = expires_at

        await db.commit()
        await db.refresh(share_link)

        return share_link

    @staticmethod
    async def delete_share_link(
        db: AsyncSession,
        share_id: int,
        user_id: int
    ) -> bool:
        """공유 링크 삭제"""

        share_link = await ShareService.get_share_link(db, share_id, user_id)

        if not share_link:
            return False

        await db.delete(share_link)
        await db.commit()

        return True

    @staticmethod
    async def revoke_all_file_shares(
        db: AsyncSession,
        file_id: int,
        user_id: int
    ) -> int:
        """파일의 모든 공유 링크 삭제"""

        # 파일 소유권 확인
        result = await db.execute(
            select(File).where(
                and_(
                    File.id == file_id,
                    File.owner_id == user_id
                )
            )
        )
        file = result.scalar_one_or_none()

        if not file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="파일을 찾을 수 없습니다"
            )

        # 모든 공유 링크 조회 및 삭제
        result = await db.execute(
            select(SharedLink).where(SharedLink.file_id == file_id)
        )
        share_links = result.scalars().all()

        count = 0
        for share_link in share_links:
            await db.delete(share_link)
            count += 1

        await db.commit()

        return count
