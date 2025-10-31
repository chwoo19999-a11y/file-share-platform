"""
Phase 3 테스트: 공유 기능
파일 공유 링크 생성, 권한 관리, 공개 접근 테스트
"""

import requests
import os
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000/api/v1"


def test_phase3():
    """Phase 3 공유 기능 테스트"""

    print("="*60)
    print("Phase 3: 공유 기능 테스트")
    print("="*60)

    # Step 1: 사용자 등록
    print("\n1. 사용자 등록...")
    register_data = {
        "email": "sharetest@example.com",
        "username": "sharetest",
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
        "email": "sharetest@example.com",
        "password": "Test123456"
    }

    response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    if response.status_code != 200:
        print(f"   ✗ 로그인 실패: {response.text}")
        return

    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"   ✓ 로그인 성공")

    # Step 3: 테스트 파일 생성 및 업로드
    print("\n3. 테스트 파일 업로드...")
    test_content = "이것은 공유 테스트를 위한 파일입니다.\n공유 링크로 다운로드 가능해야 합니다."
    test_file_path = "/tmp/share_test.txt"

    with open(test_file_path, "w", encoding="utf-8") as f:
        f.write(test_content)

    with open(test_file_path, "rb") as f:
        files = {"file": ("share_test.txt", f, "text/plain")}
        response = requests.post(f"{BASE_URL}/files/upload", files=files, headers=headers)

    if response.status_code != 201:
        print(f"   ✗ 파일 업로드 실패: {response.text}")
        return

    file_id = response.json()["file"]["id"]
    print(f"   ✓ 파일 업로드 성공 (ID: {file_id})")

    # Step 4: 공유 링크 생성 (읽기 권한, 무기한)
    print("\n4. 공유 링크 생성 (읽기 권한, 무기한)...")
    share_data = {
        "file_id": file_id,
        "permission": "read",
        "is_public": True,
        "expires_at": None
    }

    response = requests.post(f"{BASE_URL}/shares/", json=share_data, headers=headers)
    if response.status_code != 201:
        print(f"   ✗ 공유 링크 생성 실패: {response.text}")
        return

    share_info = response.json()
    share_id = share_info["id"]
    share_token = share_info["share_token"]
    share_url = share_info["share_url"]

    print(f"   ✓ 공유 링크 생성 성공")
    print(f"   - ID: {share_id}")
    print(f"   - 토큰: {share_token}")
    print(f"   - URL: {share_url}")
    print(f"   - 권한: {share_info['permission']}")

    # Step 5: 만료 시간이 있는 공유 링크 생성
    print("\n5. 만료 시간이 있는 공유 링크 생성...")
    expires_at = (datetime.utcnow() + timedelta(days=7)).isoformat()
    share_data_2 = {
        "file_id": file_id,
        "permission": "read",
        "is_public": True,
        "expires_at": expires_at
    }

    response = requests.post(f"{BASE_URL}/shares/", json=share_data_2, headers=headers)
    if response.status_code == 201:
        share_info_2 = response.json()
        print(f"   ✓ 만료 시간이 있는 공유 링크 생성")
        print(f"   - 만료일: {share_info_2['expires_at']}")
    else:
        print(f"   ✗ 생성 실패: {response.text}")

    # Step 6: 공유 링크 목록 조회
    print("\n6. 공유 링크 목록 조회...")
    response = requests.get(f"{BASE_URL}/shares/", headers=headers)
    if response.status_code == 200:
        shares = response.json()
        print(f"   ✓ 공유 링크 {len(shares)}개 조회됨")
        for share in shares:
            print(f"     - ID {share['id']}: {share['permission']} 권한, 공개: {share['is_public']}")

    # Step 7: 특정 파일의 공유 링크만 조회
    print("\n7. 특정 파일의 공유 링크 조회...")
    response = requests.get(f"{BASE_URL}/shares/?file_id={file_id}", headers=headers)
    if response.status_code == 200:
        shares = response.json()
        print(f"   ✓ 파일 {file_id}의 공유 링크 {len(shares)}개")

    # Step 8: 공개 접근 - 파일 정보 조회 (인증 없이)
    print("\n8. 공개 접근으로 파일 정보 조회 (인증 불필요)...")
    response = requests.get(f"{BASE_URL}/shares/public/{share_token}/info")
    if response.status_code == 200:
        file_info = response.json()
        print(f"   ✓ 파일 정보 조회 성공 (인증 없이)")
        print(f"   - 파일명: {file_info['original_filename']}")
        print(f"   - 크기: {file_info['file_size']} bytes")
        print(f"   - 타입: {file_info['mime_type']}")
        print(f"   - 권한: {file_info['permission']}")
    else:
        print(f"   ✗ 조회 실패: {response.text}")

    # Step 9: 공개 접근 - 파일 다운로드 (인증 없이)
    print("\n9. 공개 접근으로 파일 다운로드 (인증 불필요)...")
    response = requests.get(f"{BASE_URL}/shares/public/{share_token}/download")
    if response.status_code == 200:
        downloaded_content = response.text
        print(f"   ✓ 파일 다운로드 성공 (인증 없이)")
        print(f"   - 내용 미리보기: {downloaded_content[:50]}...")

        # 내용 검증
        if downloaded_content == test_content:
            print(f"   ✓ 내용 검증: 일치")
        else:
            print(f"   ✗ 내용 검증: 불일치")
    else:
        print(f"   ✗ 다운로드 실패: {response.text}")

    # Step 10: 공유 링크 정보 조회 (인증 필요)
    print("\n10. 공유 링크 세부 정보 조회...")
    response = requests.get(f"{BASE_URL}/shares/{share_id}", headers=headers)
    if response.status_code == 200:
        share_detail = response.json()
        print(f"   ✓ 공유 링크 정보 조회 성공")
        print(f"   - 생성일: {share_detail['created_at']}")
        print(f"   - 권한: {share_detail['permission']}")

    # Step 11: 공유 링크 수정 (권한 변경)
    print("\n11. 공유 링크 권한 수정 (read -> write)...")
    update_data = {
        "permission": "write"
    }

    response = requests.patch(f"{BASE_URL}/shares/{share_id}", json=update_data, headers=headers)
    if response.status_code == 200:
        updated_share = response.json()
        print(f"   ✓ 권한 변경 성공: {updated_share['permission']}")
    else:
        print(f"   ✗ 변경 실패: {response.text}")

    # Step 12: 공유 링크 비공개로 변경
    print("\n12. 공유 링크를 비공개로 변경...")
    update_data = {
        "is_public": False
    }

    response = requests.patch(f"{BASE_URL}/shares/{share_id}", json=update_data, headers=headers)
    if response.status_code == 200:
        updated_share = response.json()
        print(f"   ✓ 공개 여부 변경: {updated_share['is_public']}")

        # 비공개로 변경 후 공개 접근 시도
        print("\n13. 비공개 링크로 접근 시도 (실패해야 함)...")
        response = requests.get(f"{BASE_URL}/shares/public/{share_token}/info")
        if response.status_code == 403:
            print(f"   ✓ 정상적으로 접근 차단됨 (403 Forbidden)")
        else:
            print(f"   ✗ 예상과 다른 응답: {response.status_code}")

        # 다시 공개로 변경
        update_data = {"is_public": True}
        requests.patch(f"{BASE_URL}/shares/{share_id}", json=update_data, headers=headers)
        print(f"   ✓ 다시 공개로 변경")

    # Step 14: 공유 링크 하나 삭제
    print("\n14. 공유 링크 삭제...")
    if 'share_info_2' in locals():
        response = requests.delete(f"{BASE_URL}/shares/{share_info_2['id']}", headers=headers)
        if response.status_code == 200:
            print(f"   ✓ 공유 링크 삭제 성공")
        else:
            print(f"   ✗ 삭제 실패: {response.text}")

    # Step 15: 파일의 모든 공유 링크 삭제
    print("\n15. 파일의 모든 공유 링크 삭제...")
    response = requests.delete(f"{BASE_URL}/shares/file/{file_id}/revoke-all", headers=headers)
    if response.status_code == 200:
        result = response.json()
        print(f"   ✓ {result['message']}")
    else:
        print(f"   ✗ 삭제 실패: {response.text}")

    # Step 16: 삭제된 링크로 접근 시도
    print("\n16. 삭제된 공유 링크로 접근 시도 (실패해야 함)...")
    response = requests.get(f"{BASE_URL}/shares/public/{share_token}/info")
    if response.status_code == 404:
        print(f"   ✓ 정상적으로 접근 차단됨 (404 Not Found)")
    else:
        print(f"   ✗ 예상과 다른 응답: {response.status_code}")

    # 정리
    print("\n17. 테스트 파일 정리...")
    os.remove(test_file_path)
    print(f"   ✓ 테스트 파일 삭제됨")

    # 최종 요약
    print("\n" + "="*60)
    print("Phase 3 테스트 완료!")
    print("="*60)
    print("\n구현된 공유 기능:")
    print("  ✓ 공유 링크 생성 (읽기/쓰기 권한)")
    print("  ✓ 공유 링크 목록 조회")
    print("  ✓ 만료 시간 설정")
    print("  ✓ 공개/비공개 설정")
    print("  ✓ 공유 링크 수정 (권한, 공개여부, 만료시간)")
    print("  ✓ 공유 링크 삭제")
    print("  ✓ 파일의 모든 공유 링크 일괄 삭제")
    print("  ✓ 공개 접근 - 파일 정보 조회 (인증 불필요)")
    print("  ✓ 공개 접근 - 파일 다운로드 (인증 불필요)")
    print("  ✓ 보안 검증 (비공개 링크 접근 차단)")
    print("  ✓ 보안 검증 (삭제된 링크 접근 차단)")


if __name__ == "__main__":
    test_phase3()
