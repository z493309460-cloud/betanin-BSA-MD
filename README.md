# 甜菜红素-牛血清白蛋白 分子动力学模拟全流程（消费级 RTX 3060）

在一块 RTX 3060 12GB 上，从零搭环境到跑完 50 ns 全原子蛋白-配体分子动力学的完整记录。以甜菜红素（betanin）与牛血清白蛋白（BSA, PDB 4F5S）的结合体系为例，覆盖分子对接、配体参数化、体系搭建、平衡到生产的每一步，包括真实踩到的坑和验证方法。

> A complete, reproducible protein–ligand molecular dynamics workflow on a single consumer RTX 3060 (12 GB), using GROMACS 2025.4 (CUDA) inside WSL2. Worked example: the natural food pigment **betanin** binding to **bovine serum albumin (BSA, PDB 4F5S)**. Force field: amber99sb-ildn (protein) + GAFF2/AM1-BCC (ligand) + TIP3P (water). Every stage is documented with the exact commands, the real pitfalls, and how each output was verified.

## 这个仓库解决什么问题

网上 GROMACS 蛋白-配体教程大多假设你有一台配好环境的 Linux 工作站。实际情况往往是：一台装着 Windows 的游戏显卡机器，环境要自己在 WSL2 里从头搭，配体参数化的电荷和氢原子处处是坑，跑长时任务还会被各种机制悄悄杀掉。这份记录把这些真实问题都写下来了。

体系规模、性能、每一步的验证结果都是实测数据，不是照抄手册。

## 体系与硬件

| 项目 | 参数 |
|---|---|
| 靶蛋白 | 牛血清白蛋白 BSA，PDB 4F5S，A 链，583 残基，9220 原子 |
| 配体 | 甜菜红素 betanin，中性两性离子，65 原子，净电荷 0 |
| 结合位点 | Sudlow site I（subdomain IIA，Trp213 附近） |
| 力场 | amber99sb-ildn（蛋白）+ GAFF2/AM1-BCC（配体）+ TIP3P（水） |
| 盒子 | 十二面体，最小壁距 1.0 nm，边长 11.3 nm |
| 体系总量 | 98734 原子（29749 水 + 109 Na⁺ + 93 Cl⁻，0.15 M NaCl，整体电中性） |
| 硬件 | RTX 3060 12GB，Windows 10 (19045) + WSL2 (kernel 6.6) |
| 软件 | GROMACS 2025.4 nompi_cuda，acpype + AmberTools + openbabel + vina |
| 实测性能 | 96 ns/day，50 ns 约 12.5 小时 |

## 主要结果

50 ns 生产轨迹的分析结论（详见 [07-analysis](07-analysis/)）：

- 蛋白骨架 RMSD 收敛在约 3 Å，全程稳定折叠（回旋半径标准差仅 0.032 nm）。
- 甜菜红素**特异性结合在 Sudlow site I**：到标志残基 Trp213 的最小距离全程 **100% 帧在 3.5 Å 接触范围内**（均值 2.37 Å），到另一个色氨酸 Trp134 则远达 20 Å。
- 蛋白-配体之间**平均每帧 2.53 个氢键**，全程稳定维持。
- **MM-GBSA 结合自由能 ΔG = −30.25 ± 0.71 kcal/mol**，由范德华作用主导（ΔVDW −50.5 kcal/mol），说明配体与疏水口袋形状高度互补。

![Summary](assets/summary_panel.png)

## 流程总览

```
环境搭建 (WSL2 + conda + GROMACS CUDA)
      │
      ▼
分子对接 (AutoDock Vina)  ──►  得到结合 pose
      │
      ▼
配体参数化 (acpype / AM1-BCC)  ──►  LIG_GMX.itp / .gro
      │
      ▼
体系搭建
  ├─ pdb2gmx        蛋白拓扑
  ├─ 配体就位        平移到对接 pose 口袋
  ├─ 拓扑合并        atomtypes 前置 + LIG.itp
  ├─ editconf       十二面体盒子
  ├─ solvate        溶剂化
  └─ genion         加离子中和 + 0.15 M NaCl
      │
      ▼
能量最小化 EM (steep, Fmax < 1000)
      │
      ▼
平衡  NVT (100 ps) ──► NPT (100 ps)   密度收敛到 1024 kg/m³
      │
      ▼
生产 MD (50 ns, GPU 全速)
      │
      ▼
分析 (RMSD / RMSF / 氢键 / MMPBSA)
```

