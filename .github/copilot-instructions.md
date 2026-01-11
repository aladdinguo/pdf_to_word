## 目标
为 AI 编程助手提供能够立刻在本仓库中高效工作的、可执行且具体的指示。聚焦运行流程、关键文件、常见修改点与现有约定。

## 快速上手（开发者/自动化步骤）
- **安装依赖**: 在仓库根目录运行 `pip install -r requirements.txt`。
- **启动 Web 服务**: 运行 `python app.py`，默认在 `http://0.0.0.0:5000`（`app.py` 使用 Flask，`debug=True`）。
- **命令行批量处理**: 运行 `python improved_pdf_converter_final.py`，会处理 `./pdf` 下的文件并输出到 `./output_final`（参见 `main()`）。

## 关键文件与作用
- `app.py`: Flask 前端/上传接口，处理单文件、多文件或 ZIP 目录上传，调用 `process_single_pdf()`，输出 JSON 响应并保存结果到 `./output`。
- `improved_pdf_converter_final.py`: 核心处理逻辑。先用 PyPDF2 尝试文本提取（`pdf_to_markdown_simple`），失败则回退为 OCR 流程（`process_single_pdf_ocr`，依赖 PyMuPDF + Tesseract），最终输出 `_content.md` 或 `_content_ocr.md` 与同名 HTML。
- `requirements.txt`: 项目依赖（Flask, PyPDF2, markdownify 等）。
- `setup_model.py`: 用于将离线/外部模型文件放入 Hugging Face 缓存路径的脚本（项目中仅作辅助，涉及 HF 缓存布局）。
- `tesseract/`: 包含训练数据文件（如 `chi_sim.traineddata`）；注意需要将这些文件放到 Tesseract 的 `tessdata` 目录或设置 `TESSDATA_PREFIX` 环境变量。
- `output/`, `temp_uploads/`, `pdf/`: 输入/临时/结果目录约定。

## 项目约定与注意事项（对 AI 编辑者）
- 提取策略：优先“简单方法”（PyPDF2 文本提取）；仅在文本不足时（文本长度 < 100）使用 OCR。修改处理流程时务必保留此策略或显式说明为何改变。
- 返回接口契约：`process_single_pdf()` 返回 `(success: bool, output_file: Path|None)`；`app.py` 基于此构建 JSON，前端依赖该字段名（`success`, `results`, `output_folder`）。不要破坏这些键名。
- Tesseract 路径硬编码：`improved_pdf_converter_final.py` 中有 `tesseract_cmd` 变量（默认 Windows 路径）。如果在目标环境不同，优先建议：
  - 修改该变量为正确路径，或
  - 把 Tesseract 目录加入系统 PATH，并确保 `pytesseract.pytesseract.tesseract_cmd` 指向有效可执行文件。
- tessdata：仓库提供 `tesseract/` 训练数据，AI 辅助任务可以建议把这些文件复制到系统 `tessdata`，或设置 `TESSDATA_PREFIX` 指向此目录以便离线识别。

## 开发/调试提示（具体示例）
- 若要本地复现“图片 PDF 无法识别”的情形：把一个图片型 PDF 放入 `./pdf`，运行 `python improved_pdf_converter_final.py`，观察日志中提示“使用OCR处理”与输出 `_content_ocr.md`。
- 若要测试 Web 上传与多文件/目录上传：运行 `python app.py` 并在前端使用单文件、多文件或 ZIP（包含 PDF）上传，查看 `temp_uploads/` 与 `output/` 的临时/结果文件。
- 调整日志等级可在文件顶部或运行时修改 `logging.basicConfig(level=...)`。

## 变更时的安全边界与不可破坏点
- 不要删除或重命名 Flask 路由（`/convert`, `/get_output_files`, `/download/<filename>`, `/delete_output/<filename>`），这些是前端与可能的自动化脚本依赖的接口。
- 输出文件命名规则（`{stem}_content.md` 或 `{stem}_content_ocr.md`）在其它脚本/前端中被使用，修改需同时更新引用处。

## 外部依赖与集成点
- 系统层面：Tesseract OCR（二进制）必须安装或路径正确；训练数据放置在 Tesseract 的 `tessdata` 或通过 `TESSDATA_PREFIX` 指定。
- 可选 Python 包：`pymupdf`（fitz）与 `markdownify` 为可选增强，若缺失代码中会发出日志警告并退化功能。AI agent 在自动化安装/修复时可建议 `pip install pymupdf markdownify`。

## 变更请求示例（建议 PR 模板片段）
- 标题格式: `fix(processing): 修复 OCR 路径或优化文本/图片判定`
- 必要说明: 列出影响点 — 修改了 `tesseract_cmd`、为何修改、如何验证（示例命令）、可能的回退方案。

## 我需要你在做什么（对 AI agent 的任务指导）
- 优先级：保守改动 -> 功能增强 -> 重构。首次修改务必先在 `improved_pdf_converter_final.py` 做小范围验证（在 `./pdf` 放一个样本），然后再改 `app.py`。
- 写 patch 时：在变更文件顶部加短说明，保持日志输出清晰（使用已有 `logging` 约定），并在 PR 描述中包含“本地复现/验证步骤”。

---
如果这份指引有遗漏的细节或你希望包含更具体的运行脚本（例如 Windows 上的 Tesseract 安装与 `TESSDATA_PREFIX` 示例），告诉我我会更新。
