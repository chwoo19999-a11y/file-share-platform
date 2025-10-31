import os
import uuid
import aiofiles
import shutil
from typing import Optional, List
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from app.models.file import File, Folder
from app.models.user import User
from app.config import settings


class FileService:
    """Service for file operations."""

    @staticmethod
    async def upload_file(
        db: AsyncSession,
        file: UploadFile,
        user: User,
        folder_id: Optional[int] = None
    ) -> File:
        """Upload a file to storage and create database record."""

        # Verify folder ownership if folder_id is provided
        if folder_id:
            folder = await FileService._get_folder(db, folder_id, user.id)
            if not folder:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Folder not found or access denied"
                )

        # Generate unique filename
        file_extension = os.path.splitext(file.filename)[1] if file.filename else ""
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(settings.upload_dir, unique_filename)

        # Read file content
        content = await file.read()
        file_size = len(content)

        # Save file to disk
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)

        # Create database record
        db_file = File(
            filename=unique_filename,
            original_filename=file.filename or "unnamed",
            file_path=file_path,
            file_size=file_size,
            mime_type=file.content_type or "application/octet-stream",
            owner_id=user.id,
            folder_id=folder_id
        )

        db.add(db_file)
        await db.commit()
        await db.refresh(db_file)

        return db_file

    @staticmethod
    async def get_file(db: AsyncSession, file_id: int, user_id: int) -> Optional[File]:
        """Get a file by ID, ensuring user ownership."""
        result = await db.execute(
            select(File).where(
                and_(
                    File.id == file_id,
                    File.owner_id == user_id,
                    File.is_deleted == False
                )
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_file_path(db: AsyncSession, file_id: int, user_id: int) -> Optional[str]:
        """Get file path for download."""
        file = await FileService.get_file(db, file_id, user_id)
        if not file:
            return None

        if not os.path.exists(file.file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found on disk"
            )

        return file.file_path

    @staticmethod
    async def delete_file(db: AsyncSession, file_id: int, user_id: int) -> bool:
        """Soft delete a file."""
        file = await FileService.get_file(db, file_id, user_id)
        if not file:
            return False

        file.is_deleted = True
        await db.commit()

        return True

    @staticmethod
    async def delete_file_permanent(db: AsyncSession, file_id: int, user_id: int) -> bool:
        """Permanently delete a file (remove from disk and database)."""
        file = await FileService.get_file(db, file_id, user_id)
        if not file:
            return False

        # Delete file from disk
        if os.path.exists(file.file_path):
            os.remove(file.file_path)

        # Delete from database
        await db.delete(file)
        await db.commit()

        return True

    @staticmethod
    async def update_file(
        db: AsyncSession,
        file_id: int,
        user_id: int,
        filename: Optional[str] = None,
        folder_id: Optional[int] = None,
        is_favorite: Optional[bool] = None
    ) -> Optional[File]:
        """Update file metadata."""
        file = await FileService.get_file(db, file_id, user_id)
        if not file:
            return None

        # Verify folder ownership if folder_id is being changed
        if folder_id is not None:
            folder = await FileService._get_folder(db, folder_id, user_id)
            if not folder:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Folder not found or access denied"
                )
            file.folder_id = folder_id

        if filename is not None:
            # Update original_filename, keep unique filename
            file.original_filename = filename

        if is_favorite is not None:
            file.is_favorite = is_favorite

        await db.commit()
        await db.refresh(file)

        return file

    @staticmethod
    async def list_files(
        db: AsyncSession,
        user_id: int,
        folder_id: Optional[int] = None,
        include_deleted: bool = False
    ) -> List[File]:
        """List files in a folder or root."""
        conditions = [File.owner_id == user_id]

        if folder_id is None:
            conditions.append(File.folder_id.is_(None))
        else:
            conditions.append(File.folder_id == folder_id)

        if not include_deleted:
            conditions.append(File.is_deleted == False)

        result = await db.execute(
            select(File).where(and_(*conditions)).order_by(File.created_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def _get_folder(db: AsyncSession, folder_id: int, user_id: int) -> Optional[Folder]:
        """Helper to get folder with ownership verification."""
        result = await db.execute(
            select(Folder).where(
                and_(
                    Folder.id == folder_id,
                    Folder.owner_id == user_id,
                    Folder.is_deleted == False
                )
            )
        )
        return result.scalar_one_or_none()

    # ===== Phase 4: Advanced Features =====

    @staticmethod
    async def search_files(
        db: AsyncSession,
        user_id: int,
        query: str,
        file_type: Optional[str] = None,
        folder_id: Optional[int] = None,
        include_deleted: bool = False
    ) -> List[File]:
        """Search files by name or content."""
        conditions = [File.owner_id == user_id]

        # Search in filename
        if query:
            conditions.append(
                or_(
                    File.original_filename.like(f"%{query}%"),
                    File.filename.like(f"%{query}%")
                )
            )

        # Filter by file type
        if file_type:
            conditions.append(File.mime_type.like(f"%{file_type}%"))

        # Filter by folder
        if folder_id is not None:
            conditions.append(File.folder_id == folder_id)

        # Include deleted files
        if not include_deleted:
            conditions.append(File.is_deleted == False)

        result = await db.execute(
            select(File).where(and_(*conditions)).order_by(File.created_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def move_file(
        db: AsyncSession,
        file_id: int,
        user_id: int,
        target_folder_id: Optional[int] = None
    ) -> Optional[File]:
        """Move file to a different folder."""
        file = await FileService.get_file(db, file_id, user_id)
        if not file:
            return None

        # Verify target folder ownership if specified
        if target_folder_id is not None:
            target_folder = await FileService._get_folder(db, target_folder_id, user_id)
            if not target_folder:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Target folder not found or access denied"
                )

        file.folder_id = target_folder_id
        await db.commit()
        await db.refresh(file)

        return file

    @staticmethod
    async def copy_file(
        db: AsyncSession,
        file_id: int,
        user_id: int,
        target_folder_id: Optional[int] = None,
        new_name: Optional[str] = None
    ) -> Optional[File]:
        """Copy file to a different location or with a different name."""
        # Get source file
        source_file = await FileService.get_file(db, file_id, user_id)
        if not source_file:
            return None

        # Verify target folder ownership if specified
        if target_folder_id is not None:
            target_folder = await FileService._get_folder(db, target_folder_id, user_id)
            if not target_folder:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Target folder not found or access denied"
                )

        # Copy file on disk
        file_extension = os.path.splitext(source_file.filename)[1]
        new_filename = f"{uuid.uuid4()}{file_extension}"
        new_file_path = os.path.join(settings.upload_dir, new_filename)

        # Copy the actual file
        shutil.copy2(source_file.file_path, new_file_path)

        # Create new database record
        copied_file = File(
            filename=new_filename,
            original_filename=new_name or f"Copy of {source_file.original_filename}",
            file_path=new_file_path,
            file_size=source_file.file_size,
            mime_type=source_file.mime_type,
            owner_id=user_id,
            folder_id=target_folder_id
        )

        db.add(copied_file)
        await db.commit()
        await db.refresh(copied_file)

        return copied_file

    @staticmethod
    async def restore_file(
        db: AsyncSession,
        file_id: int,
        user_id: int
    ) -> Optional[File]:
        """Restore a deleted file from trash."""
        # Get file including deleted ones
        result = await db.execute(
            select(File).where(
                and_(
                    File.id == file_id,
                    File.owner_id == user_id,
                    File.is_deleted == True
                )
            )
        )
        file = result.scalar_one_or_none()

        if not file:
            return None

        file.is_deleted = False
        await db.commit()
        await db.refresh(file)

        return file

    @staticmethod
    async def list_trash_files(
        db: AsyncSession,
        user_id: int
    ) -> List[File]:
        """List all deleted files (trash)."""
        result = await db.execute(
            select(File).where(
                and_(
                    File.owner_id == user_id,
                    File.is_deleted == True
                )
            ).order_by(File.updated_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def empty_trash(
        db: AsyncSession,
        user_id: int
    ) -> int:
        """Permanently delete all files in trash."""
        # Get all deleted files
        deleted_files = await FileService.list_trash_files(db, user_id)

        count = 0
        for file in deleted_files:
            # Delete from disk
            if os.path.exists(file.file_path):
                os.remove(file.file_path)

            # Delete from database
            await db.delete(file)
            count += 1

        await db.commit()
        return count


class FolderService:
    """Service for folder operations."""

    @staticmethod
    async def create_folder(
        db: AsyncSession,
        name: str,
        user: User,
        parent_id: Optional[int] = None
    ) -> Folder:
        """Create a new folder."""

        # Verify parent folder ownership if parent_id is provided
        if parent_id:
            parent = await FolderService.get_folder(db, parent_id, user.id)
            if not parent:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Parent folder not found or access denied"
                )

        # Check for duplicate folder name in same location
        conditions = [
            Folder.owner_id == user.id,
            Folder.name == name,
            Folder.is_deleted == False
        ]

        if parent_id is None:
            conditions.append(Folder.parent_id.is_(None))
        else:
            conditions.append(Folder.parent_id == parent_id)

        result = await db.execute(select(Folder).where(and_(*conditions)))
        existing = result.scalar_one_or_none()

        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Folder with this name already exists in this location"
            )

        # Create folder
        folder = Folder(
            name=name,
            owner_id=user.id,
            parent_id=parent_id
        )

        db.add(folder)
        await db.commit()
        await db.refresh(folder)

        return folder

    @staticmethod
    async def get_folder(db: AsyncSession, folder_id: int, user_id: int) -> Optional[Folder]:
        """Get a folder by ID, ensuring user ownership."""
        result = await db.execute(
            select(Folder).where(
                and_(
                    Folder.id == folder_id,
                    Folder.owner_id == user_id,
                    Folder.is_deleted == False
                )
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_folders(
        db: AsyncSession,
        user_id: int,
        parent_id: Optional[int] = None,
        include_deleted: bool = False
    ) -> List[Folder]:
        """List folders in a parent folder or root."""
        conditions = [Folder.owner_id == user_id]

        if parent_id is None:
            conditions.append(Folder.parent_id.is_(None))
        else:
            conditions.append(Folder.parent_id == parent_id)

        if not include_deleted:
            conditions.append(Folder.is_deleted == False)

        result = await db.execute(
            select(Folder).where(and_(*conditions)).order_by(Folder.name)
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_folder_contents(
        db: AsyncSession,
        user_id: int,
        folder_id: Optional[int] = None
    ) -> dict:
        """Get folder contents (subfolders and files)."""

        # Get folder info if folder_id is provided
        folder = None
        if folder_id:
            folder = await FolderService.get_folder(db, folder_id, user_id)
            if not folder:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Folder not found or access denied"
                )

        # Get subfolders
        folders = await FolderService.list_folders(db, user_id, folder_id)

        # Get files
        files = await FileService.list_files(db, user_id, folder_id)

        return {
            "folder": folder,
            "folders": folders,
            "files": files,
            "total_folders": len(folders),
            "total_files": len(files)
        }

    @staticmethod
    async def update_folder(
        db: AsyncSession,
        folder_id: int,
        user_id: int,
        name: str
    ) -> Optional[Folder]:
        """Update folder name."""
        folder = await FolderService.get_folder(db, folder_id, user_id)
        if not folder:
            return None

        # Check for duplicate name in same location
        conditions = [
            Folder.owner_id == user_id,
            Folder.name == name,
            Folder.id != folder_id,
            Folder.is_deleted == False
        ]

        if folder.parent_id is None:
            conditions.append(Folder.parent_id.is_(None))
        else:
            conditions.append(Folder.parent_id == folder.parent_id)

        result = await db.execute(select(Folder).where(and_(*conditions)))
        existing = result.scalar_one_or_none()

        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Folder with this name already exists in this location"
            )

        folder.name = name
        await db.commit()
        await db.refresh(folder)

        return folder

    @staticmethod
    async def delete_folder(db: AsyncSession, folder_id: int, user_id: int) -> bool:
        """Soft delete a folder and its contents."""
        folder = await FolderService.get_folder(db, folder_id, user_id)
        if not folder:
            return False

        # Mark folder as deleted
        folder.is_deleted = True

        # Mark all files in folder as deleted
        result = await db.execute(
            select(File).where(
                and_(
                    File.folder_id == folder_id,
                    File.owner_id == user_id
                )
            )
        )
        files = result.scalars().all()
        for file in files:
            file.is_deleted = True

        # Recursively mark subfolders as deleted
        await FolderService._delete_subfolders(db, folder_id, user_id)

        await db.commit()

        return True

    @staticmethod
    async def _delete_subfolders(db: AsyncSession, parent_id: int, user_id: int):
        """Recursively delete subfolders."""
        result = await db.execute(
            select(Folder).where(
                and_(
                    Folder.parent_id == parent_id,
                    Folder.owner_id == user_id
                )
            )
        )
        subfolders = result.scalars().all()

        for subfolder in subfolders:
            subfolder.is_deleted = True

            # Delete files in subfolder
            file_result = await db.execute(
                select(File).where(
                    and_(
                        File.folder_id == subfolder.id,
                        File.owner_id == user_id
                    )
                )
            )
            files = file_result.scalars().all()
            for file in files:
                file.is_deleted = True

            # Recursively delete deeper subfolders
            await FolderService._delete_subfolders(db, subfolder.id, user_id)
