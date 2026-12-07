#!/usr/bin/env bash
set -euo pipefail

cd /app

# 如果本地挂了 bge 模型，优先用它；否则由 sentence-transformers 下载到 /models/hf。
if [[ -z "${EMBED_MODEL_PATH:-}" && -d /models/bge-small-zh-v1.5 ]]; then
  export EMBED_MODEL_PATH=/models/bge-small-zh-v1.5
fi

echo "[1/3] 等待 Neo4j 并导入 schema / seed"
python docker/init_neo4j.py

if [[ "${SKIP_EMBED_BUILD:-0}" != "1" ]]; then
  echo "[2/3] 构建/校验文本块与向量索引"
  python embed_index.py
else
  echo "[2/3] SKIP_EMBED_BUILD=1，跳过向量构建"
fi

echo "[3/3] 启动 Streamlit"
exec streamlit run app.py \
  --server.address=0.0.0.0 \
  --server.port="${STREAMLIT_SERVER_PORT:-8501}" \
  --server.headless=true \
  --browser.gatherUsageStats=false
