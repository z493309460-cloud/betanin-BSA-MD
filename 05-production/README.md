# 05 · 生产 MD（50 ns）与长时任务持久化

平衡好之后跑 50 ns 无约束生产。这一节最值钱的不是 mdrun 命令本身，而是**怎么让一个十几个小时的任务在 WSL2 + SSH 环境下真正活到跑完**——这一点几乎所有教程都不讲，而它恰恰是消费级 Windows 机器上做 MD 最容易翻车的地方。

## grompp + 运行脚本

```bash
gmx grompp -f md.mdp -c npt.gro -t npt.cpt -p topol.top -n index.ndx -o md.tpr -maxwarn 1
```

运行脚本 [run_prod.sh](run_prod.sh) 关键参数：

```bash
gmx mdrun -deffnm md -nb gpu -pme gpu -bonded gpu \
    -cpi md.cpt -cpo md.cpt -cpt 15 -maxh 24
```

- `-cpi md.cpt`：有 checkpoint 就续跑，没有就新跑。这让脚本可以安全地反复触发——崩了再拉起会从上次断点接着算。
- `-cpt 15`：每 15 分钟写一次 checkpoint。
- `-maxh 24`：墙钟硬上限 24 小时，到点写干净 checkpoint 后停止。

本例 md.tpr 4.68 MB，50 ns = 2500 万步，实测 **96 ns/day**，约 12.5 小时跑完。

## 核心问题：后台任务会被 SSH 通道关闭杀掉

在这台机器上，从 Mac 通过 paramiko SSH 进 WSL 启动的后台任务，会在 SSH 通道关闭时被 Windows OpenSSH 连根拔起。实测（都失败）：

- `nohup ... &` —— 通道一关就没
- `setsid bash -c '...' &` —— 连 setsid 脱离终端的进程都在几秒内消失，下一次 SSH 进去 `pgrep` 已经是空的
- `cmd /c start /b wsl ... sleep` —— 不持久
- `powershell Start-Process ... wsl sleep` —— 不持久

而且 `.wslconfig` 里的 `vmIdleTimeout=-1` **也救不了这种被 SSH 主动杀掉的情况**——它只管虚拟机空闲自动关机，管不了进程被 OpenSSH 的 job object 回收。

## 唯一可靠的解法：Windows 计划任务（schtasks）

计划任务由 Windows 任务计划程序拉起，完全独立于 SSH 会话。而 mdrun 本身是个十几小时的长进程，它自己就把 wsl.exe（进而把发行版虚拟机）撑着不关，所以不需要额外的 keepalive。

```bash
# 1. 先把 run_prod.sh 放进 WSL（比如 /root/md/BSA_betanin/run/run_prod.sh）

# 2. 创建计划任务，以交互用户身份运行（这样 GPU 透传才可用）
schtasks /create /tn mdprod \
    /tr "wsl.exe -u root -e bash /root/md/BSA_betanin/run/run_prod.sh" \
    /sc once /st 00:00 /ru <用户名> /rp <密码> /rl HIGHEST /f

# 3. 立即运行
schtasks /run /tn mdprod
```

要点：`/ru <用户名> /rp <密码>` 以交互用户身份跑——实测这个上下文里 GPU 透传正常（nvidia-smi 占用 65-77%）。如果以 SYSTEM 在 Session 0 跑，GPU 可能不可用。

## 验证它真的在跑（而不是自我感觉良好）

启动后，用一个**全新的 SSH 连接**（模拟隔一段时间再来查）确认三件事同时成立：

```bash
wsl -u root -e bash -lc "pgrep -c gmx"                                   # >= 1
wsl -u root -e bash -lc "nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader"  # > 0
wsl -u root -e bash -lc "grep -A1 'Step *Time' md.log | tail -1"         # 两次读取间步数在涨
```

三个证据缺一不可。GPU 占用 0% 就是没在算，不管进程在不在。步数不涨就是卡住了。永远不要凭截断的日志或“应该成功了”去报告在运行。

跑起来之后，用 [06 巡检](../06-monitoring/) 挂一个定时任务盯着它，死了自动续跑。
