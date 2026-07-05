# 07 · 轨迹分析

50 ns 生产轨迹跑完后的完整分析：结构稳定性、结合位点、结合自由能。所有结果都是本次真实计算值，图在 [../assets/](../assets/)。

分析前先做轨迹预处理（去周期、蛋白居中）：

```bash
cd analysis
printf "1\n0\n" | gmx trjconv -s ../md.tpr -f ../md.xtc -n ../index.ndx \
    -o md_center.xtc -center -pbc mol -ur compact
```

索引组编号（本例）：`1=Protein`，`13=UNL(配体)`，`20=Water_and_ions`，`21=Protein_LIG`。

---

## 1. RMSD — 结构稳定性

```bash
# 蛋白骨架 RMSD（拟合 Backbone，测 Backbone）
printf "4\n4\n" | gmx rms -s ../md.tpr -f md_center.xtc -n ../index.ndx -o rmsd_backbone.xvg -tu ns
# 配体 RMSD（拟合 Protein，测配体 UNL）
printf "1\n13\n" | gmx rms -s ../md.tpr -f md_center.xtc -n ../index.ndx -o rmsd_ligand.xvg -tu ns
```

| 指标 | 均值 | 末段(45-50ns) | 最大 |
|---|---|---|---|
| 蛋白骨架 RMSD | 2.71 Å | 3.17 Å | 3.68 Å |
| 配体 RMSD | 7.02 Å | 7.70 Å | 8.40 Å |

蛋白骨架收敛在 3 Å 左右，对 583 残基的大蛋白属正常，模拟稳定。配体 RMSD 偏高（7-8 Å），单看这个数会误判成"配体跑了"——必须结合下面的距离分析才能正确解读。

![RMSD](../assets/rmsd.png)

## 2. RMSF — 残基柔性

```bash
printf "3\n" | gmx rmsf -s ../md.tpr -f md_center.xtc -n ../index.ndx -o rmsf.xvg -res
```

均值 1.71 Å，最柔在 561 号残基（C 端 loop）5.35 Å，其余骨架都被很好地固定。

![RMSF](../assets/rmsf.png)

## 3. 回旋半径 — 蛋白紧密度

```bash
printf "1\n" | gmx gyrate -s ../md.tpr -f md_center.xtc -n ../index.ndx -o gyrate.xvg
```

均值 2.699 nm，标准差仅 0.032 nm。蛋白全程保持紧致折叠，没有解折叠。

![Rg](../assets/gyrate.png)

## 4. 氢键 — 蛋白-配体相互作用

GROMACS 2025 的 `gmx hbond` 不识别 GAFF2 配体的供体/受体标签，用 `gmx hbond-legacy`：

```bash
printf "13\n1\n" | gmx hbond-legacy -s ../md.tpr -f md_center.xtc -n ../index.ndx \
    -num hbnum.xvg -hbn hb_idx.ndx -hbm hbmap.xpm
```

甜菜红素与 BSA 之间**平均每帧 2.53 个氢键**，末段 2.80 个，全程稳定维持——这是判断"是否仍在结合"的关键证据。

![H-bonds](../assets/hbonds.png)

## 5. 配体到关键残基距离 — 结合位点确认

这一步解开了"配体 RMSD 偏高"的谜团。BSA 有两个色氨酸：Trp213（Sudlow site I 标志）和 Trp134。

```bash
printf "r 213\nr 134\nq\n" | gmx make_ndx -f ../md.tpr -n ../index.ndx -o dist.ndx
printf "r_213\n13\n" | gmx mindist -s ../md.tpr -f md_center.xtc -n dist.ndx -od mindist_trp213.xvg
printf "r_134\n13\n" | gmx mindist -s ../md.tpr -f md_center.xtc -n dist.ndx -od mindist_trp134.xvg
```

| 到残基 | 均值 | 最大 | 接触帧占比(<3.5Å) |
|---|---|---|---|
| Trp213 (Sudlow I) | 2.37 Å | 2.86 Å | **100%** |
| Trp134 | 20.34 Å | 25.44 Å | 0% |

**甜菜红素 50 ns 全程贴在 Trp213 旁边（100% 帧在接触范围内），离 Trp134 很远。** 所以配体 RMSD 高不是脱离，而是**它在 Sudlow site I 口袋内部翻转重排**——甜菜红素分子大又柔，从对接给的粗放起始姿势调整到了动力学下更稳的构象，但结合位点始终没变。

![Distance to Trp](../assets/mindist_trp.png)

## 6. MM-GBSA 结合自由能

用 gmx_MMPBSA（1.6.5）在 Python 3.10 专用环境跑（GROMACS 环境的 Python 3.12 与其依赖不兼容，安装细节见文末）。

输入 `mmpbsa.in`：

