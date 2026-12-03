# colab-gpu-runner

用 Google Colab 命令列租顯示卡、無人跑完一支腳本、成品經雲端硬碟拿回本機。
附一條實際跑通的範例：一張照片 → MiniMax H3 生成有聲短片 → 放大 → 補幀到每秒 48 格。

Rent a Google Colab GPU from the command line, run a script unattended, and pull the outputs back via Google Drive.
Includes a working example: one photo → MiniMax H3 image-to-video (with audio) → SeedVR2 upscale → RIFE 48 fps.

## 檔案

| 檔案 | 做什麼 |
|---|---|
| `check_env.py` | 相容性檢查：這台電腦能不能遙控 Colab 借卡 |
| `colab_login.py` | 兩段式登入 Colab 命令列：先印登入網址，在手機開完把授權碼貼回來即可（電腦不用開瀏覽器） |
| `grab_gpu.sh` | 大卡借不到時用搶的：每輪同時要 4 張，拿到一張就留住、其餘還掉 |
| `cleanup.py` | 搶到的機器要接跑第二支前先清場：停掉 ComfyUI、刪掉資料夾，並確認真的刪了 |
| `tests/test_cleanup_remote.py` | 在 Colab CPU 機器上對照新舊清場寫法（`colab run tests/test_cleanup_remote.py`）；`build_test.py` 是產生它的程式，裡面的路徑是我們本機的，要自己改 |
| `g4_probe.py` | 測試配到的顯卡：型號、記憶體、PyTorch 支不支援、bf16 矩陣乘法速度 |
| `film/build_remote_job.py` | 把起始照片、畫面描述、ComfyUI 流程打包成一支 `remote_job.py` |
| `film/remote_job_template.py` | 在 Colab 機器上跑的本體：裝 ComfyUI、從 Hugging Face 下載模型、依序生成／放大／補幀、上傳雲端硬碟 |
| `film/run_g4.ps1` | 本機啟動器：開機器 → 跑腳本 → 自動釋放 → 從雲端硬碟下載並比對雜湊 |
| `film/download_drive_outputs.ps1` | 依遠端紀錄的檔案清單下載成品，逐檔比對 SHA-256 |

## 需要先裝

