// Dashboard functionality

// Check authentication
if (!TokenManager.isLoggedIn()) {
    window.location.href = '/login';
}

// Initialize modals
const uploadModal = new Modal('uploadModal');
const createFolderModal = new Modal('createFolderModal');
const shareModal = new Modal('shareModal');

// Current state
let currentFolder = null;
let selectedFiles = [];
let currentView = 'myfiles'; // myfiles, trash, shares
let currentShareFileId = null;

// Load user info
async function loadUserInfo() {
    try {
        const user = await api.getCurrentUser();
        document.getElementById('username').textContent = user.username;
    } catch (error) {
        console.error('Failed to load user info:', error);
    }
}

// Load files
async function loadFiles(folderId = null) {
    currentView = 'myfiles';
    currentFolder = folderId;

    try {
        const contents = await api.getFolderContents(folderId);

        const allItems = [
            ...contents.folders.map(f => ({ ...f, isFolder: true })),
            ...contents.files
        ];

        displayItems(allItems);

        // Update breadcrumb
        updateBreadcrumb(folderId);

        // Update sidebar active
        updateSidebarActive('myfiles');
    } catch (error) {
        showAlert('파일 목록을 불러오는데 실패했습니다', 'danger');
        console.error(error);
    }
}

// Load trash
async function loadTrash() {
    currentView = 'trash';
    document.getElementById('pageTitle').textContent = '휴지통';

    try {
        const files = await api.listTrash();
        displayItems(files, true);
        updateSidebarActive('trash');
    } catch (error) {
        showAlert('휴지통을 불러오는데 실패했습니다', 'danger');
        console.error(error);
    }
}

// Load shares
async function loadShares() {
    currentView = 'shares';
    document.getElementById('pageTitle').textContent = '공유 링크';

    try {
        const shares = await api.listShares();
        displayShares(shares);
        updateSidebarActive('shares');
    } catch (error) {
        showAlert('공유 목록을 불러오는데 실패했습니다', 'danger');
        console.error(error);
    }
}

// Display items
function displayItems(items, isTrash = false) {
    const gridView = document.getElementById('gridView');
    const listViewBody = document.getElementById('listViewBody');
    const emptyState = document.getElementById('emptyState');

    gridView.innerHTML = '';
    listViewBody.innerHTML = '';

    if (items.length === 0) {
        gridView.style.display = 'none';
        document.getElementById('listView').style.display = 'none';
        emptyState.style.display = 'block';
        return;
    }

    emptyState.style.display = 'none';

    items.forEach(item => {
        const isFolder = item.isFolder || false;

        // Grid item
        const gridItem = createGridItem(item, isFolder, isTrash);
        gridView.appendChild(gridItem);

        // List item
        const listItem = createListItem(item, isFolder, isTrash);
        listViewBody.appendChild(listItem);
    });

    toggleView();
}

// Create grid item
function createGridItem(item, isFolder, isTrash) {
    const div = document.createElement('div');
    div.className = 'file-item';

    const icon = UI.getFileIcon(item.name || item.original_filename, isFolder);

    div.innerHTML = `
        <div class="file-icon ${isFolder ? 'folder' : 'file'}">${icon}</div>
        <div class="file-name">${item.name || item.original_filename}</div>
        ${!isFolder ? `<div class="file-meta">${UI.formatFileSize(item.file_size)}</div>` : ''}
    `;

    if (isFolder) {
        div.onclick = () => loadFiles(item.id);
    } else {
        div.onclick = () => showFileActions(item, isTrash);
    }

    return div;
}

// Create list item
function createListItem(item, isFolder, isTrash) {
    const tr = document.createElement('tr');

    const icon = UI.getFileIcon(item.name || item.original_filename, isFolder);
    const name = item.name || item.original_filename;
    const size = isFolder ? '-' : UI.formatFileSize(item.file_size);
    const date = UI.formatDate(item.updated_at);

    tr.innerHTML = `
        <td>
            <div style="display: flex; align-items: center; gap: 0.5rem;">
                <span style="font-size: 1.5rem;">${icon}</span>
                <span>${name}</span>
            </div>
        </td>
        <td>${size}</td>
        <td>${date}</td>
        <td>
            ${isTrash ?
                `<button class="btn btn-success btn-sm" onclick="restoreFile(${item.id}); event.stopPropagation();">복원</button>` :
                isFolder ?
                    `<button class="btn btn-danger btn-sm" onclick="deleteFolder(${item.id}); event.stopPropagation();">삭제</button>` :
                    `
                    <button class="btn btn-secondary btn-sm" onclick="downloadFile(${item.id}); event.stopPropagation();">다운로드</button>
                    <button class="btn btn-secondary btn-sm" onclick="shareFile(${item.id}); event.stopPropagation();">공유</button>
                    <button class="btn btn-danger btn-sm" onclick="deleteFile(${item.id}); event.stopPropagation();">삭제</button>
                    `
            }
        </td>
    `;

    if (isFolder && !isTrash) {
        tr.style.cursor = 'pointer';
        tr.onclick = () => loadFiles(item.id);
    }

    return tr;
}

