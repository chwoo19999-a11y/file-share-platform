from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.services.file import FolderService
from app.schemas.requests.file import FolderCreate, FolderUpdate
from app.schemas.responses.file import (
    FolderResponse,
    FolderContentResponse,
    MessageResponse
)


router = APIRouter(prefix="/folders", tags=["Folders"])


@router.post("/", response_model=FolderResponse, status_code=status.HTTP_201_CREATED)
async def create_folder(
    folder_data: FolderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new folder.

    - **name**: Folder name
    - **parent_id**: Parent folder ID (None for root)
    """
    folder = await FolderService.create_folder(
        db,
        folder_data.name,
        current_user,
        folder_data.parent_id
    )
    return folder


@router.get("/list", response_model=List[FolderResponse])
async def list_folders(
    parent_id: Optional[int] = Query(None, description="Parent folder ID"),
    include_deleted: bool = Query(False, description="Include deleted folders"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all folders in a parent folder or root.

    - **parent_id**: Optional parent folder ID (None for root)
    - **include_deleted**: Include soft-deleted folders
    """
    folders = await FolderService.list_folders(
        db,
        current_user.id,
        parent_id,
        include_deleted
    )
    return folders


@router.get("/contents", response_model=FolderContentResponse)
async def get_folder_contents(
    folder_id: Optional[int] = Query(None, description="Folder ID (None for root)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get folder contents (subfolders and files).

    - **folder_id**: Optional folder ID (None for root)

    Returns folder info, list of subfolders, and list of files.
    """
    contents = await FolderService.get_folder_contents(db, current_user.id, folder_id)
    return contents


@router.get("/{folder_id}", response_model=FolderResponse)
async def get_folder(
    folder_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get folder information by ID."""
    folder = await FolderService.get_folder(db, folder_id, current_user.id)
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )
    return folder


@router.patch("/{folder_id}", response_model=FolderResponse)
async def update_folder(
    folder_id: int,
    folder_update: FolderUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update folder name.

    - **name**: New folder name
    """
    updated_folder = await FolderService.update_folder(
        db,
        folder_id,
        current_user.id,
        folder_update.name
    )

    if not updated_folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )

    return updated_folder


@router.delete("/{folder_id}", response_model=MessageResponse)
async def delete_folder(
    folder_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a folder and its contents (soft delete).

    - **folder_id**: Folder ID to delete

    This will recursively mark the folder and all its contents as deleted.
    """
    success = await FolderService.delete_folder(db, folder_id, current_user.id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )

    return {"message": "Folder and its contents moved to trash"}
