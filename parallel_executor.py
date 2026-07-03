import subprocess
import threading
import time
import os
import sys

# ================= CONFIGURATION =================
# --- ANDROID ---
APPS_DEVICE_1 = [ 
    "com.sima.nce",
    "com.sima.mblextest",
    "com.sima.ptce",
    "com.sima.pl300",
    "com.sima.nasmcpt",
    "com.sima.wonderlic"
    
    
]

APPS_DEVICE_2 = [
    
 
    "com.sima.pl300"
  
   
   
]

DEVICE_1 = "emulator-5554"
DEVICE_2 = "emulator-5556"

# --- iOS ---
IOS_APPS_DEVICE_1 = [
    "com.abc.ccna"
    # "com.abc.cen", "com.abc.comptiasecurityplus", "com.abc.naplex",
    # "com.abc.hvac", "com.abc.parapro", "com.abc.journeymanelectriciantest",
    # "com.abc.wonderlic", "com.abc.cpa", "com.abc.nate",
    # "com.abc.cna", "com.abc.comptiaitf", "com.abc.drivingtheoryuk",
    # "com.abc.part", "com.abc.ceh", "com.abc.maf",
    # "com.abc.tabe", "com.abc.apsychology", "com.abc.pert",
    # "com.abc.g1test", "com.abc.servsafee", "com.abc.fsc",
    # "com.abc.phrtest", "com.abc.cdltest", "com.abc.sie",
    # "com.abc.nclexrntest", "com.abc.hisettest", "com.abc.accuplacertest",
    # "com.abc.chspe", "com.abc.mblextest", "com.abc.cissptest",
    # "com.abc.tsi", "com.abc.ccsp", "com.abc.vtne",
]

IOS_APPS_DEVICE_2 = [
    "com.abc.cna"
    # "com.abc.hesia2test", "com.abc.pl300", "com.abc.comptianetworkplus",
    # "com.abc.nasmcpt", "com.abc.nswdkt", "com.abc.asvabtest",
    # "com.abc.pccn", "com.abc.gretest", "com.abc.ccat",
    # "com.abc.cbest", "com.abc.gedtest", "com.abc.comptiacysa",
    # "com.abc.realestatelicense", "com.abc.epa", "com.abc.tasc",
    # "com.abc.apush", "com.abc.comptiaaplus", "com.abc.dmvtest",
    # "com.abc.ase", "com.abc.cfa", "com.abc.pmptest",
    # "com.abc.ptce", "com.abc.phlebotomy", "com.abc.emtbtest",
    # "com.abc.nmls", "com.abc.teastest", "com.abc.cast",
    # "com.abc.paramedic", "com.abc.capm", "com.abc.cpce",
    # "com.abc.awscp", "com.abc.aws",
]

IOS_DEVICE_1 = "C75D845E-86F9-4A83-8319-F551940E0F8C"
IOS_DEVICE_2 = "FA967AD8-27AE-4EA6-B819-2885CD919D57"

# Lấy đường dẫn tuyệt đối của file maestro_guardian.py nằm cùng thư mục với script này
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
GUARDIAN_PATH = os.path.join(SCRIPT_DIR, "maestro_guardian.py")
# =================================================

def run_apps_on_device(device_id, app_list):
    """Chạy lần lượt các app trong danh sách trên một thiết bị cụ thể."""
    for app_id in app_list:
        print(f"\n[MANAGER] >>> Bắt đầu test {app_id} trên {device_id}...")
        
        # Sử dụng python3 + đường dẫn tuyệt đối đến file guardian
        cmd = f"python3 \"{GUARDIAN_PATH}\" {app_id} {device_id}"
        
        try:
            # Chạy và đợi cho đến khi hoàn thành
            subprocess.run(cmd, shell=True, check=True)
        except subprocess.CalledProcessError:
            print(f"[MANAGER] ❌ Lỗi khi chạy {app_id} trên {device_id}. Tiếp tục app tiếp theo...")
        
        print(f"[MANAGER] <<< Kết thúc test {app_id} trên {device_id}.")
        time.sleep(3)

if __name__ == "__main__":
    # Xác định platform từ tham số dòng lệnh: python3 parallel_executor.py [android|ios]
    platform = sys.argv[1].lower() if len(sys.argv) > 1 else "android"

    if platform == "ios":
        print("🚀 Khởi chạy hệ thống test song song trên 2 thiết bị iOS...")
        print(f"📂 Guardian path: {GUARDIAN_PATH}")
        print(f"📱 iOS Device 1 ({IOS_DEVICE_1}): {len(IOS_APPS_DEVICE_1)} apps")
        print(f"📱 iOS Device 2 ({IOS_DEVICE_2}): {len(IOS_APPS_DEVICE_2)} apps")

        thread1 = threading.Thread(target=run_apps_on_device, args=(IOS_DEVICE_1, IOS_APPS_DEVICE_1))
        thread2 = threading.Thread(target=run_apps_on_device, args=(IOS_DEVICE_2, IOS_APPS_DEVICE_2))
    else:
        print("🚀 Khởi chạy hệ thống test song song trên 2 thiết bị Android...")
        print(f"📂 Guardian path: {GUARDIAN_PATH}")
        print(f"📱 Device 1 ({DEVICE_1}): {len(APPS_DEVICE_1)} apps")
        print(f"📱 Device 2 ({DEVICE_2}): {len(APPS_DEVICE_2)} apps")

        thread1 = threading.Thread(target=run_apps_on_device, args=(DEVICE_1, APPS_DEVICE_1))
        thread2 = threading.Thread(target=run_apps_on_device, args=(DEVICE_2, APPS_DEVICE_2))

    thread1.start()
    thread2.start()

    thread1.join()
    thread2.join()

    print("\n✅ TẤT CẢ CÁC THIẾT BỊ ĐÃ HOÀN THÀNH TEST LIST.")
