# 世界風景生成器

雙擊 `開始.bat` 會從 Skógafoss 開始。按 **Tab** 打開地點清單，雙擊項目或選取後按 Enter。想走完整張地圖，請選「新竹」下的「國立清華大學」、「清交小徑」或「國立陽明交通大學」。另有獨立的「清華大學與交通大學」場景。

## 在新竹散步

新竹市和新竹縣共用一張地圖，沿途分區載入。現有場景索引列出 426 格，每格邊長 2,048 公尺，另有 90 個可選位置。可以從清大沿清交小徑走到交大，再往市區或山區走。想直接看別處，可用 Tab 選新竹火車站或南寮漁港。

兩校的建築設有可探索的室內空間。先在地面找入口，進樓後找樓梯或電梯。一般市街建物主要呈現外觀。逐棟能否從路邊走到頂樓再返回，仍須按版本實測。

| 操作 | 用途 |
|---|---|
| W、A、S、D 或方向鍵，移動滑鼠 | 移動、轉頭 |
| 按住 Shift 或快速連按兩次前進 | 加速 |
| 滾輪 | 調整速度，0.25 至 8 倍 |
| Space | 跳躍，飛行時上升 |
| F、Ctrl | 切換飛行、飛行時下降 |
| 電梯內按數字鍵 | 選停靠樓層，0 代表 10 樓 |
| PageUp、PageDown | 在電梯內往上、往下一站 |
| Q、E 或 Z、X | 調早、調晚時間，或切換月份 |
| 減號、等號、R | 調暗、調亮、重設光線 |
| C | 輪換晴時多雲、晴朗、多雲、陰天、有霧 |
| 按住滑鼠右鍵滾動滾輪 | 調整焦距，約 18 至 135 mm |
| V | 切換流暢、高、截圖。截圖模式下請停住，讓畫面累積取樣 |
| P | 拍照，存到系統「圖片」下的「世界風景」 |
| Esc | 放開滑鼠，再按一次離開 |

步行或跑步時，若前方和頭頂空間足夠，角色會嘗試跨上不超過 30 公分的高低差。

## 從命令列建置

以下指令在本專案根目錄執行，使用現有的 Windows Python 虛擬環境。建置時可能需要連網取得地圖、影像及高程資料。共用材質和植物可用下列指令建立。

```bat
.venv\Scripts\python.exe -X utf8 -m worldgen materials
.venv\Scripts\python.exe -X utf8 -m worldgen plants
```

**整張新竹地圖**首次須列出縣市。中斷後可重跑第一行，沿用仍有效的完成格。第二行強制重做涵蓋新竹市的格子，邊界格可能跨縣市。第三行指定重做三格，負數座標請保留等號和引號。

```bat
.venv\Scripts\python.exe -X utf8 -m worldgen region 新竹 新竹市 新竹縣
.venv\Scripts\python.exe -X utf8 -m worldgen region 新竹 --only 新竹市 --force
.venv\Scripts\python.exe -X utf8 -m worldgen region 新竹 --squares="-8,-6;-8,-7;-7,-6"
```

建置中間資料在 `data/regions/新竹/`，遊戲讀取 `data/scenes/新竹/`。重建獨立校園場景不會同步更新整張地圖。

若已清除 `data/maps/taiwan.osm.pbf`，日後為新區域裁切台灣離線地圖時，需重新下載該檔。`worldgen maps` 接受本機檔案路徑與西、南、東、北四個邊界值（以逗號分隔）。

**單一景點**可以用地名或經緯度建立。遇到同名地點，建議用座標。最後兩行分別重建既有景點的樹木、建物與地標。重新啟動遊戲後按 Tab 選取。

```bat
.venv\Scripts\python.exe -X utf8 -m worldgen build "Skógafoss"
.venv\Scripts\python.exe -X utf8 -m worldgen build "24.143, 121.272"
.venv\Scripts\python.exe -X utf8 -m worldgen trees skogafoss
.venv\Scripts\python.exe -X utf8 -m worldgen models skogafoss
```

## 哪些地方是推估的？

- 地形、道路和建物輪廓取自可用的高程、地圖與測繪資料。解析度、缺漏與年代差異都可能影響位置、坡度、河道及通行。
- 建物高度可能來自測繪或模型估算。例如鐘樓模型採用約 66 公尺，不能當作實測高度。外牆細節、店名和招牌可能是虛構的。
- 校園的房間配置、樓梯、家具多依建築用途生成，不宜用來找現實中的教室或出口。植栽、光線和天氣也經模擬。遊戲照片是渲染畫面。
- 各場景的 `credits.csv` 列出來源與授權資訊。一般景點另可查看 `report.html` 與 `scene.json`。公開散布前請另核對模型、素材及國土測繪中心資料的使用條款，尤其是 SegFormer 的非商業使用限制。

## 專案位置

`worldgen/` 產生場景，`worldgen/landmarks/` 放置地標模型，`godot/` 是遊戲專案，`tests/` 是測試。第三階段的取景說明見 [畫面導覽](shots/stage3/README.md)，交接狀態見 [工作紀錄](pause/README.md)。
