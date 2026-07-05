#!/usr/bin/env python3
"""
ssh_helper.py

从控制机（Mac/Linux）通过 paramiko 在远端 WSL2 里跑命令的封装。

为什么要 base64 传脚本：
  从 SSH 经 `wsl -u root -e bash -lc "..."` 执行带引号、反斜杠、`$`、正则、中文的
  多行脚本时，多层引用会把内容弄坏。可靠做法是把脚本 base64 编码，分块 echo 追加
  到远端一个 .b64 文件，再 base64 -d 还原成 .sh/.py 执行——base64 只含
  [A-Za-z0-9+/=]，穿过所有引用层都不会变形。

凭据从环境变量读取，不硬编码。
"""
import base64
import os

import paramiko

HOST = os.environ.get("MD_HOST", "")
USER = os.environ.get("MD_SSH_USER", "")
PASS = os.environ.get("MD_SSH_PASS", "")


def connect():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username=USER, password=PASS, timeout=20)
    return c


def run_wsl_script(ssh, script_text, interpreter="bash", timeout=600):
    """把脚本 base64 传入 WSL 还原后执行，返回 (stdout, stderr)。

    interpreter: "bash" 或 "python3"（会 source gmx 环境）。
    """
    b64 = base64.b64encode(script_text.encode()).decode()
    remote = "/root/_job"
    ext = "py" if interpreter == "python3" else "sh"

    def ex(cmd, t=30):
        _, so, se = ssh.exec_command(cmd, timeout=t)
        so.channel.recv_exit_status()
        return so.read().decode("utf-8", "replace"), se.read().decode("utf-8", "replace")

    ex(f'wsl -u root -e bash -lc "rm -f {remote}.b64"')
    for i in range(0, len(b64), 8000):
        chunk = b64[i:i + 8000]
        ex(f'wsl -u root -e bash -lc "echo {chunk} >> {remote}.b64"')

    if interpreter == "python3":
        run = (f'base64 -d {remote}.b64 > {remote}.{ext} && '
               f'source /root/miniconda3/etc/profile.d/conda.sh && conda activate gmx && '
               f'python3 {remote}.{ext}')
    else:
        run = f'base64 -d {remote}.b64 > {remote}.{ext} && bash {remote}.{ext}'
    full = f'wsl -u root -e bash -lc "{run}"'
    _, so, se = ssh.exec_command(full, timeout=timeout)
    return so.read().decode("utf-8", "replace"), se.read().decode("utf-8", "replace")


if __name__ == "__main__":
    ssh = connect()
    out, err = run_wsl_script(ssh, 'echo "hello from WSL"; uname -a')
    print(out)
    if err.strip():
        print("STDERR:", err)
    ssh.close()
