# DeepSeek API 与 PDF 支持说明

## 当前实现

本项目的 PDF 处理流程为：

1. **本地解析**：先用 pdfplumber、PyMuPDF 从 PDF 中提取文字；
2. **无文字层时 OCR**：若仍无文字（如扫描件），用 Tesseract 对每页做 OCR（支持中英）；
3. **仅将文本发给 DeepSeek**：把得到的纯文本作为 `messages[].content` 调用 DeepSeek Chat API，不直接上传 PDF 或图片。

## DeepSeek 是否支持 PDF / 图像？

根据 [DeepSeek 官方 API 文档](https://api-docs.deepseek.com/)（截至当前）：

- 文档中只说明了 **文本对话** 的 Chat Completions 接口（`messages` 为文本内容）；
- **未提供** PDF 直接输入、图像输入（vision）或多模态接口的说明；
- 文档称 API 与 OpenAI 格式兼容，但未列出与 OpenAI vision/image 类似的用法。

因此，**目前无法从官方文档确认 DeepSeek 是否支持“直接传 PDF 或图片”**。若后续官方开放 PDF/图像接口，可在 `backend/services/pdf_parser.py` 或单独模块中接入：在无文字层或 OCR 效果不佳时，将 PDF 页面转为图片或 base64 后按新 API 格式调用。

## 建议

- **现阶段**：继续使用「本地 PDF 解析 + OCR → 文本 → DeepSeek」的方案，扫描件通过安装 Tesseract 中文包（如 `chi_sim`）支持中文。
- **若需尝试**：可自行用 DeepSeek 的 vision 能力（若有）做小规模测试；若确认支持，再在项目中增加“图像/PDF 直传”分支。
