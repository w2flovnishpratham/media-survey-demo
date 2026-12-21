#!/usr/bin/env bash
# macOS/Linux twin of run_pipeline.bat.
exec "$ENGINE_PYTHON" "$(cd "$(dirname "$0")" && pwd)/run_pipeline.py"
