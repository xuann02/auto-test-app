# General Mandates
- **Language:** Luôn luôn phản hồi bằng tiếng Việt.

# Project Overview: Maestro Mobile UI Automation

This project is a **Maestro-based** mobile UI automation suite designed to test multiple education and exam preparation applications. It utilizes a modular structure to run common test flows across various app IDs for both Android and iOS.

## Core Technologies
- **[Maestro](https://maestro.mobile.dev/):** The primary UI automation framework using YAML-based flows.
- **JavaScript:** Used for complex logic, such as app ID iteration, data randomization, and conditional branching within Maestro flows.

## Architecture & Structure
- **Entry Points:**
    - `main.yaml`: The primary entry point for running the test suite. It manages the loop that iterates through different applications.
    - `appModul.yaml`: Orchestrates the sequence of test modules to be executed for each application.
- **App Configuration:**
    - `appAndroid.js`: Contains a list of Android `appId`s and logic to iterate through them.
    - `appiOS.js`: Contains a list of iOS `appId`s and iteration logic.
- **Test Modules (`app/`):**
    Organized by feature, containing YAML flows and supporting JS scripts:
    - `Arena/`, `Audio/`, `Daily/`, `Diagnostic/`, `Final/`, `Login/`, `Onboarding/`, `Passing/`, `Practice/`, `Study/`, `Token/`.
    - **Naming Convention:** Test cases are typically named `TC01.yaml`, `TC02.yaml`, etc.
- **Support Scripts:**
    - `randomAnswer.js`, `randomQuestion.js`, `check_stop.js`: Helper scripts for dynamic test behavior.

## Building and Running

### Prerequisites
- [Maestro CLI](https://maestro.mobile.dev/getting-started/installing-maestro) installed.
- An Android Emulator or iOS Simulator (or physical device) connected.

### Chạy test đơn lẻ
```bash
# Chạy toàn bộ suite
maestro test main.yaml

# Chạy 1 module cụ thể
maestro test app/Daily/TC01.yaml

# Chạy 1 app cụ thể trên 1 device
python3 maestro_guardian.py <APP_ID> <DEVICE_ID>
```

### Chạy test song song trên 2 thiết bị

#### Android
```bash
# Yêu cầu: 2 emulator đang chạy (emulator-5554, emulator-5556)
python3 parallel_executor.py android
```

#### iOS
```bash
# Bước 1: Boot 2 iOS Simulator
xcrun simctl boot "iPhone 17 Pro"    # UDID: C75D845E-86F9-4A83-8319-F551940E0F8C
xcrun simctl boot "iPhone 17"        # UDID: FA967AD8-27AE-4EA6-B819-2885CD919D57

# Bước 2: Xác nhận 2 simulator đã booted
xcrun simctl list devices booted

# Bước 3: Chạy test song song
python3 parallel_executor.py ios
```

#### Cấu hình thiết bị iOS
Nếu dùng simulator khác, sửa UDID trong `parallel_executor.py`:
```python
IOS_DEVICE_1 = "<UDID_SIMULATOR_1>"
IOS_DEVICE_2 = "<UDID_SIMULATOR_2>"
```
Lấy UDID bằng lệnh: `xcrun simctl list devices booted`

#### Lưu ý quan trọng khi chạy song song iOS
- Mỗi instance Maestro cần **3 thứ khác nhau**: `--device` (UDID), `--port` (gRPC port), `--driver-host-port` (XCTest driver port)
- `maestro_guardian.py` tự động phát hiện iOS/Android dựa trên format device ID và cấu hình port phù hợp
- Nếu gặp lỗi `"only one gesture can be performed at a time"` → kiểm tra lại port chưa bị trùng

#### Phân chia app giữa 2 thiết bị
- Danh sách app iOS được chia đều trong `parallel_executor.py`: `IOS_APPS_DEVICE_1` (33 apps) và `IOS_APPS_DEVICE_2` (33 apps)
- Danh sách app Android: `APPS_DEVICE_1` và `APPS_DEVICE_2`
- Có thể điều chỉnh số lượng app mỗi thiết bị tùy theo nhu cầu

### Key Commands
- **Clear App State:** `- clearState: ${output.appId}` (used in `main.yaml`)
- **Launch App:** `- launchApp: { appId: ${output.appId} }`
- **Run Script:** `- runScript: scriptName.js`
- **Run Sub-flow:** `- runFlow: folder/flowName.yaml`

## Development Conventions
- **Modularization:** Prefer breaking down complex flows into smaller, reusable YAML files.
- **Dynamic Logic:** Use JavaScript for data randomization or whenever complex conditional branching is required.
- **State Management:** Use `output` variables in JS scripts to pass data back to Maestro YAML flows.
- **Assertions:** Use `assertVisible`, `assertNotVisible` to verify UI states before performing actions.
- **Navigation:** Standard navigation typically starts with `tapOn: [Tab Name]` or `tapOn: [Menu Item]`.
