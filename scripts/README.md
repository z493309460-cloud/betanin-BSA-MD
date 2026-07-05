# scripts · 可复用脚本

| 脚本 | 用途 |
|---|---|
| [place_ligand_at_pose.py](place_ligand_at_pose.py) | 把全氢配体结构刚体平移到对接 pose 的重原子质心，使配体坐进结合口袋。用法见 [03](../03-system-setup/)。 |
| [merge_topology.py](merge_topology.py) | 把 acpype 的配体拓扑合并进蛋白 topol.top：atomtypes 前置、生成 LIG.itp、注册 LIG。 |
| [ssh_helper.py](ssh_helper.py) | 从控制机 base64 传脚本到远端 WSL 执行的封装，规避多层引用把脚本弄坏的问题。 |

监控脚本 `md_monitor.py` 在 [../06-monitoring/](../06-monitoring/)。

所有脚本的凭据都从环境变量读取，仓库里不含任何真实 IP 或密码。
