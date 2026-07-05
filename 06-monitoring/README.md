# 06 · 自愈式进度巡检

一个十几小时的任务，你不可能一直盯着。这里挂一个定时任务，每隔几小时自动查一次真实进度；如果进程意外停了但模拟还没跑完，就自动从 checkpoint 续跑。

脚本：[md_monitor.py](md_monitor.py)。

## 它做什么

每次运行：

1. SSH 进 WSL，从 `md.log` 和 `nvidia-smi` 读真实进度（当前 ns、GPU 占用）。
2. 判断是否已完成（`md.gro` 存在或 `md_run.log` 里有 `EXIT=0`）。
3. 如果进程停了但没完成 —— 重新触发计划任务 `schtasks /run /tn mdprod`，靠 `mdrun -cpi md.cpt` 从上次断点续跑。
4. 打印一句状态：运行中 / 已续跑 / 需人工介入 / 已完成。

所有数字来自远端真实文件，不做估算式的“成功”假设。

## 凭据不硬编码

脚本从环境变量读连接信息，仓库里不留任何真实 IP 和密码：

```bash
export MD_HOST=<主机>
export MD_SSH_USER=<用户名>
export MD_SSH_PASS=<密码>        # 生产环境建议改用 SSH 密钥，见脚本 connect()
export MD_TASK=mdprod
export MD_RUN_DIR=/root/md/BSA_betanin/run

python3 md_monitor.py
```

依赖：`pip install paramiko`。

## 挂成定时任务

在控制机（Mac/Linux）上用 cron 每 3 小时跑一次：

```cron
0 */3 * * *  cd /path/to/repo/06-monitoring && python3 md_monitor.py >> md_monitor.log 2>&1
```

## 为什么“死了自动续跑”是必要的

见 [05](../05-production/)：这台机器上后台任务容易被各种机制杀掉。即使用计划任务启动，也可能遇到断电、休眠、系统更新重启等意外。配上 `-cpi md.cpt` 续跑 + 定时巡检，等于给长任务上了保险——每 15 分钟一个 checkpoint，最坏情况也只丢 15 分钟的计算，下次巡检自动接上。

## 巡检报告示例

```
运行中：39.2/50 ns (78%)，GPU 77 %, 234 MiB，预计还需约 2.7 小时。
```

```
进程曾停止（约 12.3 ns），已重新触发计划任务从 checkpoint 续跑，下次巡检确认 GPU 恢复。
```

完成后，脚本会提示下一步分析方向：trjconv 居中、RMSD/RMSF、氢键占有率、MMPBSA 结合自由能。