```
&general
sys_name="BSA_betanin",
startframe=1, endframe=501, interval=10,
temperature=300.15,
/
&gb
igb=5, saltcon=0.150,
/
```

运行（受体=Protein 组1，配体=UNL 组13）：

```bash
gmx_MMPBSA -O -i mmpbsa.in -cs md.tpr -ci index.ndx -cg 1 13 \
    -ct md_center.xtc -cp topol.top -o FINAL_RESULTS_MMPBSA.dat -eo energy.csv -nogui
```

**结果：ΔG_bind = −30.25 ± 0.71 kcal/mol**（51 帧，SEM）

| 分量 | kcal/mol | 说明 |
|---|---|---|
| ΔVDWAALS | **−50.52** | 范德华，主导贡献 |
| ΔEEL | −19.33 | 静电（对应氢键） |
| ΔEGB | +47.02 | 极性溶剂化惩罚 |
| ΔESURF | −7.41 | 非极性溶剂化 |
| **ΔTOTAL** | **−30.25** | 净结合自由能 |

结合由**范德华作用主导**，说明甜菜红素与疏水口袋形状高度互补，与"100% 帧贴着 Trp213"吻合。

![MM-GBSA](../assets/mmgbsa_components.png)

**两点如实说明**：
1. 未计算构象熵（`entropy=0`），这是焓性结合自由能估计，MM-GBSA 筛选惯例；
2. MM-GBSA 绝对值系统性偏高（igb=5 倾向高估），−30 不能直接换算实验 Kd，但符号和量级明确证明强而稳定的结合。

## 结论

甜菜红素**特异性、稳定地结合在 BSA 的 Sudlow site I（Trp213）口袋**，以范德华作用为主、氢键辅助，50 ns 全程保持接触与约 2.5 个氢键，结合自由能约 −30 kcal/mol。蛋白整体稳定折叠。这是一个自洽的、可写进报告的结果。

## 7. 每残基能量分解 — 关键结合残基

在 `mmpbsa.in` 里加 `&decomp` 命名组（`idecomp=2`, `print_res="within 5"` 只分解结合界面 5 Å 内残基），跑法同上。结果（去掉配体自身）：

| 残基 | 总贡献 | 范德华 | 静电 | 角色 |
|---|---|---|---|---|
| **Trp213** | **−2.89** | −3.38 | −0.07 | Sudlow I 锚定残基，头号贡献 |
| Val342 | −2.62 | −2.41 | −0.10 | 疏水口袋 |
| Leu346 | −1.98 | −1.84 | −0.10 | 疏水口袋 |
| **Gln220** | −1.77 | −0.71 | **−4.18** | 主要氢键/静电伙伴 |
| Ala212 | −1.35 | −1.32 | −1.13 | 疏水+静电 |
| Ala216 | −1.05 | −0.76 | −0.33 | 疏水 |
| Ser343 | −0.88 | −0.78 | 0.05 | 疏水 |
| Arg194 | −0.82 | −2.28 | +1.75 | 范德华 |
| Leu330 / Arg217 / Leu197 | −0.6~−0.7 | — | — | 口袋衬里 |

**这把整条证据链闭环了**：Trp213 是头号锚定残基（几乎全靠范德华），正是 Sudlow site I 标志残基，与距离分析"100% 帧接触"对上；口袋衬里全是疏水残基，解释了 ΔVDW −50.5 的范德华主导；Gln220 提供主要静电贡献（−4.18），就是那约 2.5 个氢键的来源。

![Per-residue decomposition](../assets/decomp_residues.png)

从对接、MD 稳定性、结合位点、结合自由能到关键残基，五个层次的证据互相印证，指向同一结论。

---

## 附：gmx_MMPBSA 安装（Python 3.12 不兼容的解法）

主环境是 Python 3.12，gmx_MMPBSA 的旧版 pandas 依赖在其上无法编译。解法是建一个 Python 3.10 专用环境，只装 gmx_MMPBSA 的 Python 依赖，复用主环境（gmx）的 AmberTools 二进制：

```bash
conda create -n mmpbsa -y --override-channels -c conda-forge python=3.10
conda activate mmpbsa
apt-get install -y libopenmpi-dev            # mpi4py 编译需要 MPI 头文件
conda install -c conda-forge -y openmpi
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple mpi4py gmx_MMPBSA

# 运行时复用 gmx 环境的 AmberTools（sander/cpptraj）
export AMBERHOME=/root/miniconda3/envs/gmx
export PATH=$AMBERHOME/bin:$PATH
```

每残基能量分解在 `mmpbsa.in` 里加 `&decomp` 命名组（`idecomp=2`, `print_res="within 5"`）即可，见本目录 `mmpbsa_decomp.in`。