## 目录

| 目录 | 内容 |
|---|---|
| [00-environment](00-environment/) | WSL2 + conda + GROMACS CUDA 从零安装，含镜像源配置和四个基础设施坑 |
| [01-docking](01-docking/) | AutoDock Vina 对接：蛋白/配体准备、盒子设置、pose 提取 |
| [02-ligand-parameterization](02-ligand-parameterization/) | acpype 参数化，以及两个会悄悄毁掉整个模拟的坑（电荷、氢原子） |
| [03-system-setup](03-system-setup/) | pdb2gmx → 配体就位 → 拓扑合并 → 溶剂化 → 加离子 |
| [04-equilibration](04-equilibration/) | EM / NVT / NPT，含全部 mdp 文件 |
| [05-production](05-production/) | 生产 MD 的 mdp、运行脚本，以及长时任务持久化方案 |
| [06-monitoring](06-monitoring/) | 自愈式进度巡检脚本，进程死了自动从 checkpoint 续跑 |
| [07-analysis](07-analysis/) | RMSD/RMSF/回旋半径/氢键/结合位点距离/MM-GBSA 结合自由能，含全部命令、结果和图 |
| [scripts](scripts/) | 配体就位、拓扑合并、SSH 远程调用等可复用脚本 |

## 关键踩坑速查

搭建过程中真正卡住人的地方，都在各目录的文档里详细写了，这里先列个索引：

1. **配体净电荷必须和 mol2 的质子化状态一致**。openbabel 用 `-p 7.4` 会把甜菜红素的多元酸过度去质子化，算出净电荷 -3，如果照旧传给 acpype 一个错的电荷，AM1-BCC 会失败或给出垃圾电荷。甜菜红素在 PubChem 的标准形态是中性两性离子（净电荷 0），用它最干净。见 [02](02-ligand-parameterization/)。

2. **不要用对接后的 pdbqt 做参数化**。AutoDock 会把非极性氢并进碳里，甜菜红素回来只剩 5 个氢（本该 26 个），`obabel -h` 也补不回来。要用原始 SDF 的全氢结构参数化，再刚体平移到对接 pose 的质心。见 [02](02-ligand-parameterization/) 和 [03](03-system-setup/)。

3. **配体的 atomtypes 必须放在任何 moleculetype 之前**。acpype 生成的 itp 把 `[ atomtypes ]` 和 `[ moleculetype ]` 放在一起，直接 include 会报错。要把 atomtypes 块搬到力场 include 之后、蛋白 moleculetype 之前。见 [03](03-system-setup/)。

4. **WSL2 里长时后台任务会被 Windows OpenSSH 杀掉**。nohup、setsid、PowerShell Start-Process 都扛不住 SSH 通道关闭——连 setsid 的进程都会在几秒内消失。唯一能独立于 SSH 存活的是 Windows 计划任务（schtasks）。见 [05](05-production/)。

5. **每一步都要 `ls -la` 验证输出文件真的生成了再往下走**。工具输出被截断时不能假设成功。生产任务是否真在跑，用 `nvidia-smi`（GPU 占用 >0）加上 md.log 步数在两次读取间增长来确认。

## 复现

按 00 到 06 的顺序读，每个目录的 README 里有可直接复制的命令。所有 mdp 文件、运行脚本、辅助脚本都在仓库里，用的是真实跑通的版本。

如果你也是在消费级显卡 + Windows 的条件下做，00 和 05 两节能帮你省掉最多时间。

## 许可

MIT License，见 [LICENSE](LICENSE)。欢迎 fork 和改用到自己的体系。

---

*本流程记录用于分享消费级硬件上做蛋白-配体 MD 的实践经验。如果对你有帮助，欢迎 star。*
