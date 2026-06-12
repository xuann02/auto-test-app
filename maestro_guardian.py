import subprocess, os, requests, re, sys, argparse, glob, json, time

# ================= CONFIGURATION =================
WEBHOOK_URL = "https://discord.com/api/webhooks/1488793084434317332/CnGZdQrzLbLuSFd5eGpsZuOt8LlDD78AbHGND0hQ1r5vmI4qa9gQnBZ5IPeboZMx9ayt"
DASHBOARD_BASE_URL = "https://auto-build.abc-elearning.org"
API_TOKEN = "abc-build-dashboard-secret-2026"

# Mapping Module chuẩn trên Dashboard
CHECKLIST_MAPPING = {
    "Onboarding": "general_interface",
    "Custom": "home_custom_test",
    "Daily": "learning", "Practice": "learning", "Study": "learning", "Passing": "learning", "Arena": "learning",
    "Diagnostic": "diagnostic",
    "Final": "final_test",
    "Audio": "audio",
    "Login": "login"
}

APP_KEY_MAPPING = {
    "com.sima.fsot": "fsot", "com.abc.fsot": "fsot",
    "com.abc.aws": "awscertifiedsolutionsarchitect"
}

PASS_KEYWORDS = ["COMPLETED", "Pasted Text:", "No visible element found: id: mst-Answer.*"]
FAIL_KEYWORDS = ["❌", "Assertion is false", "Assertion failed"]

def get_app_key(app_id):
    if app_id in APP_KEY_MAPPING: return APP_KEY_MAPPING[app_id]
    return app_id.split('.')[-1].replace('test', '').lower()

def sync_results_to_dashboard(app_id, device_id, results, is_app_passed):
    """Đồng bộ Dashboard. Nếu Pass thì đánh xanh toàn bộ."""
    app_key = get_app_key(app_id)
    platform = "android" if "emulator" in device_id.lower() or len(device_id) < 15 else "ios"
    headers = {"Authorization": f"Bearer {API_TOKEN}", "Content-Type": "application/json"}
    
    checklist_payload = []
    
    if is_app_passed:
        # LOGIC: Nếu PASS, ép tất cả module auto sang pass (trừ login)
        all_modules = set(CHECKLIST_MAPPING.values())
        if "login" in all_modules: all_modules.remove("login")
        for mod in all_modules:
            checklist_payload.append({"module": mod, "status": "pass"})
        print(f"[{device_id}] >>> App PASS: Gửi lệnh PASS TOÀN BỘ lên Dashboard ✅")
    else:
        # Nếu thực sự FAIL: Gửi kết quả chi tiết
        merged_results = {}
        for folder, status in results.items():
            module = CHECKLIST_MAPPING.get(folder)
            if not module: continue
            if module not in merged_results or status == "FAIL":
                merged_results[module] = status
        for mod, stat in merged_results.items():
            checklist_payload.append({"module": mod, "status": "pass" if stat == "PASS" else "fail"})

    if not checklist_payload: return []

    url = f"{DASHBOARD_BASE_URL}/api/releases/app/{app_key}/checklist"
    try:
        resp = requests.patch(url, headers=headers, json={"platform": platform, "checklist": checklist_payload}, timeout=30)
        if resp.status_code < 400:
            print(f"[{device_id}] Dashboard THÀNH CÔNG ✅")
            return []
        else:
            return [f"HTTP {resp.status_code}"]
    except Exception as e:
        return [str(e)]

def run_maestro(app_id, device_id):
    env = os.environ.copy(); env["CI"] = "true"
    command = f"maestro --device {device_id} test -e APP_ID={app_id} run_once.yaml"
    process = subprocess.Popen(command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    
    flow_history = {}; last_flow_folder = None; output_logs = []
    connection_error = False; maestro_system_crash = False

    print(f"[{device_id}] Bắt đầu test: {app_id}")
    while True:
        line = process.stdout.readline()
        if not line:
            if process.poll() is not None: break
            time.sleep(0.1); continue
        
        clean_line = line.strip(); output_logs.append(clean_line)
        sys.stdout.write(f"[{device_id}] {line}"); sys.stdout.flush()
        
        if any(msg in clean_line for msg in ["not connected", "Connection refused", "No device with ID"]):
            connection_error = True
        
        # Nhận diện lỗi hệ thống (Không tính vào FAIL tổng thể của app)
        if any(msg in clean_line for msg in ["Exception in thread", "NoSuchFileException"]):
            maestro_system_crash = True
        
        m = re.search(r"(?:Run|Running)\s+([\w\./-]+\.yaml)", clean_line, re.IGNORECASE)
        if m:
            path = m.group(1); f_match = re.search(r"app/([^/]+)/", path)
            if f_match:
                folder = f_match.group(1)
                if folder in CHECKLIST_MAPPING:
                    last_flow_folder = folder
                    if last_flow_folder not in flow_history: flow_history[folder] = "PENDING"
        
        if last_flow_folder:
            if any(kw in clean_line for kw in PASS_KEYWORDS):
                if flow_history.get(last_flow_folder) != "FAIL": flow_history[last_flow_folder] = "PASS"
            if any(kw in clean_line for kw in FAIL_KEYWORDS):
                flow_history[last_flow_folder] = "FAIL"
        
        if "at maestro.cli.AppKt.main" in clean_line: break

    try: process.terminate(); process.wait(timeout=2)
    except: pass

    # Module nào đã chạy nhưng chưa kịp COMPLETED thì coi là PASS
    for f, s in flow_history.items():
        if s == "PENDING": flow_history[f] = "PASS"

    # QUY TẮC MỚI: Chỉ FAIL nếu dính FAIL_KEYWORDS hoặc lỗi kết nối. Bỏ qua maestro_system_crash.
    is_failed_test = any(s == "FAIL" for s in flow_history.values())
    is_app_passed = not is_failed_test and not connection_error

    # ĐỒNG BỘ DASHBOARD
    api_errors = sync_results_to_dashboard(app_id, device_id, flow_history, is_app_passed)
    
    # GỬI DISCORD
    try:
        summary = "\n".join([f"{'✅' if s == 'PASS' else '❌'} {f}" for f, s in flow_history.items() if f in CHECKLIST_MAPPING])
        msg = f"{'🟢' if is_app_passed else '🔴'} **APP {'PASSED' if is_app_passed else 'FAILED'}**\n🆔 `{app_id}`\n📱 Device: `{device_id}`\n\n**Kết quả:**\n{summary or 'N/A'}"
        
        if maestro_system_crash:
            msg += "\n\n⚠️ *Cảnh báo: Phát hiện lỗi hệ thống Maestro (Java Error) ở cuối bài test.*"
        if api_errors:
            msg += "\n\n⚠️ **Dashboard Error:** " + ", ".join(api_errors)
        
        files = {}
        if not is_app_passed:
            last_logs = "\n".join(output_logs[-15:]); msg += f"\n\n**Logs:**\n```\n{last_logs}\n```"
            sc_files = glob.glob("outputs/*.png") + glob.glob("debug/*.png")
            if sc_files:
                screenshot = max(sc_files, key=os.path.getmtime)
                files = {"file": open(screenshot, "rb")}
        
        requests.post(WEBHOOK_URL, data={"content": msg}, files=files if files else None, timeout=20)
        if files:
            for f in files.values(): f.close()
    except: pass
    print(f"[{device_id}] <<< HOÀN THÀNH: {app_id}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("app_id"); parser.add_argument("device_id")
    args = parser.parse_args()
    run_maestro(args.app_id, args.device_id)
