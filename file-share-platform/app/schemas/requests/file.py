from pydantic import BaseModel, Field
from typing import Optional


class FolderCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Folder name")
    parent_id: Optional[int] = Field(None, description="Parent folder ID (None for root)")


class FolderUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="New folder name")


class FileUpdate(BaseModel):
    filename: Optional[str] = Field(None, min_length=1, max_length=255, description="New filename")
    folder_id: Optional[int] = Field(None, description="Move to folder ID")
    is_favorite: Optional[bool] = Field(None, description="Mark as favorite")
