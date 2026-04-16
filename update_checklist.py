import requests
import sys
import json

def update_checklist(app_id, module, status):
    # Mapping app_id sang app_name (ví dụ: com.sima.asvab -> asvab)
    # Tạm thời lấy phần cuối của app_id làm app_name, hoặc bạn có thể tùy chỉnh thêm mapping ở đây
    app_name = app_id.split('.')[-1].replace('test', '')
    
    url = f"https://hiepnxs-mac-mini.tailb780ce.ts.net/api/releases/app/{app_name}/checklist"
    token = "abc-build-dashboard-secret-2026"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "checklist": [
            {
                "module": module,
                "status": status
            }
        ]
    }
    
    try:
        response = requests.patch(url, headers=headers, json=payload, timeout=10)
        response.raise_for_status()
        print(f"✅ Updated checklist for {app_name}: {module} -> {status}")
    except Exception as e:
        print(f"❌ Failed to update checklist for {app_name}: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Details: {e.response.text}")

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python3 update_checklist.py <app_id> <module> <status>")
        sys.exit(1)
    
    app_id = sys.argv[1]
    module = sys.argv[2]
    status = sys.argv[3]
    
    update_checklist(app_id, module, status)
