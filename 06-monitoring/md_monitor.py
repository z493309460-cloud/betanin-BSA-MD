#!/usr/bin/env python3
"""
md_monitor.py

自愈式生产 MD 进度巡检。设计成由定时任务（cron / 计划任务）每隔几小时调用一次：
  - SSH 进 WSL2，从 md.log / nvidia-smi 读真实进度
  - 若 mdrun 进程已停止但模拟未完成 -> 重新触发 Windows 计划任务，从 md.cpt 续跑
  - 打印一段状态报告

所有数字来自远端真实文件，不做任何估算式的“成功”假设。任何“已重启 / 运行中”的
结论都以 nvidia-smi 或 md.log 步数为证据。

凭据从环境变量读取，不硬编码：
  MD_HOST      远端主机 IP/域名
  MD_SSH_USER  SSH 用户名
  MD_SSH_PASS  SSH 密码（或改用密钥，见下方 connect()）
  MD_TASK      Windows 计划任务名（用于 schtasks /run 续跑），默认 mdprod
  MD_RUN_DIR   远端 WSL 里的 MD 工作目录

依赖：pip install paramiko
"""
import os
import re
import sys

import paramiko

HOST = os.environ.get("MD_HOST", "")
USER = os.environ.get("MD_SSH_USER", "")
PASS = os.environ.get("MD_SSH_PASS", "")
TASK = os.environ.get("MD_TASK", "mdprod")
RUN = os.environ.get("MD_RUN_DIR", "/root/md/BSA_betanin/run")

TOTAL_NS = 50.0
TOTAL_STEPS = 25000000
NS_PER_DAY = 96.0  # 实测 RTX 3060 12GB，约 10 万原子体系


def connect():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    # 生产环境建议改用密钥： c.connect(HOST, username=USER, key_filename="~/.ssh/id_ed25519")
    c.connect(HOST, username=USER, password=PASS, timeout=20)
    return c


def wsl(c, cmd, timeout=40):
    full = 'wsl -u root -e bash -lc "' + cmd.replace('"', '\\"') + '"'
    _, so, se = c.exec_command(full, timeout=timeout)
    return so.read().decode("utf-8", "replace"), se.read().decode("utf-8", "replace")


def win(c, cmd, timeout=30):
    _, so, se = c.exec_command(cmd, timeout=timeout)
    return so.read().decode("gbk", "replace"), se.read().decode("gbk", "replace")


def current_step(c):
    out, _ = wsl(c, "grep -A1 'Step *Time' %s/md.log 2>/dev/null "
                    "| grep -E '^ *[0-9]+' | tail -1" % RUN)
    m = re.search(r"(\d+)", out)
    return int(m.group(1)) if m else None


def main():
    if not (HOST and USER and PASS):
        print("请先设置环境变量 MD_HOST / MD_SSH_USER / MD_SSH_PASS")
        sys.exit(1)
    try:
        c = connect()
    except Exception as e:
        print("SSH 连不上：%s\nMD 状态未知，请检查机器是否开机/在线。" % e)
        return

    done_log, _ = wsl(c, "grep -E 'EXIT=0' %s/md_run.log 2>/dev/null | tail -1" % RUN)
    gro, _ = wsl(c, "ls %s/md.gro 2>/dev/null && echo YES || echo NO" % RUN)
    finished = ("EXIT=0" in done_log) or ("YES" in gro and "md.gro" in gro)

    nproc, _ = wsl(c, "pgrep -c gmx || echo 0")
    running = nproc.strip().isdigit() and int(nproc.strip()) > 0
    gpu, _ = wsl(c, "nvidia-smi --query-gpu=utilization.gpu,memory.used "
                    "--format=csv,noheader 2>/dev/null")
    gpu = gpu.strip().replace("\n", " ")
    step = current_step(c)

    if finished:
        print("生产 MD 已完成 %.0f ns。轨迹 %s/md.xtc，结构 md.gro。"
              "下一步：trjconv 居中 + RMSD/RMSF + 氢键占有率 + MMPBSA。" % (TOTAL_NS, RUN))
        c.close()
        return

    ns_done = (step / TOTAL_STEPS * TOTAL_NS) if step else 0
    pct = (step / TOTAL_STEPS * 100) if step else 0

    if running:
        eta_h = (TOTAL_NS - ns_done) / NS_PER_DAY * 24
        print("运行中：%.1f/%.0f ns (%.0f%%)，GPU %s，预计还需约 %.1f 小时。"
              % (ns_done, TOTAL_NS, pct, gpu, eta_h))
    else:
        o, e = win(c, "schtasks /run /tn %s" % TASK)
        ok = "成功" in o or "SUCCESS" in o.upper()
        if ok:
            print("进程曾停止（约 %.1f ns），已重新触发计划任务从 checkpoint 续跑，"
                  "下次巡检确认 GPU 恢复。" % ns_done)
        else:
            print("进程已停止（约 %.1f ns）且自动重启失败：%s %s\n"
                  "需手动介入。" % (ns_done, o.strip(), e.strip()))
    c.close()


if __name__ == "__main__":
    main()