// Show file actions
function showFileActions(file, isTrash) {
    if (isTrash) {
        if (confirm('이 파일을 복원하시겠습니까?')) {
            restoreFile(file.id);
        }
    } else {
        const action = prompt(`파일: ${file.original_filename}\n\n1. 다운로드\n2. 공유\n3. 삭제\n\n선택하세요 (1-3):`);

        if (action === '1') {
            downloadFile(file.id);
        } else if (action === '2') {
            shareFile(file.id);
        } else if (action === '3') {
            deleteFile(file.id);
        }
    }
}

// File operations
async function downloadFile(fileId) {
    api.downloadFile(fileId);
}

async function deleteFile(fileId) {
    if (!confirm('이 파일을 삭제하시겠습니까?')) return;

    try {
        await api.deleteFile(fileId);
        showAlert('파일이 휴지통으로 이동되었습니다', 'success');
        loadFiles(currentFolder);
    } catch (error) {
        showAlert('파일 삭제에 실패했습니다', 'danger');
        console.error(error);
    }
}

async function deleteFolder(folderId) {
    if (!confirm('이 폴더와 내용을 모두 삭제하시겠습니까?')) return;

    try {
        await api.deleteFolder(folderId);
        showAlert('폴더가 삭제되었습니다', 'success');
        loadFiles(currentFolder);
    } catch (error) {
        showAlert('폴더 삭제에 실패했습니다', 'danger');
        console.error(error);
    }
}

async function restoreFile(fileId) {
    try {
        await api.restoreFile(fileId);
        showAlert('파일이 복원되었습니다', 'success');
        loadTrash();
    } catch (error) {
        showAlert('파일 복원에 실패했습니다', 'danger');
        console.error(error);
    }
}

// Share file
function shareFile(fileId) {
    currentShareFileId = fileId;
    document.getElementById('shareLink').value = '';
    shareModal.show();
}

async function createShareLink() {
    if (!currentShareFileId) return;

    const permission = document.getElementById('sharePermission').value;

    try {
        const share = await api.createShare(currentShareFileId, permission);
        document.getElementById('shareLink').value = share.share_url;
        showAlert('공유 링크가 생성되었습니다', 'success');
    } catch (error) {
        showAlert('공유 링크 생성에 실패했습니다', 'danger');
        console.error(error);
    }
}

function copyShareLink() {
    const input = document.getElementById('shareLink');
    input.select();
    document.execCommand('copy');
    showAlert('링크가 복사되었습니다', 'success');
}

// Upload
const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');

dropZone.onclick = () => fileInput.click();

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('drag-over');
});

dropZone.addEventListener('dragleave', () => {
    dropZone.classList.remove('drag-over');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
    fileInput.files = e.dataTransfer.files;
    updateUploadList();
});

fileInput.addEventListener('change', updateUploadList);

function updateUploadList() {
    const uploadList = document.getElementById('uploadList');
    const files = fileInput.files;

    if (files.length === 0) {
        uploadList.innerHTML = '';
        return;
    }

    uploadList.innerHTML = '<div style="font-weight: 500; margin-bottom: 0.5rem;">선택된 파일:</div>';

    for (let file of files) {
        const fileDiv = document.createElement('div');
        fileDiv.style.padding = '0.5rem';
        fileDiv.style.background = 'var(--bg-color)';
        fileDiv.style.borderRadius = '0.375rem';
        fileDiv.style.marginBottom = '0.5rem';
        fileDiv.innerHTML = `
            <div style="display: flex; justify-content: space-between;">
                <span>${file.name}</span>
                <span style="color: var(--text-secondary);">${UI.formatFileSize(file.size)}</span>
            </div>
        `;
        uploadList.appendChild(fileDiv);
    }
}

