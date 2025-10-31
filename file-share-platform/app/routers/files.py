from typing import Optional, List
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.services.file import FileService
from app.schemas.requests.file import FileUpdate
from app.schemas.responses.file import (
    FileResponse as FileResponseSchema,
    FileUploadResponse,
    MessageResponse
)


router = APIRouter(prefix="/files", tags=["Files"])


@router.post("/upload", response_model=FileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    folder_id: Optional[int] = Query(None, description="Folder ID to upload to"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload a file to the platform.

    - **file**: File to upload
    - **folder_id**: Optional folder ID to upload to (None for root)
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename is required"
        )

    db_file = await FileService.upload_file(db, file, current_user, folder_id)

    return {
        "message": "File uploaded successfully",
        "file": db_file
    }


@router.get("/list", response_model=List[FileResponseSchema])
async def list_files(
    folder_id: Optional[int] = Query(None, description="Folder ID to list files from"),
    include_deleted: bool = Query(False, description="Include deleted files"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all files in a folder or root.

    - **folder_id**: Optional folder ID (None for root)
    - **include_deleted**: Include soft-deleted files
    """
    files = await FileService.list_files(db, current_user.id, folder_id, include_deleted)
    return files


@router.get("/{file_id}", response_model=FileResponseSchema)
async def get_file_info(
    file_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get file information by ID."""
    file = await FileService.get_file(db, file_id, current_user.id)
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    return file


@router.get("/{file_id}/download")
async def download_file(
    file_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Download a file by ID.

    Returns the file content with appropriate headers.
    """
    file = await FileService.get_file(db, file_id, current_user.id)
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    file_path = await FileService.get_file_path(db, file_id, current_user.id)
    if not file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    return FileResponse(
        path=file_path,
        filename=file.original_filename,
        media_type=file.mime_type
    )


@router.patch("/{file_id}", response_model=FileResponseSchema)
async def update_file(
    file_id: int,
    file_update: FileUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update file metadata.

    - **filename**: New filename (original_filename)
    - **folder_id**: Move to new folder
    - **is_favorite**: Mark as favorite
    """
    updated_file = await FileService.update_file(
        db,
        file_id,
        current_user.id,
        filename=file_update.filename,
        folder_id=file_update.folder_id,
        is_favorite=file_update.is_favorite
    )

    if not updated_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    return updated_file


@router.delete("/{file_id}", response_model=MessageResponse)
async def delete_file(
    file_id: int,
    permanent: bool = Query(False, description="Permanently delete file"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a file (soft delete by default).

    - **file_id**: File ID to delete
    - **permanent**: If true, permanently delete file from disk
    """
    if permanent:
        success = await FileService.delete_file_permanent(db, file_id, current_user.id)
        message = "File permanently deleted"
    else:
        success = await FileService.delete_file(db, file_id, current_user.id)
        message = "File moved to trash"

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    return {"message": message}


# ===== Phase 4: Advanced Features =====

@router.get("/search/query", response_model=List[FileResponseSchema])
async def search_files(
    q: str = Query(..., description="Search query"),
    file_type: Optional[str] = Query(None, description="Filter by MIME type (e.g., 'image', 'pdf')"),
    folder_id: Optional[int] = Query(None, description="Search within specific folder"),
    include_deleted: bool = Query(False, description="Include deleted files"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Search files by name.

    - **q**: Search query (matches filename)
    - **file_type**: Optional MIME type filter
    - **folder_id**: Optional folder to search in
    - **include_deleted**: Include deleted files in search
    """
    files = await FileService.search_files(
        db,
        current_user.id,
        q,
        file_type,
        folder_id,
        include_deleted
    )
    return files


@router.post("/{file_id}/move", response_model=FileResponseSchema)
async def move_file(
    file_id: int,
    target_folder_id: Optional[int] = Query(None, description="Target folder ID (None for root)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Move file to a different folder.

    - **file_id**: File to move
    - **target_folder_id**: Destination folder (None for root)
    """
    moved_file = await FileService.move_file(db, file_id, current_user.id, target_folder_id)

    if not moved_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    return moved_file


@router.post("/{file_id}/copy", response_model=FileResponseSchema, status_code=status.HTTP_201_CREATED)
async def copy_file(
    file_id: int,
    target_folder_id: Optional[int] = Query(None, description="Target folder ID (None for root)"),
    new_name: Optional[str] = Query(None, description="New name for the copy"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Copy file to a different location.

    - **file_id**: File to copy
    - **target_folder_id**: Destination folder (None for root)
    - **new_name**: Optional new name for the copy
    """
    copied_file = await FileService.copy_file(
        db,
        file_id,
        current_user.id,
        target_folder_id,
        new_name
    )

    if not copied_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )

    return copied_file


@router.get("/trash/list", response_model=List[FileResponseSchema])
async def list_trash(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all files in trash (deleted files).
    """
    files = await FileService.list_trash_files(db, current_user.id)
    return files


@router.post("/trash/{file_id}/restore", response_model=FileResponseSchema)
async def restore_file(
    file_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Restore a file from trash.

    - **file_id**: File ID to restore
    """
    restored_file = await FileService.restore_file(db, file_id, current_user.id)

    if not restored_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found in trash"
        )

    return restored_file


@router.delete("/trash/empty", response_model=MessageResponse)
async def empty_trash(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Permanently delete all files in trash.
    """
    count = await FileService.empty_trash(db, current_user.id)
    return {"message": f"{count} files permanently deleted from trash"}
