# 00 · 环境搭建（WSL2 + conda + GROMACS CUDA）

在 Windows 10 的游戏机上，用 WSL2 跑 GPU 加速的 GROMACS。这一节把从系统要求到装完验证的每一步写清楚，包括四个会让人白折腾几小时的基础设施坑。

## 软件下载清单

| 软件 | 来源 | 说明 |
|---|---|---|
| Windows 10 | 需 19045 及以上 | 低于此版本 WSL2 的 GPU 内核装不上（见坑 4） |
| WSL2 + Ubuntu | `wsl --install` | 内核 6.6，自带 GPU 透传 |
| NVIDIA 驱动 | nvidia.com | 装 Windows 版驱动即可，WSL 会自动透传，**不要**在 WSL 里另装驱动 |
| Miniconda | 清华镜像 | 见下方命令 |
| GROMACS 2025.4 | conda-forge | nompi_cuda 构建 |

## 安装步骤

全部在 WSL2 的 Ubuntu 里以 root 执行。**长时安装一律前台同步执行**（原因见坑 1），不要用 nohup 丢后台。

```bash
# 1. Miniconda（清华镜像）
wget -q https://mirrors.tuna.tsinghua.edu.cn/anaconda/miniconda/Miniconda3-latest-Linux-x86_64.sh -O /tmp/mc.sh
bash /tmp/mc.sh -b -p /root/miniconda3

# 2. 只保留 conda-forge 频道（见坑 3），condarc 见本目录 condarc 文件
cp condarc /root/.condarc

# 3. GROMACS CUDA 构建（约 150 秒）
source /root/miniconda3/etc/profile.d/conda.sh
conda create -n gmx -y --override-channels -c conda-forge "gromacs=2025.4=nompi_cuda*"

# 4. 对接与参数化工具（同一 env）
conda install -n gmx -y --override-channels -c conda-forge acpype ambertools vina openbabel meeko
```

或直接运行本目录的 `install.sh`。

## 验证

```bash
conda activate gmx
gmx --version | grep -i "gpu support"     # 应输出 CUDA
nvidia-smi                                 # 应看到 RTX 3060
```

本例实测：`GROMACS version 2025.4-conda_forge`，`GPU support: CUDA`，`NVIDIA GeForce RTX 3060, 12288 MiB`。

## 四个基础设施坑（都是真实踩过的）

### 坑 1：WSL2 无活动进程约 8 秒自动关虚拟机，杀掉后台任务

一个丢到后台的长时 conda 安装或参数化任务，会在虚拟机静默关机时被杀，留下半个写坏的 miniconda（没有 conda 二进制）。两个措施都要做：

- 在 Windows 侧写 `C:\Users\<你>\.wslconfig`：

  ```ini
  [wsl2]
  vmIdleTimeout=-1
  ```

  然后 `wsl --shutdown` 生效，关掉空闲自动关机。

- 长安装、AM1-BCC 参数化这类任务，用前台同步方式分步跑（单步几分钟），不要靠后台持久化——这台机器上后台持久化本身就不可靠（生产 MD 的真正解法见 [05](../05-production/)）。

### 坑 2：C 盘快满时不要把 WSL 发行版留在 C 盘

C 盘写满会导致 ext4 文件系统在重启时重置，整个发行版（miniconda、GROMACS 环境、所有 MD 文件）被清空且不可恢复。迁到 D 盘：

```powershell
wsl --shutdown
wsl --export Ubuntu D:\ubuntu_export.tar
wsl --unregister Ubuntu
wsl --import Ubuntu D:\wsl-ubuntu D:\ubuntu_export.tar --version 2
```

再在 `/etc/wsl.conf` 里设 `[user]` `default=root`。

### 坑 3：conda 26+ 拒绝从 defaults 频道安装（Anaconda TOS）

conda 26 以后，只要频道里带 `defaults`，会在约 25 秒后因 TOS 直接退出，一个包都不装，只给一句频道警告。所有安装都加 `--override-channels -c conda-forge`，`~/.condarc` 里只放 conda-forge。

### 坑 4：GPU 透传需要 Windows 10 19045 及以上

在 19041 上，WSL 的 GPU 内核 MSI 装不上（msiexec 报 1620，CAB 解包失败）。解法是把 Windows 更新到 19045，而不是手动换内核。

## 各命令族的输出编码（远程读日志时会用到）

| 命令 | 编码 |
|---|---|
| `cmd` / `dir` | gbk |
| `wsl --status` / `wsl --version` | utf-16-le |
| WSL 内部的 Linux 命令 | utf-8 |
