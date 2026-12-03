# 同一台機器接著跑下一段前清場：遠端程式假設全新機器（git clone 不能撞名、8188 埠不能被佔）
# 12-03 修：舊版 pkill -f 'main.py --listen' 會配到執行這行的 sh 自己，把自己殺掉，
#   後面的 rm 從沒跑過，卻因為只查程式不查資料夾而印 CLEANUP_OK（bf16 git clone 回 128 的真因）。
#   改用 [.] 讓樣式配不到自己，並把「資料夾還在」也算沒清乾淨。
import os, signal, subprocess
signal.alarm(0)
subprocess.run("pkill -f 'main[.]py --listen' ; sleep 3", shell=True)
subprocess.run("rm -rf /content/ComfyUI /content/hf /content/shot01_* /content/comfy.log /content/times.json /content/lora_warnings.txt", shell=True)
left = subprocess.run("pgrep -fa 'main[.]py --listen' || true", shell=True, capture_output=True, text=True).stdout.strip()
if os.path.exists("/content/ComfyUI"):
    left += " /content/ComfyUI 還在"
print("CLEANUP_OK" if not left else "CLEANUP_LEFT=" + left, flush=True)
