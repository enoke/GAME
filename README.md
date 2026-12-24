# 世界風景

輸入地名或座標，用真實地形資料生成可以走動的 3D 場景。

## 開始玩

雙擊 `開始.bat`。

| 按鍵 | 動作 |
|---|---|
| W A S D | 走 |
| Shift，或連按兩下 W | 跑（飛行時為快速飛行） |
| 滑鼠滾輪 | 調整速度，0.25 到 8 倍 |
| Space | 跳（飛行時上升） |
| F | 切換飛行，Ctrl 下降 |
| Q、E | 太陽往早或往晚移動（按住） |
| Z、X | 換月份，影響太陽高度與日出日落方向 |
| －、＝ | 調暗、調亮（按住） |
| R | 光線還原 |
| Tab | 換到另一個已生成的地點 |
| Esc | 放開滑鼠，再按一次離開 |

## 新增地點

```
.venv\Scripts\python -m worldgen build "Skógafoss"
.venv\Scripts\python -m worldgen build "24.143, 121.272"
```

地名太普通時可能找到別的地方，請改用座標。

第一次使用要先下載共用的地面材質（約 220 MB）：

```
.venv\Scripts\python -m worldgen materials
```

自然風景約需 1 分鐘，大城市約 2 分鐘。完成後在遊戲按 Tab 就能選到。

## 依據從哪裡來

程式同時向這些公開來源要資料：

| 內容 | 來源 | 抓不到時 |
|---|---|---|
| 地形 | 台灣、日本、義大利的測量資料，ArcticDEM／REMA，Copernicus | 改用 Copernicus 30 公尺 |
| 地表分類 | ESA WorldCover | 由照片推估比例，再依坡度與高度分布；沒有照片就用氣候帶預設 |
| 顏色 | Sentinel-2 衛星影像與照片 | 只用照片，或材質的預設色 |
| 河流、步道、建物 | OpenStreetMap | 由地形推算河道 |
| 照片 | Wikimedia Commons，不夠時用地名搜尋，再不夠用 Openverse | 略過 |
| 植物 | GBIF | 略過 |

每個場景的 `report.html` 列出採用的照片、顏色與信心程度，用瀏覽器打開即可。
`scene.json` 的 `evidence` 記錄每項實際來源，`missing` 記錄這次沒抓到的項目，重新執行 `build` 會再試一次。

## 目前的限制

- 還沒有樹、草叢與花，山坡看起來偏光滑。
- 湖泊與平緩的河有水面，有坡度的河流與瀑布還沒有水。
- 一般建物只有外牆與屋頂，不能進去。
- 只有 30 公尺地形資料的地方，小溪谷與垂直岩壁做不出來。

## 地標

一般建物、橋與高架道路依地圖自動生成。下列地標另有依公開尺寸製作的模型，場景範圍內有它們就會自動放進去：

- 羅馬：競技場（可走進去）、君士坦丁凱旋門、維納斯與羅馬神廟
- 東京鐵塔（可爬樓梯到大展望台）
- 莫斯科克里姆林宮

新增地標：在 `worldgen/landmarks/` 加一個檔案，寫法見該資料夾的 `__init__.py`。

## 隱私與授權

照片在這台電腦上分析，不會上傳。使用的 SegFormer 模型授權只允許非商業用途。

## 結構

- `worldgen/`：下載資料並產生場景包，放在 `data/scenes/<地點>/`
- `godot/`：讀取場景包的 Godot 4.8 專案，地形用 Terrain3D 1.1
- `tests/`：`.venv\Scripts\python -m pytest`
- 畫面與走路測試：`tools\godot\Godot_v4.8-stable_win64_console.exe --path godot -- --automatic --scene=skogafoss --out=<資料夾> --tasks=bench,shots,walk,keys,light,border`

資料來源與授權記錄在每個場景包的 `credits.csv`。
