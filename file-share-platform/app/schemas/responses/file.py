from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List


class FileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    original_filename: str
    file_size: int
    mime_type: str
    owner_id: int
    folder_id: Optional[int] = None
    is_deleted: bool = False
    is_favorite: bool = False
    created_at: datetime
    updated_at: datetime


class FolderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    owner_id: int
    parent_id: Optional[int] = None
    is_deleted: bool = False
    created_at: datetime
    updated_at: datetime


class FolderContentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    folder: Optional[FolderResponse] = None
    folders: List[FolderResponse] = []
    files: List[FileResponse] = []
    total_files: int = 0
    total_folders: int = 0


class FileUploadResponse(BaseModel):
    message: str
    file: FileResponse


class MessageResponse(BaseModel):
    message: str
