#!/bin/bash
# 安装 Tesseract 简体中文语言包，用于 OCR 识别中文简历。
# 需要本机已安装 Tesseract（brew install tesseract）。

set -e
TESSDATA="${TESSDATA_PREFIX:-/usr/local/share/tessdata}"
if [[ -z "$TESSDATA" ]] || [[ ! -d "$TESSDATA" ]]; then
  TESSDATA="/usr/local/share/tessdata"
fi
URL="https://github.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata"

echo "下载 chi_sim.traineddata ..."
curl -sL -o /tmp/chi_sim.traineddata "$URL"
echo "目标目录: $TESSDATA"
if [[ -w "$TESSDATA" ]]; then
  mv /tmp/chi_sim.traineddata "$TESSDATA/"
  echo "已安装到 $TESSDATA/chi_sim.traineddata"
else
  echo "需要写入 $TESSDATA，请执行："
  echo "  sudo mv /tmp/chi_sim.traineddata $TESSDATA/"
  echo "然后运行: tesseract --list-langs  应能看到 chi_sim"
fi
