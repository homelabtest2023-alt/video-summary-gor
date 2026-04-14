# Video Summary Gor V2 - 环境搭建与补充清单

本仓库包含 **Video Summary Gor V2** 的核心源代码。由于模型文件和构建产物较大，请开发者在拉取代码后根据以下清单自行补充环境。

---

## 1. 外部依赖项
项目核心功能依赖于以下工具，请确保它们已正确安装并添加到系统 PATH 中：
- **FFmpeg**: 用于音视频处理。
- **Python 3.12+**: 后端逻辑运行环境。
- **Node.js (v18+)**: 前端开发与构建环境。
- **Rust (v1.75+)**: 用于 Tauri 桌面外壳的构建。

## 2. Python 后端环境配置
在根目录下创建并激活虚拟环境，安装依赖：
```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## 3. 模型下载 (手动补充)
项目默认搜索 `models/` 目录下的 Whisper 模型。请手动创建该目录并下载以下模型：

### Faster-Whisper 模型 (可选)
下载 `Systran/faster-whisper-medium` 或 `small` 并放置于：
- `models/whisper/models--Systran--faster-whisper-medium/`

### AMD NPU 专有模型 (可选)
如果您使用 AMD Ryzen AI NPU，请下载 AMD 优化后的 `ggml-medium.bin` 及其相关的 `.rai` 编码器文件，放置于：
- `models/whisper/amd-whisper.cpp/`

## 4. 前端开发与桌面构建
进入前端目录，安装依赖：
```bash
cd frontend
npm install
npm run dev # 启动前端开发模式
```

如果您需要构建桌面端应用：
```bash
# 需要提前安装 Rust 和 Windows SDK
cd frontend
npm run tauri build
```

---
**提示**：具体配置细节请参考核心业务逻辑中的 `backend/core/app_settings.py`。
