#!/bin/bash
# install.sh - WSL2 (Ubuntu, root) 里一键搭 GROMACS CUDA 环境
# 前台同步执行，不要丢后台（见 README 坑 1）
set -e

echo "[1/4] Miniconda (清华镜像)"
if [ ! -x /root/miniconda3/bin/conda ]; then
    wget -q https://mirrors.tuna.tsinghua.edu.cn/anaconda/miniconda/Miniconda3-latest-Linux-x86_64.sh -O /tmp/mc.sh
    bash /tmp/mc.sh -b -p /root/miniconda3
fi

echo "[2/4] condarc (只保留 conda-forge)"
cp "$(dirname "$0")/condarc" /root/.condarc

source /root/miniconda3/etc/profile.d/conda.sh

echo "[3/4] GROMACS 2025.4 CUDA (约 150s)"
conda create -n gmx -y --override-channels -c conda-forge "gromacs=2025.4=nompi_cuda*"

echo "[4/4] acpype / ambertools / vina / openbabel / meeko"
conda install -n gmx -y --override-channels -c conda-forge acpype ambertools vina openbabel meeko

echo "=== 验证 ==="
conda activate gmx
gmx --version | grep -i "gpu support" || true
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || true
echo "完成。"
