# 產生 test_cleanup_remote.py：在 Colab CPU 機器上重現舊版清場的病，並驗證新版有修好
# 兩支清場程式原封不動嵌入（讀本機檔），用 exec 在同一個 Python 程序裡跑，跟 colab exec 一樣
import json, pathlib
OLD = pathlib.Path("D:/Temp/claude/g4_prec_1121/grab/cleanup.py").read_text(encoding="utf-8")
NEW = pathlib.Path("D:/Temp/claude/g4_prec_face_1203/grab/cleanup.py").read_text(encoding="utf-8")

body = r'''
import os, subprocess, time, json
OLD = json.loads(%s)
NEW = json.loads(%s)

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
    print("=== %%s 清場前 ===" %% name, state(p), flush=True)
    try:
        exec(code, {"__name__": "__main__"})
    except BaseException as e:
        print("例外:", repr(e), flush=True)
    time.sleep(1)
    s = state(p)
    print("=== %%s 清場後 ===" %% name, s, flush=True)
    # 模擬下一支第一步
    rc = subprocess.run("cd /content && git clone -q --depth 1 https://github.com/comfyanonymous/ComfyUI ComfyUI", shell=True).returncode
    print("=== %%s 之後 git clone 結束碼 = %%d ===" %% (name, rc), flush=True)
    subprocess.run("pkill -9 -f 'main[.]py --listen'; rm -rf /content/ComfyUI /content/hf", shell=True)
    time.sleep(1)
print("TEST_DONE", flush=True)
''' % (json.dumps(json.dumps(OLD)), json.dumps(json.dumps(NEW)))

out = pathlib.Path(__file__).with_name("test_cleanup_remote.py")
out.write_text(body, encoding="utf-8")
compile(body, str(out), "exec")
print("寫好", out, len(body))
