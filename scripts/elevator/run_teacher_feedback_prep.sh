#!/usr/bin/env bash
# Teacher-feedback loop: convert accumulated HUMAN GT (YOLO txt) -> LocateAnything LoRA dataset.
# (反哺闭环：等人工 GT 量起来后，用本脚本准备数据，再用 train_lora.sh 微调教师)
# 用法: bash scripts/elevator/run_teacher_feedback_prep.sh [gt_dir] [out_dir]
set -euo pipefail
PY=~/miniconda3/envs/locate_anything_sft/bin/python
GT_DIR="${1:-/mnt/c/Data/datasets/elevator_sample_tw_gt}"
OUT_DIR="${2:-/mnt/c/Dev/locate_anything/outputs/lora_data_teacher_fb}"
mkdir -p "$OUT_DIR"
echo "[teacher-fb] GT dir: $GT_DIR"
"$PY" /mnt/c/Dev/locate_anything/scripts/annotation/yolo_txt_to_manifest.py \
    --data "$GT_DIR" --out "$OUT_DIR/manifest_hgt.jsonl"
"$PY" /mnt/c/Dev/locate_anything/scripts/annotation/build_train_jsonl.py \
    --manifest "$OUT_DIR/manifest_hgt.jsonl" \
    --data "$GT_DIR" \
    --out "$OUT_DIR" \
    --holdout 12 --seed 42 --repeat 3 --min-area 0.002
echo "[teacher-fb] done -> $OUT_DIR (train.jsonl / val.jsonl / recipe.json)"
echo "[teacher-fb] 后续微调: bash scripts/train/train_lora.sh --meta $OUT_DIR/recipe.json --output ~/data/lora_gas/teacher_tw_v1 --steps 150 --seq 1792"