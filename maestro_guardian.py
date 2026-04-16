import subprocess
import os
import requests
import json
import re
import glob
import shutil
import sys
import argparse
import time
import socket
import hashlib
from datetime import datetime
# ================= CONFIGURATION =================
# 1. Cấu hình Discord Webhook
WEBHOOK_URL = "https://discord.com/api/webhooks/1488793084434317332/CnGZdQrzLbLuSFd5eGpsZuOt8LlDD78AbHGND0hQ1r5vmI4qa9gQnBZ5IPeboZMx9ayt"

# 2. Cấu hình Checklist Mapping (Maestro folder -> API module)
CHECKLIST_MAPPING = {
    "Diagnostic": "diagnostic",
    "Final": "final_test",
    "Login": "login",
    "Audio": "audio",
    "Custom": "home_custom_test",
    "Daily": "learning",
    "Practice": "learning",
    "Study": "learning",
    "Passing": "learning",
    "Onboarding": "general_interface",
    "Arena": "learning"
}

PORT_RANGES = {

# Port ranges cho từng loại
PORT_RANGES = {
    "ios_driver":    (8000, 8499),   # iOS XCTest driver
    "android_driver":(7000, 7499),   # Android driver
    "maestro_grpc":  (9000, 9499),   # iOS Maestro gRPC
}
# =================================================

def is_ios_device(device_id):
    """Kiểm tra thiết bị iOS dựa trên format UUID (ví dụ: C75D845E-86F9-4A83-8319-F551940E0F8C)."""
    return bool(re.match(r'^[A-F0-9]{8}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{12}$', device_id, re.IGNORECASE))

def get_safe_name(device_id):
    """Chuyển ID thiết bị thành tên thư mục hợp lệ."""
    return device_id.replace(":", "_").replace("-", "_").replace(".", "_")

def is_port_free(port):
    """Kiểm tra port có đang trống không."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) != 0

def find_free_port(preferred, port_min, port_max):
    """Tìm port trống: ưu tiên preferred, nếu bị chiếm thì quét tuần tự từ preferred trở đi."""
    if port_min <= preferred <= port_max and is_port_free(preferred):
        return preferred
    for port in range(preferred + 1, port_max + 1):
        if is_port_free(port):
            return port
    for port in range(port_min, preferred):
        if is_port_free(port):
            return port
    raise RuntimeError(f"Không tìm được port trống trong range {port_min}-{port_max}")

def _hash_device_id(device_id, range_size):
    """Hash toàn bộ device_id để phân bố port đều hơn, tránh collision."""
    h = int(hashlib.md5(device_id.encode()).hexdigest(), 16)
    return h % range_size

def get_unique_port(device_id):
    """Tạo port driver duy nhất, tự động tìm port trống nếu bị chiếm."""
    if is_ios_device(device_id):
        port_min, port_max = PORT_RANGES["ios_driver"]
    else:
        port_min, port_max = PORT_RANGES["android_driver"]
    preferred = port_min + _hash_device_id(device_id, port_max - port_min + 1)
    return find_free_port(preferred, port_min, port_max)

def get_maestro_port(device_id):
    """Tạo port gRPC riêng cho Maestro (chỉ cần cho iOS), tự động tìm port trống."""
    port_min, port_max = PORT_RANGES["maestro_grpc"]
    preferred = port_min + _hash_device_id(device_id, port_max - port_min + 1)
    return find_free_port(preferred, port_min, port_max)

def prepare_dirs(device_id):
    """Chuẩn bị các thư mục riêng biệt cho từng thiết bị."""
    safe_name = get_safe_name(device_id)
    output_dir = os.path.abspath(f"outputs/{safe_name}")
    debug_dir = os.path.abspath(f"debug/{safe_name}")
    
    for d in [output_dir, debug_dir]:
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d, exist_ok=True)
    return output_dir, debug_dir

def classify_error(output):
    """Phân loại lỗi dựa trên log output."""
    if "Wait for" in output and "timed out" in output:
        return "⏳ TIMEOUT ERROR", "Hệ thống/Ứng dụng phản hồi chậm."
    elif "Assertion failed" in output or "Assertion error" in output:
        return "🐞 BUG DETECTED", "Điều kiện kiểm tra không khớp (Assertion)."
    elif "Element not found" in output or "Could not find" in output:
        return "🔍 UI/LOCATOR CHANGED", "Không tìm thấy phần tử UI."
    elif "App not installed" in output or "does not exist" in output:
        return "📦 APP NOT FOUND", "AppId không tồn tại trên thiết bị này."
    return "⚠️ UNKNOWN FAILURE", "Lỗi không xác định."

def send_notification(message, image_path=None):
    """Gửi thông báo qua Discord Webhook."""
    if WEBHOOK_URL and "discord.com" in WEBHOOK_URL:
        try:
            requests.post(WEBHOOK_URL, json={"content": message}, timeout=10)
            if image_path and os.path.exists(image_path):
                with open(image_path, 'rb') as f:
                    requests.post(WEBHOOK_URL, files={'file': f}, timeout=10)
            print(f"✅ Đã gửi báo cáo lên Discord.")
        except Exception as e:
            print(f"Lỗi Discord: {e}")

def update_checklist_api(app_id, folder, status):
    """Cập nhật trạng thái checklist lên dashboard."""
    module = CHECKLIST_MAPPING.get(folder)
    if not module:
        return
    
    # Mapping app_id sang app_name (ví dụ: com.sima.asvab -> asvab)
    app_name = app_id.split('.')[-1].replace('test', '')
    url = f"https://hiepnxs-mac-mini.tailb780ce.ts.net/api/releases/app/{app_name}/checklist"
    token = "abc-build-dashboard-secret-2026"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "checklist": [{"module": module, "status": "pass" if status == "PASS" else "fail"}]
    }
    
    try:
        requests.patch(url, headers=headers, json=payload, timeout=10)
        print(f"📡 API: Updated {module} for {app_name} -> {status}")
    except Exception as e:
        print(f"📡 API Error: {e}")

def run_maestro(app_id, device_id):
    output_dir, debug_dir = prepare_dirs(device_id)
    driver_port = get_unique_port(device_id)
    ios = is_ios_device(device_id)

    print(f"🚀 Maestro Guardian - CÔ LẬP HOÀN TOÀN (Sử dụng --driver-host-port):")
    print(f"📱 Thiết bị: {device_id} ({'iOS' if ios else 'Android'})")
    print(f"🆔 App ID: {app_id}")
    print(f"🔌 Driver Port: {driver_port}")

    # 1. Dọn dẹp Maestro cũ trên thiết bị này
    print(f"🧹 Đang dừng Maestro driver cũ trên {device_id}...")
    subprocess.run(f"maestro --device {device_id} stop", shell=True, capture_output=True)
    time.sleep(2)

    # 2. Thiết lập biến môi trường
    env = os.environ.copy()
    if not ios:
        env["ANDROID_SERIAL"] = device_id

    # 3. Xây dựng lệnh Maestro tùy theo platform
    if ios:
        # iOS cần cả --port (gRPC) và --driver-host-port (XCTest driver) khác nhau
        maestro_port = get_maestro_port(device_id)
        print(f"🔌 Maestro gRPC Port: {maestro_port}")
        command = (
            f"maestro --device {device_id} --port {maestro_port} --driver-host-port {driver_port} test "
            f"-e APP_ID={app_id} "
            f"-e DEVICE_ID={device_id} "
            f"--test-output-dir {output_dir} "
            f"--debug-output {debug_dir} "
            f"--flatten-debug-output "
            f"run_once.yaml"
        )
    else:
        # Android chỉ cần --driver-host-port
        command = (
            f"maestro --driver-host-port {driver_port} --device {device_id} test "
            f"-e APP_ID={app_id} "
            f"-e DEVICE_ID={device_id} "
            f"--test-output-dir {output_dir} "
            f"--debug-output {debug_dir} "
            f"--flatten-debug-output "
            f"run_once.yaml"
        )
    
    process = subprocess.Popen(
        command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env
    )

    full_output = []
    flow_results = []
    current_flow_path = None
    passed_notified = False
    
    flow_pattern = re.compile(r"Running\s+(.*\.yaml)")

    while True:
        line = process.stdout.readline()
        if not line: break
        print(f"[{device_id}] {line}", end="")
        full_output.append(line)
        
        flow_match = flow_pattern.search(line)
        if flow_match:
            current_flow_path = flow_match.group(1)
            
        if "✅" in line and current_flow_path:
            flow_name = current_flow_path.split("/")[-1]
            if flow_name not in ["run_once.yaml", "appModul.yaml"]:
                flow_results.append(f"✅ `{flow_name}`: PASS")
                # Lấy folder name từ path (ví dụ: app/Daily/TC01.yaml -> Daily)
                path_parts = current_flow_path.split("/")
                if len(path_parts) >= 2:
                    folder = path_parts[-2]
                    update_checklist_api(app_id, folder, "PASS")
            current_flow_path = None
        elif "❌" in line and current_flow_path:
            flow_name = current_flow_path.split("/")[-1]
            flow_results.append(f"❌ `{flow_name}`: FAILED")
            path_parts = current_flow_path.split("/")
            if len(path_parts) >= 2:
                folder = path_parts[-2]
                update_checklist_api(app_id, folder, "FAIL")
            current_flow_path = None

        if "✅ runFlow appModul.yaml" in line:
            summary = "\n".join(flow_results)
            msg = (
                f"🟢 **APP TEST PASSED**\n"
                f"🆔 **App ID:** `{app_id}`\n"
                f"📱 **Target Device:** `{device_id}`\n"
                f"📊 **Results:**\n{summary}"
            )
            send_notification(msg)
            flow_results = []
            passed_notified = True

    process.wait()
    output_str = "".join(full_output)

    if process.returncode == 0:
        if not passed_notified:
            summary = "\n".join(flow_results) if flow_results else "Tất cả các flow đã PASS."
            msg = (
                f"🟢 **APP TEST PASSED** (Final)\n"
                f"🆔 **App ID:** `{app_id}`\n"
                f"📱 **Target Device:** `{device_id}`\n"
                f"📊 **Results:**\n{summary}"
            )
            send_notification(msg)
    else:
        print(f"\n❌ {device_id} kết thúc với lỗi!")
        category, explanation = classify_error(output_str)
        
        screenshots = glob.glob(f"{debug_dir}/*.png")
        screenshots += glob.glob(f"{output_dir}/*.png")
        latest_screenshot = max(screenshots, key=os.path.getctime) if screenshots else None

        summary = "\n".join(flow_results) if flow_results else "Lỗi xảy ra ngay từ đầu."
        message = (
            f"🔴 **APP TEST FAILED**\n"
            f"🆔 **App ID:** `{app_id}`\n"
            f"📱 **Target Device:** `{device_id}`\n\n"
            f"📊 **Status:**\n{summary}\n\n"
            f"🛑 **Category:** {category}\n"
            f"💡 **Detail:** {explanation}\n"
            f"📝 **Last Log:**\n```\n{''.join(full_output[-5:])}\n```"
        )
        send_notification(message, latest_screenshot)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Maestro Guardian - Parallel runner.")
    parser.add_argument("app_id", help="App Bundle/Package ID")
    parser.add_argument("device_id", help="Device ID (Serial)")
    
    args = parser.parse_args()
    run_maestro(args.app_id, args.device_id)
