
import os, subprocess, time, json
OLD = json.loads("\"# \\u540c\\u4e00\\u53f0\\u6a5f\\u5668\\u63a5\\u8457\\u8dd1\\u4e0b\\u4e00\\u6bb5\\u524d\\u6e05\\u5834\\uff1a\\u9060\\u7aef\\u7a0b\\u5f0f\\u5047\\u8a2d\\u5168\\u65b0\\u6a5f\\u5668\\uff08git clone \\u4e0d\\u80fd\\u649e\\u540d\\u30018188 \\u57e0\\u4e0d\\u80fd\\u88ab\\u4f54\\uff09\\nimport signal, subprocess\\nsignal.alarm(0)\\nsubprocess.run(\\\"pkill -f 'main.py --listen' ; sleep 3 ; rm -rf /content/ComfyUI /content/hf /content/shot01_* /content/comfy.log /content/times.json /content/lora_warnings.txt\\\", shell=True)\\nleft = subprocess.run(\\\"pgrep -fa 'main[.]py --listen' || true\\\", shell=True, capture_output=True, text=True).stdout.strip()\\nprint(\\\"CLEANUP_OK\\\" if not left else \\\"CLEANUP_LEFT=\\\" + left, flush=True)\\n\"")
NEW = json.loads("\"# \\u540c\\u4e00\\u53f0\\u6a5f\\u5668\\u63a5\\u8457\\u8dd1\\u4e0b\\u4e00\\u6bb5\\u524d\\u6e05\\u5834\\uff1a\\u9060\\u7aef\\u7a0b\\u5f0f\\u5047\\u8a2d\\u5168\\u65b0\\u6a5f\\u5668\\uff08git clone \\u4e0d\\u80fd\\u649e\\u540d\\u30018188 \\u57e0\\u4e0d\\u80fd\\u88ab\\u4f54\\uff09\\n# 12-03 \\u4fee\\uff1a\\u820a\\u7248 pkill -f 'main.py --listen' \\u6703\\u914d\\u5230\\u57f7\\u884c\\u9019\\u884c\\u7684 sh \\u81ea\\u5df1\\uff0c\\u628a\\u81ea\\u5df1\\u6bba\\u6389\\uff0c\\n#   \\u5f8c\\u9762\\u7684 rm \\u5f9e\\u6c92\\u8dd1\\u904e\\uff0c\\u537b\\u56e0\\u70ba\\u53ea\\u67e5\\u7a0b\\u5f0f\\u4e0d\\u67e5\\u8cc7\\u6599\\u593e\\u800c\\u5370 CLEANUP_OK\\uff08bf16 git clone \\u56de 128 \\u7684\\u771f\\u56e0\\uff09\\u3002\\n#   \\u6539\\u7528 [.] \\u8b93\\u6a23\\u5f0f\\u914d\\u4e0d\\u5230\\u81ea\\u5df1\\uff0c\\u4e26\\u628a\\u300c\\u8cc7\\u6599\\u593e\\u9084\\u5728\\u300d\\u4e5f\\u7b97\\u6c92\\u6e05\\u4e7e\\u6de8\\u3002\\nimport os, signal, subprocess\\nsignal.alarm(0)\\nsubprocess.run(\\\"pkill -f 'main[.]py --listen' ; sleep 3\\\", shell=True)\\nsubprocess.run(\\\"rm -rf /content/ComfyUI /content/hf /content/shot01_* /content/comfy.log /content/times.json /content/lora_warnings.txt\\\", shell=True)\\nleft = subprocess.run(\\\"pgrep -fa 'main[.]py --listen' || true\\\", shell=True, capture_output=True, text=True).stdout.strip()\\nif os.path.exists(\\\"/content/ComfyUI\\\"):\\n    left += \\\" /content/ComfyUI \\u9084\\u5728\\\"\\nprint(\\\"CLEANUP_OK\\\" if not left else \\\"CLEANUP_LEFT=\\\" + left, flush=True)\\n\"")

def setup():
    # 假裝上一支剛跑完：ComfyUI 資料夾在、ComfyUI 伺服器還在跑（命令列含 main.py --listen）
    os.makedirs("/content/ComfyUI", exist_ok=True)
    open("/content/ComfyUI/main.py", "w").write("import time\nwhile True: time.sleep(1)\n")
    os.makedirs("/content/hf", exist_ok=True)
    p = subprocess.Popen(["python3", "main.py", "--listen", "127.0.0.1", "--port", "8188"],
                         cwd="/content/ComfyUI", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    return p

def state(p):
    alive = p.poll() is None
    ls = subprocess.run("pgrep -fa 'main[.]py --listen' || true", shell=True, capture_output=True, text=True).stdout.strip()
    return {"假伺服器還活著": alive, "pgrep": ls, "ComfyUI資料夾還在": os.path.exists("/content/ComfyUI"), "hf資料夾還在": os.path.exists("/content/hf")}

for name, code in (("舊版", OLD), ("新版", NEW)):
    p = setup()
    print("=== %s 清場前 ===" % name, state(p), flush=True)
    try:
        exec(code, {"__name__": "__main__"})
    except BaseException as e:
        print("例外:", repr(e), flush=True)
    time.sleep(1)
    s = state(p)
    print("=== %s 清場後 ===" % name, s, flush=True)
    # 模擬下一支第一步
    rc = subprocess.run("cd /content && git clone -q --depth 1 https://github.com/comfyanonymous/ComfyUI ComfyUI", shell=True).returncode
    print("=== %s 之後 git clone 結束碼 = %d ===" % (name, rc), flush=True)
    subprocess.run("pkill -9 -f 'main[.]py --listen'; rm -rf /content/ComfyUI /content/hf", shell=True)
    time.sleep(1)
print("TEST_DONE", flush=True)
