# File Share Platform

A Google Drive-like file sharing platform built with FastAPI.

## Features

### Phase 1: Authentication System
- User registration
- User login with JWT
- Token refresh

### Phase 2: File Management
- File upload/download/delete
- Folder creation and hierarchy
- File and folder listing

### Phase 3: Sharing Functionality ✅
- Share link generation with secure tokens
- Permission management (read/write)
- Public/private sharing options
- Expiration date settings
- Share link modification and deletion
- Public file access (no authentication required)
- Share link revocation

### Phase 4: Advanced Features ✅
- File search with filtering (by name, type, folder)
- Trash/recycle bin functionality
- File restoration from trash
- Empty trash (permanent deletion)
- File move operations
- File copy operations

## Setup

1. **Create conda environment:**
```bash
conda activate apiapi
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. **Run the application:**
```bash
uvicorn main:app --reload
```

5. **Access the API documentation:**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
file-share-platform/
├── main.py                 # Application entry point
├── .env                    # Environment variables (create from .env.example)
├── .env.example           # Environment template
├── requirements.txt       # Dependencies
├── app/
│   ├── models/           # SQLAlchemy models
│   ├── schemas/          # Pydantic schemas
│   │   ├── requests/    # Request schemas
│   │   └── responses/   # Response schemas
│   ├── routers/         # API route modules
│   ├── services/        # Business logic layer
│   ├── database.py      # Database configuration
│   ├── dependencies.py  # Dependency injection
│   └── config.py        # Configuration management
└── uploads/             # File storage directory
```

## Technology Stack

- **Backend:** FastAPI (Python 3.12)
- **Database:** SQLAlchemy 2.0+ with SQLite (async)
- **Authentication:** JWT (pyjwt) + bcrypt
- **File Operations:** aiofiles
- **Configuration:** python-dotenv, pydantic-settings

## Testing

각 Phase별 테스트 스크립트를 제공합니다:

```bash
# Phase 2: File Management 테스트
python test_phase2.py

# Phase 3: Sharing Functionality 테스트
python test_phase3.py

# Phase 4: Advanced Features 테스트
python test_phase4.py
```

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - 사용자 등록
- `POST /api/v1/auth/login` - 로그인
- `POST /api/v1/auth/refresh` - 토큰 갱신
- `GET /api/v1/auth/me` - 현재 사용자 정보

### Files
- `POST /api/v1/files/upload` - 파일 업로드
- `GET /api/v1/files/list` - 파일 목록
- `GET /api/v1/files/{file_id}` - 파일 정보
- `GET /api/v1/files/{file_id}/download` - 파일 다운로드
- `PATCH /api/v1/files/{file_id}` - 파일 수정
- `DELETE /api/v1/files/{file_id}` - 파일 삭제
- `GET /api/v1/files/search/query` - 파일 검색
- `POST /api/v1/files/{file_id}/move` - 파일 이동
- `POST /api/v1/files/{file_id}/copy` - 파일 복사
- `GET /api/v1/files/trash/list` - 휴지통 목록
- `POST /api/v1/files/trash/{file_id}/restore` - 파일 복원
- `DELETE /api/v1/files/trash/empty` - 휴지통 비우기

### Folders
- `POST /api/v1/folders/` - 폴더 생성
- `GET /api/v1/folders/list` - 폴더 목록
- `GET /api/v1/folders/contents` - 폴더 내용
- `GET /api/v1/folders/{folder_id}` - 폴더 정보
- `PATCH /api/v1/folders/{folder_id}` - 폴더 수정
- `DELETE /api/v1/folders/{folder_id}` - 폴더 삭제

### Shares
- `POST /api/v1/shares/` - 공유 링크 생성
- `GET /api/v1/shares/` - 공유 링크 목록
- `GET /api/v1/shares/{share_id}` - 공유 링크 정보
- `PATCH /api/v1/shares/{share_id}` - 공유 링크 수정
- `DELETE /api/v1/shares/{share_id}` - 공유 링크 삭제
- `DELETE /api/v1/shares/file/{file_id}/revoke-all` - 모든 공유 링크 삭제
- `GET /api/v1/shares/public/{token}/info` - 공유 파일 정보 (인증 불필요)
- `GET /api/v1/shares/public/{token}/download` - 공유 파일 다운로드 (인증 불필요)
