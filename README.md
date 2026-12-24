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
| Tab | 換到另一個已生成的地點 |
| Esc | 放開滑鼠，再按一次離開 |

## 新增地點

```
.venv\Scripts\python -m worldgen build "Skógafoss"
.venv\Scripts\python -m worldgen build "24.143, 121.272"
```

地名太普通時可能找到別的地方，請改用座標。

## 結構

- `worldgen/`：下載資料並產生場景包，放在 `data/scenes/<地點>/`
- `godot/`：讀取場景包的 Godot 4.8 專案，地形用 Terrain3D 1.1
- `tests/`：`.venv\Scripts\python -m pytest`
- 畫面與走路測試：`tools\godot\Godot_v4.8-stable_win64_console.exe --path godot -- --automatic --scene=skogafoss --out=<資料夾> --tasks=bench,shots,walk,keys`

資料來源與授權記錄在每個場景包的 `credits.csv`。
