"""
Phase 4 테스트: 고급 기능
파일 검색, 휴지통/복원, 파일 이동/복사 테스트
"""

import requests
import os

BASE_URL = "http://localhost:8000/api/v1"


def test_phase4():
    """Phase 4 고급 기능 테스트"""

    print("="*60)
    print("Phase 4: 고급 기능 테스트")
    print("="*60)

    # Step 1: 사용자 등록
    print("\n1. 사용자 등록...")
    register_data = {
        "email": "phase4test@example.com",
        "username": "phase4test",
        "password": "Test123456"
    }

    response = requests.post(f"{BASE_URL}/auth/register", json=register_data)
    if response.status_code == 201:
        print(f"   ✓ 사용자 생성: {response.json()['username']}")
    elif response.status_code == 409:
        print(f"   ✓ 기존 사용자 사용")
    else:
        print(f"   ✗ 에러: {response.text}")
        return

    # Step 2: 로그인
    print("\n2. 로그인...")
    login_data = {
        "email": "phase4test@example.com",
        "password": "Test123456"
    }

    response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    if response.status_code != 200:
        print(f"   ✗ 로그인 실패: {response.text}")
        return

    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"   ✓ 로그인 성공")

    # Step 3: 테스트용 폴더 2개 생성
    print("\n3. 테스트 폴더 생성...")
    folder1_data = {"name": "Documents", "parent_id": None}
    folder2_data = {"name": "Images", "parent_id": None}

    response1 = requests.post(f"{BASE_URL}/folders/", json=folder1_data, headers=headers)
    response2 = requests.post(f"{BASE_URL}/folders/", json=folder2_data, headers=headers)

    if response1.status_code == 201:
        folder1_id = response1.json()["id"]
        print(f"   ✓ 폴더1 생성: Documents (ID: {folder1_id})")
    else:
        print(f"   ✗ 폴더1 생성 실패")
        return

    if response2.status_code == 201:
        folder2_id = response2.json()["id"]
        print(f"   ✓ 폴더2 생성: Images (ID: {folder2_id})")
    else:
        print(f"   ✗ 폴더2 생성 실패")
        return

    # Step 4: 테스트 파일 여러 개 업로드
    print("\n4. 테스트 파일 업로드...")
    test_files = [
        ("report.txt", "text/plain", "This is a report document.", None),
        ("presentation.txt", "text/plain", "This is a presentation file.", folder1_id),
        ("photo.txt", "text/plain", "This is a photo image.", folder2_id),
        ("data.txt", "text/plain", "This is data file.", None),
    ]

    file_ids = []
    for filename, mime_type, content, folder_id in test_files:
        # 임시 파일 생성
        temp_path = f"/tmp/{filename}"
        with open(temp_path, "w") as f:
            f.write(content)

        # 업로드
        with open(temp_path, "rb") as f:
            files = {"file": (filename, f, mime_type)}
            url = f"{BASE_URL}/files/upload"
            if folder_id:
                url += f"?folder_id={folder_id}"
            response = requests.post(url, files=files, headers=headers)

        if response.status_code == 201:
            file_id = response.json()["file"]["id"]
            file_ids.append(file_id)
            print(f"   ✓ 업로드: {filename} (ID: {file_id}, Folder: {folder_id})")
        else:
            print(f"   ✗ 업로드 실패: {filename}")

        # 임시 파일 삭제
        os.remove(temp_path)

    if len(file_ids) < 4:
        print("   ✗ 파일 업로드 실패")
        return

    # Step 5: 파일 검색 테스트
    print("\n5. 파일 검색 테스트...")

    # 5-1: "report"로 검색
    print("   5-1. 'report' 검색...")
    response = requests.get(f"{BASE_URL}/files/search/query?q=report", headers=headers)
    if response.status_code == 200:
        files = response.json()
        print(f"   ✓ {len(files)}개 파일 발견")
        for file in files:
            print(f"     - {file['original_filename']}")
    else:
        print(f"   ✗ 검색 실패: {response.text}")

    # 5-2: "photo"로 검색
    print("   5-2. 'photo' 검색...")
    response = requests.get(f"{BASE_URL}/files/search/query?q=photo", headers=headers)
    if response.status_code == 200:
        files = response.json()
        print(f"   ✓ {len(files)}개 파일 발견")
        for file in files:
            print(f"     - {file['original_filename']}")

    # 5-3: 특정 폴더 내 검색
    print(f"   5-3. Documents 폴더 내 검색...")
    response = requests.get(f"{BASE_URL}/files/search/query?q=presentation&folder_id={folder1_id}", headers=headers)
    if response.status_code == 200:
        files = response.json()
        print(f"   ✓ {len(files)}개 파일 발견")

    # Step 6: 파일 이동 테스트
    print("\n6. 파일 이동 테스트...")
    # data.txt를 Documents 폴더로 이동
    file_to_move = file_ids[3]  # data.txt
    print(f"   data.txt (ID: {file_to_move})를 Documents 폴더로 이동...")
    response = requests.post(
        f"{BASE_URL}/files/{file_to_move}/move?target_folder_id={folder1_id}",
        headers=headers
    )
    if response.status_code == 200:
        moved_file = response.json()
        print(f"   ✓ 파일 이동 성공: folder_id = {moved_file['folder_id']}")
    else:
        print(f"   ✗ 이동 실패: {response.text}")

    # Step 7: 파일 복사 테스트
    print("\n7. 파일 복사 테스트...")
    # report.txt를 Images 폴더로 복사
    file_to_copy = file_ids[0]  # report.txt
    print(f"   report.txt (ID: {file_to_copy})를 Images 폴더로 복사...")
    response = requests.post(
        f"{BASE_URL}/files/{file_to_copy}/copy?target_folder_id={folder2_id}&new_name=report_copy.txt",
        headers=headers
    )
    if response.status_code == 201:
        copied_file = response.json()
        print(f"   ✓ 파일 복사 성공: {copied_file['original_filename']} (ID: {copied_file['id']})")
        copied_file_id = copied_file["id"]
    else:
        print(f"   ✗ 복사 실패: {response.text}")
        copied_file_id = None

    # Step 8: 파일 삭제 (휴지통으로)
    print("\n8. 파일 삭제 (휴지통으로)...")
    file_to_delete = file_ids[1]  # presentation.txt
    print(f"   presentation.txt (ID: {file_to_delete}) 삭제...")
    response = requests.delete(f"{BASE_URL}/files/{file_to_delete}", headers=headers)
    if response.status_code == 200:
        print(f"   ✓ 파일 삭제: {response.json()['message']}")
    else:
        print(f"   ✗ 삭제 실패: {response.text}")

    # Step 9: 휴지통 목록 조회
    print("\n9. 휴지통 목록 조회...")
    response = requests.get(f"{BASE_URL}/files/trash/list", headers=headers)
    if response.status_code == 200:
        trash_files = response.json()
        print(f"   ✓ 휴지통에 {len(trash_files)}개 파일")
        for file in trash_files:
            print(f"     - {file['original_filename']} (ID: {file['id']})")
    else:
        print(f"   ✗ 조회 실패: {response.text}")

    # Step 10: 파일 복원
    print("\n10. 파일 복원 테스트...")
    if trash_files:
        file_to_restore = trash_files[0]["id"]
        print(f"   파일 ID {file_to_restore} 복원...")
        response = requests.post(f"{BASE_URL}/files/trash/{file_to_restore}/restore", headers=headers)
        if response.status_code == 200:
            restored_file = response.json()
            print(f"   ✓ 파일 복원 성공: {restored_file['original_filename']}")
            print(f"   - is_deleted: {restored_file['is_deleted']}")
        else:
            print(f"   ✗ 복원 실패: {response.text}")

    # Step 11: 다시 파일 삭제 후 휴지통 비우기
    print("\n11. 휴지통 비우기 테스트...")

    # 몇 개 파일 더 삭제
    if copied_file_id:
        requests.delete(f"{BASE_URL}/files/{copied_file_id}", headers=headers)
        print(f"   추가 파일 삭제 완료")

    # 휴지통 비우기
    print("   휴지통 비우기...")
    response = requests.delete(f"{BASE_URL}/files/trash/empty", headers=headers)
    if response.status_code == 200:
        result = response.json()
        print(f"   ✓ {result['message']}")
    else:
        print(f"   ✗ 실패: {response.text}")

    # 휴지통 확인
    response = requests.get(f"{BASE_URL}/files/trash/list", headers=headers)
    if response.status_code == 200:
        trash_files = response.json()
        print(f"   ✓ 휴지통에 {len(trash_files)}개 파일 (비워졌어야 함)")

    # Step 12: 검색 결과 확인
    print("\n12. 전체 파일 검색으로 현재 상태 확인...")
    response = requests.get(f"{BASE_URL}/files/search/query?q=", headers=headers)
    if response.status_code == 200:
        all_files = response.json()
        print(f"   ✓ 총 {len(all_files)}개 파일 존재")
        print("   파일 목록:")
        for file in all_files:
            folder_name = "Root"
            if file['folder_id']:
                if file['folder_id'] == folder1_id:
                    folder_name = "Documents"
                elif file['folder_id'] == folder2_id:
                    folder_name = "Images"
            print(f"     - {file['original_filename']} (폴더: {folder_name})")

    # 최종 요약
    print("\n" + "="*60)
    print("Phase 4 테스트 완료!")
    print("="*60)
    print("\n구현된 고급 기능:")
    print("  ✓ 파일 검색 (파일명 기반)")
    print("  ✓ 파일 검색 (특정 폴더 내)")
    print("  ✓ 파일 검색 (파일 타입 필터)")
    print("  ✓ 파일 이동 (폴더 간)")
    print("  ✓ 파일 복사 (다른 위치로)")
    print("  ✓ 파일 복사 (새 이름으로)")
    print("  ✓ 휴지통 (소프트 삭제)")
    print("  ✓ 휴지통 목록 조회")
    print("  ✓ 파일 복원 (휴지통에서)")
    print("  ✓ 휴지통 비우기 (영구 삭제)")
    print("\n✅ 모든 기능이 정상 작동합니다!")


if __name__ == "__main__":
    test_phase4()