async function uploadFiles() {
    const files = fileInput.files;
    if (files.length === 0) {
        showAlert('파일을 선택해주세요', 'warning');
        return;
    }

    const uploadBtn = document.getElementById('uploadBtn');
    UI.showLoading(uploadBtn);

    try {
        for (let file of files) {
            await api.uploadFile(file, currentFolder);
        }

        showAlert(`${files.length}개 파일이 업로드되었습니다`, 'success');
        uploadModal.hide();
        fileInput.value = '';
        document.getElementById('uploadList').innerHTML = '';
        loadFiles(currentFolder);
    } catch (error) {
        showAlert('파일 업로드에 실패했습니다', 'danger');
        console.error(error);
    } finally {
        UI.hideLoading(uploadBtn);
    }
}

// Create folder
function showCreateFolderModal() {
    createFolderModal.show();
    document.getElementById('folderName').value = '';
}

document.getElementById('createFolderForm').addEventListener('submit', async (e) => {
    e.preventDefault();

    const name = document.getElementById('folderName').value;

    try {
        await api.createFolder(name, currentFolder);
        showAlert('폴더가 생성되었습니다', 'success');
        createFolderModal.hide();
        loadFiles(currentFolder);
    } catch (error) {
        showAlert('폴더 생성에 실패했습니다', 'danger');
        console.error(error);
    }
});

// Search
let searchTimeout;
document.getElementById('searchInput').addEventListener('input', (e) => {
    clearTimeout(searchTimeout);
    const query = e.target.value.trim();

    if (query.length === 0) {
        loadFiles(currentFolder);
        return;
    }

    searchTimeout = setTimeout(async () => {
        try {
            const files = await api.searchFiles(query);
            document.getElementById('pageTitle').textContent = `검색: "${query}"`;
            displayItems(files);
        } catch (error) {
            console.error('Search failed:', error);
        }
    }, 300);
});

// View toggle
function toggleView() {
    const viewMode = document.getElementById('viewMode').value;
    const gridView = document.getElementById('gridView');
    const listView = document.getElementById('listView');

    if (viewMode === 'grid') {
        gridView.style.display = 'grid';
        listView.style.display = 'none';
    } else {
        gridView.style.display = 'none';
        listView.style.display = 'block';
    }
}

// Update breadcrumb
function updateBreadcrumb(folderId) {
    const breadcrumb = document.getElementById('breadcrumb');
    // Simplified breadcrumb - can be enhanced later
    breadcrumb.innerHTML = folderId ? '내 파일 > 폴더' : '내 파일';
}

// Update sidebar active
function updateSidebarActive(view) {
    document.querySelectorAll('.sidebar-nav a').forEach(a => a.classList.remove('active'));
    const links = document.querySelectorAll('.sidebar-nav a');
    if (view === 'myfiles') links[0]?.classList.add('active');
    if (view === 'trash') links[1]?.classList.add('active');
    if (view === 'shares') links[2]?.classList.add('active');
}

// Display shares
function displayShares(shares) {
    const gridView = document.getElementById('gridView');
    const listViewBody = document.getElementById('listViewBody');

    gridView.innerHTML = '';
    listViewBody.innerHTML = '';

    if (shares.length === 0) {
        document.getElementById('emptyState').style.display = 'block';
        return;
    }

    document.getElementById('emptyState').style.display = 'none';

    shares.forEach(share => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>파일 ID: ${share.file_id}</td>
            <td>${share.permission}</td>
            <td>${UI.formatDate(share.created_at)}</td>
            <td>
                <button class="btn btn-secondary btn-sm" onclick="copyText('${share.share_url}')">링크 복사</button>
                <button class="btn btn-danger btn-sm" onclick="deleteShare(${share.id})">삭제</button>
            </td>
        `;
        listViewBody.appendChild(tr);
    });

    toggleView();
}

async function deleteShare(shareId) {
    if (!confirm('이 공유 링크를 삭제하시겠습니까?')) return;

    try {
        await api.deleteShare(shareId);
        showAlert('공유 링크가 삭제되었습니다', 'success');
        loadShares();
    } catch (error) {
        showAlert('공유 링크 삭제에 실패했습니다', 'danger');
        console.error(error);
    }
}

function copyText(text) {
    navigator.clipboard.writeText(text);
    showAlert('링크가 복사되었습니다', 'success');
}

// Logout
function logout() {
    TokenManager.clearTokens();
    window.location.href = '/login';
}

// Alert helper
function showAlert(message, type) {
    const alertContainer = document.getElementById('alert-container');
    const alert = document.createElement('div');
    alert.className = `alert alert-${type}`;
    alert.textContent = message;
    alertContainer.appendChild(alert);

    setTimeout(() => alert.remove(), 5000);
}

// Initialize
loadUserInfo();
loadFiles();
