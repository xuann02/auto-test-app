import subprocess
import sys
import os

def run_command_live(command, prefix="", env=None):
    """
    Chạy lệnh và stream log ra terminal ngay lập tức theo từng ký tự.
    Xử lý tốt các dòng trạng thái của Maestro không có dấu xuống dòng.
    """
    # Ép Python và môi trường không dùng buffer
    os.environ["PYTHONUNBUFFERED"] = "1"
    current_env = env if env else os.environ.copy()
    current_env["PYTHONUNBUFFERED"] = "1"
    
    process = subprocess.Popen(
        command,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=0, # Unbuffered
        env=current_env
    )

    full_output = []
    
    try:
        # In prefix đầu tiên nếu có
        if prefix:
            sys.stdout.write(f"{prefix} ")
            sys.stdout.flush()

        while True:
            # Đọc chính xác 1 ký tự
            char = process.stdout.read(1)
            
            # Nếu không còn ký tự nào và tiến trình đã kết thúc
            if not char and process.poll() is not None:
                break
            
            if char:
                sys.stdout.write(char)
                sys.stdout.flush()
                
                # Nếu gặp dấu xuống dòng, in prefix cho dòng mới
                if char == '\n' and prefix:
                    sys.stdout.write(f"{prefix} ")
                    sys.stdout.flush()
                    
                full_output.append(char)
                
    except Exception as e:
        sys.stdout.write(f"\n[LOGGER ERROR] {e}\n")
    finally:
        process.stdout.close()
        return_code = process.wait()
        
    return return_code, "".join(full_output)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Ví dụ: python3 live_logger.py "maestro test run_once.yaml"
        cmd = sys.argv[1]
        run_command_live(cmd)
    else:
        print("Sử dụng: python3 live_logger.py \"<lệnh_cần_chạy>\"")
