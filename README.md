# 植物大战僵尸（Python / pygame 简化版）

用 pygame 手写的《植物大战僵尸》简化复刻：9×5 草地、向日葵产阳光、豌豆/寒冰射手打僵尸、坚果挡路、小推车保命、铲子铲植物。单文件主程序，素材就是 `assets/` 里那 19 张图。

## 下载

不想折腾 Python？直接下打包好的 exe，双击就玩：

**[⬇ PlantsVsZombies-v1.0.0.exe](https://github.com/Samuel-ysr/plants-vs-zombies/releases/tag/v1.0.0)**（18 MB）

> 第一次打开 Windows 可能提示「未知发布者」，点「更多信息 → 仍要运行」即可。

## 运行

需要 Python 3.9+。

```bash
pip install -r requirements.txt
python 植物大战僵尸.py
```

## 操作

| 操作 | 说明 |
| --- | --- |
| 鼠标左键 | 点卡片选植物 → 点草地种下去；点阳光收集；点铲子再点植物铲掉 |
| `ESC` | 暂停 / 关掉暂停里的确认弹窗 |
| `F11` | 切换全屏 |
| `R` | 通关或失败后重新开始 |

## 内容

- 植物：向日葵、豌豆射手、寒冰射手、坚果墙、窝瓜、冰西瓜
- 僵尸：普通、路障、铁桶、报纸、橄榄球（有护甲分层，头盔打掉才掉血）
- 机制：阳光经济、关卡波次、小推车、种植幽灵预览、僵尸倒地动画、植物摆动、切出窗口自动暂停

## 目录

```
植物大战僵尸.py   主程序（游戏全部逻辑）
assets/           图片素材
requirements.txt  依赖
```

打包成 exe 用的是 PyInstaller，产物不进仓库；需要的话在本机执行：

```bash
pyinstaller --noconfirm --onefile --windowed --add-data "assets;assets" 植物大战僵尸.py
```

## 素材说明

`assets/` 里的图片来自原版游戏，仅用于学习交流，不作商用。