- [google-colab-cli](https://pypi.org/project/google-colab-cli/)（指令 `colab`，建議 `uv tool install google-colab-cli`；裝完若提示不在系統路徑可以不理，程式會自己去 `~/.local/bin` 找），需要 Colab 付費方案才有 G4／A100
- [gog](https://github.com/openclaw/gogcli)（Google 雲端硬碟命令列），先用自己的帳號登入
- Python 3.10＋Pillow、PowerShell 7

## 先檢查這台電腦

顯示卡是在 Colab 上借的，**你的電腦不需要顯示卡**。要確認的是遙控工具都裝好：

```powershell
python check_env.py
```

每一項會印「通過／不通過」，不通過的會附修法。不安裝東西、不開機器、不花錢。

## 借哪張卡

| Colab 顯示卡 | 顯存 | 能不能跑 H3 這套 |
|---|---|---|
| G4（RTX PRO 6000 Blackwell） | 96GB | **優先借這張**：實測最快（比 A100 快約 1.6 倍），程式預設就是它 |
| A100 | 80GB 或 40GB | 80GB 可以；**40GB 實測也跑得完**（2026-12，見下方精度比對），要先把 `film/remote_job_template.py` 的 `MIN_VRAM_MB` 預設值 75000 改成 40000，才不會被開機檢查擋下 |
| H100 | 80GB | 顯存夠，未實測 |
| T4／L4 | 16／24GB | 不行，顯存不夠 |

H3 兩段式生成的顯存峰值在 G4 上量到約 52GB；但 2026-12 在 40GB 的 A100 上 int8、bf16 兩版都完整跑完（40GB 上峰值多少沒量）。遠端腳本開機第一步就檢查借到的卡，預設不到 75,000 MiB 會直接停，不會白燒錢。
借 G4／A100 需要 Colab 付費方案。

## 用法

```powershell
# 1. 登入 Colab（只要一次）
$PY = "$env:APPDATA\uv\tools\google-colab-cli\Scripts\python.exe"
& $PY colab_login.py url          # 印出登入網址
& $PY colab_login.py code <授權碼>

# 2. 先試顯卡（約 1 分鐘）
colab run --gpu G4 g4_probe.py

# 3. 打包工作
python film/build_remote_job.py --image start.png --prompt "a woman smiles and waves at the camera" --out-dir ./job

# 4. 先跑不生成的煙霧測試，確認雲端硬碟上傳下載通
pwsh film/run_g4.ps1 -Root ./job -GoogleAccount you@gmail.com -SmokeTest

# 5. 正式跑
pwsh film/run_g4.ps1 -Root ./job -GoogleAccount you@gmail.com
```

成品在 `./job/out/`：`shot01_B.mp4`（生成）、`shot01_C.mp4`（放大 1.5 倍）、`shot01_C_48fps.mp4`（補幀）。

## 實測數字（2026-10，G4＝RTX PRO 6000 Blackwell 96GB）

- bf16 矩陣乘法：G4 約 423 TFLOPS（2026-11-01 用 `g4_probe.py` 重測 422.8，仍相符），A100 80GB 約 268，G4 快約 1.6 倍
- 5 秒一段（768×1344 → 1152×2016、48 格）：開機到釋放約 9～10 分鐘，約 1.2 運算單元
- 10 秒一段：約 17.5 分鐘、2.1 單元；15 秒一段（單段上限 362 格）：約 24 分鐘、3.1～3.4 單元
- 從 Hugging Face 直接下載 7 個模型約 3 分鐘，比從雲端硬碟複製（約 22 分鐘）快很多
- 運算單元費率與方案會變，以 `colab usage` 實際讀數為準

## 大卡借不到：用搶的

G4／A100 熱門時段會一直回 `503 Service Unavailable`。這不是帳號壞掉（同一個帳號借 T4 會成功），是大卡沒空。
一次要一張、要完休息一分鐘，實測 2 小時 26 分、126 次才拿到一張；改成搶演唱會門票的做法後，12 分鐘（14 輪）就拿到：

```bash
bash grab_gpu.sh mygrab 600        # 每輪同時要 G4×2＋A100×2，約 20～30 秒一輪
colab exec -s mygrab-2 -f job.py   # 用印出來的名稱接著跑
colab stop -s mygrab-2             # 用完一定還
```

- 每輪同時開 4 路，誰先拿到就留誰，其餘當場還掉，不會同時付好幾台的錢。
- 等待那幾路時只能 `wait <那幾路的程序編號>`，**不能裸寫 `wait`**，否則會連背景的防睡眠程式一起等，整支卡死不再搶（實際踩過，卡了 6 分鐘沒人發現）。
- 拿到一台想接連跑兩支腳本時，第二支開跑前要清場（停掉 ComfyUI、刪掉 `/content/ComfyUI`）。實測沒清乾淨時第二支的 `git clone` 回 128 直接失敗；換一台新機器重跑就好。
- 搶到的機器只能用 `colab exec` 接著跑，跟下方第 2 條「長任務用 `colab run`」相衝；`colab run` 會自己再借一次卡，等於白搶。2026-12 用 `exec` 跑完 15、18 分鐘各一支，沒斷；但斷線風險仍在，所以讓遠端腳本把成品傳上雲端硬碟並寫完成標記，本機以標記為準。
- `colab exec` 腳本出錯時結束碼仍是 0，要自己看成品或完成標記判斷成功與否。

## 精度比對：int8 跟 bf16 看不出差別（2026-12）

同一張 A100 40GB、同一張起始照片、同一個隨機種子，只換 H3 主模型的精度（文字編碼器、SeedVR2 兩邊都用 int8；2026-12-03 對過兩支遠端腳本更正，原本寫三個都換是錯的）：

| | int8（範本預設） | bf16 |
|---|---|---|
| 生成（30 步＋放大＋重算 10 步） | 7.0 分 | 8.75 分（慢 25%） |
| 整支腳本 | 14.9 分 | 18.0 分（慢 21%） |
| 兩支逐格比（247 格） | 結構相似度 0.961（最差一格 0.954）、雜訊比 38.6 dB | |

肉眼看：構圖、顏色、物件都一樣，只有窗上雨滴的位置不同。所以範本預設用 int8。
限制：只測了一個**沒有人臉**的場景、一個隨機種子；人臉細節最容易受精度影響，要用在人像前建議自己再比一次。

**加測有人臉的場景（2026-12-03）**：正面近臉的女生坐在劇場觀眾席，鏡頭不動，其餘設定同上，兩支都在 A100 40GB：

| | int8 | bf16 |
|---|---|---|
| 生成 | 7.2 分 | 8.8 分（慢 22%） |
| 整支腳本 | 14.7 分 | 17.1 分（慢 17%） |
| 花費 | 2.40 單位 | 2.37 單位 |
| 兩支逐格比 | 整張結構相似度 0.947、雜訊比 35.6 dB；只框臉部 0.943 | |

臉部特寫五個時間點並排看，五官、表情、膚色一樣，看不出哪邊比較好。結論不變：預設用 int8。
仍然只有一個隨機種子、一張臉，換種子或換人不保證一樣。

**同一台機器接跑第二支的坑**：清場指令寫 `pkill -f 'main.py --listen'` 會配到執行這行指令的 shell 自己，把自己殺掉，後面刪資料夾那步沒跑，下一支 `git clone` 撞名失敗（回 128）。要寫成 `pkill -f 'main[.]py --listen'`，清完再確認資料夾真的不見了，不要只查程式在不在。2026-12-03 在 Colab CPU 機器上實測（`tests/test_cleanup_remote.py`，假的 ComfyUI 伺服器＋資料夾）：舊寫法照樣印「清乾淨了」，但資料夾還在，下一步 `git clone` 回 128；新寫法資料夾刪掉、`git clone` 回 0。CPU 機器沒扣到運算單元。

## 踩過的坑

1. **殘留機器會一直計費。** 看管的本機程序一斷，雲端機器不會自己關。跑完一定 `colab sessions` 看一次，有殘留用 `colab stop -s <名稱>`。
2. **長任務用 `colab run`，不要 `colab new`＋`exec`。** 後者容易在送第一行前就斷線。
3. **成品走雲端硬碟，不要用 base64 印回紀錄檔。** 印回一支幾十 MB 的影片要數十分鐘，而且機器一直在計費。
4. **格數要是 17 的倍數加 5**（124、243、362），否則節點會自動往上對齊。
5. **ComfyUI 流程嵌進 Python 要包成字串再 `json.loads`**，直接貼 JSON 會因 `true/false/null` 出錯。
6. **雲端硬碟權杖一小時過期**，所以範本在生成完、上傳前才換新權杖。
7. 遠端腳本自帶 70 分鐘硬逾時，留 5 分鐘給 `colab run` 釋放機器。
8. **Windows 請固定用 google-colab-cli 0.7.4，並修補一個檔。** 2026-11-01 實測：0.7.5 在 Windows 上機器開好、一跑腳本就斷線（`WebSocketConnectionClosedException: socket is already closed`），連試兩次都一樣；0.7.4 原版則一啟動就因 `import termios`（Linux 才有）失敗。做法：
   ```powershell
   uv tool install --python 3.12 google-colab-cli==0.7.4 --force
   ```
   再打開 `%APPDATA%\uv\tools\google-colab-cli\Lib\site-packages\colab_cli\console.py`，把 `import termios`、`import tty` 各改成：
   ```python
   try:
       import termios
   except ImportError:
       termios = None
   ```
   只影響 `console`／`ssh` 的鍵盤轉送，`run`／`sessions`／`stop`／`usage` 都正常。重裝或升級會蓋掉這個修補。
9. **關掉自動檢查更新**：在 `~/.config/colab-cli/settings.json` 寫 `{"enable_update_check": false}`，免得新版提示混進輸出，或被提示誘導升到 0.7.5。

## 模型與授權

範例用到的模型與外掛都從原作者處下載，請各自遵守其授權：
MiniMax H3（Comfy-Org）、SeedVR2、LBH-123-AI latent upscaler、fal Realism-People LoRA、prithivMLmods Facial-Realism LoRA、ComfyUI-Frame-Interpolation（RIFE）。

本倉庫程式碼採 MIT 授權。
