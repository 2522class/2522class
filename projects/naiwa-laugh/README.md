# 奶蛙 · 百万 3D 狂笑剧场 & Blender v8 制作全纪录

临汾一中 2522 班「趣味项目」作品：从零使用 Python 在 **Blender 5.3** 中程序化雕刻与绑定 **v8 奶蛙（Naiwa）** 3D 角色，并同步打造 **44 秒 1080p 纪录片风商业宣传片** 与 **WebGL2 一百万只 3D 奶蛙实时同屏互动网页**。

## 在线体验
- **百万 3D 奶蛙互动网页**：打开 [index.html](./index.html)（或访问 GitHub Pages 线上地址），支持：
  - `1 → 1,000,000` 只 3D 奶蛙单次 GPU 实例化实时渲染
  - `2048×2048` 8 角度 360° 立体转身高清精灵图集
  - `3D竞技场` / `3D百万广场` / `3D巨型雕塑` / `3D狂笑星球` / `3D通天螺旋` 五大 3D 阵型
  - 5 机位自动贴脸拉近运镜（`V` 切机位 / `Z` 换只贴脸 / `C` 开关自动运镜）
  - 随数量自动升级至 **16 声部** 的原版「哈哈大笑」立体声合唱引擎（`空格键` 播放/暂停）
  - 页内右上角点击 **「🎞 宣传片」** 即可直接播放 1080p 成片

## 预览与核心交付
| 文件 | 说明 |
| --- | --- |
| [index.html](./index.html) | 独立离线可运行的百万 3D 奶蛙 WebGL2 互动网页 |
| [media/naiwa_v8_artfilm_promo.mp4](./media/naiwa_v8_artfilm_promo.mp4) | 44 秒 1080p 24fps 纪录片风商业宣传片（含 48kHz 立体声配乐与原版笑声） |
| [media/naiwa_v8_laugh_master.blend](./media/naiwa_v8_laugh_master.blend) | Blender 5.3 v8 完整双网格 22 骨骼动画主工程（含 432 帧捧腹大笑关键帧） |
| [media/artfilm_final_qa_16.png](./media/artfilm_final_qa_16.png) | 宣传片 16 宫格逐幕质检预览图 |
| [media/naiwa_atlas_3d_qa.png](./media/naiwa_atlas_3d_qa.png) | 8 角度 × 8 帧 3D 立体转身精灵图集预览 |

![宣传片 16 宫格预览](./media/artfilm_final_qa_16.png)

## 核心源码（`src/`）
- `src/naiwa_character.py`：v8 双网格解析放样建模、14 颗独立精雕白牙、Catmull-Rom 样条四肢与 22 根骨骼绑定
- `src/render_artfilm.py`：Blender 5.3 4 通道 3D 渲染管线（代码分屏 / 三栏博物馆展厅 / 黄金扫描重塑 / 阳光大笑终章）
- `src/build_artfilm_audio.py`：44 秒纪录片配乐与原版笑声侧链闪避母带合成
- `src/assemble_artfilm.py`：1080p 八幕排版合成与 H.264 编码脚本
- `src/render_web_atlas_3d.py`：Blender 8 角度 64 格高清 3D 精灵图集渲染脚本
- `src/build_million_html.py`：单文件 WebGL2 百万 3D 奶蛙互动网页构建脚本
