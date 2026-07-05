# 03 · 体系搭建（拓扑 → 溶剂化 → 加离子）

把蛋白和配体拼成一个可以跑 MD 的完整体系。顺序：蛋白拓扑 → 配体就位 → 拓扑合并 → 盒子 → 溶剂化 → 加离子。每一步做完都 `ls -la` 确认输出文件真的生成了再往下走。

## 1. 蛋白拓扑（pdb2gmx）

```bash
gmx pdb2gmx -f BSA_chainA.pdb -o protein.gro -p topol.top -i posre.itp \
    -ff amber99sb-ildn -water tip3p -ignh
```

本例：生成 `protein.gro`（9220 原子）、`topol.top`、`posre.itp`，蛋白净电荷 -16 e（后面用离子中和）。

pdb2gmx 不改坐标，只把 Å 换算成 nm，所以蛋白 .gro 和对接受体处于同一坐标系——这是下一步配体就位能对齐的前提。

## 2. 配体就位

acpype 生成的 `LIG_GMX.gro` 坐标在原点附近，不在口袋里。用 [place_ligand_at_pose.py](../scripts/place_ligand_at_pose.py) 把它刚体平移到对接 pose 的重原子质心：

```bash
python3 place_ligand_at_pose.py ligand_docked.mol2 LIG.acpype/LIG_GMX.gro ligand_placed.gro
```

本例：对接 pose 与全氢配体都是 39 个重原子（C24 N2 O13），质心对齐后配体落在蛋白结合区内。

## 3. 拓扑合并

用 [merge_topology.py](../scripts/merge_topology.py) 完成三件事：atomtypes 前置、生成 LIG.itp、在 topol.top 里 include 并注册配体。

```bash
python3 merge_topology.py LIG.acpype ./
```

为什么要 atomtypes 前置：GROMACS 要求所有 `[ atomtypes ]` 出现在任何 `[ moleculetype ]` 之前。acpype 把两者放一起，直接 include 会报错。脚本把 atomtypes 块搬到力场 include 之后、蛋白 moleculetype 之前。

合并后手动确认 topol.top 的 `[ molecules ]` 段：

```
[ molecules ]
Protein_chain_A     1
LIG                 1
```

## 4. 合并坐标（complex.gro）

蛋白原子在前、配体原子在后（与拓扑顺序一致），原子数相加，盒子行沿用蛋白的：

```bash
# 本例：9220 + 65 = 9285 原子
```

合并逻辑很简单，一段小脚本即可：取 protein.gro 的原子行 + ligand_placed.gro 的原子行，改第二行的原子总数，末尾放盒子行。

## 5. 盒子（editconf）

用十二面体盒子，最小壁距 1.0 nm。对球状蛋白，十二面体比立方盒省约 29% 的水，对应更快的模拟：

```bash
gmx editconf -f complex.gro -o boxed.gro -c -d 1.0 -bt dodecahedron
```

本例：BSA 最长轴约 9.3 nm，盒子边长 11.3 nm，体积约 1028 nm³。

## 6. 溶剂化（solvate）

```bash
gmx solvate -cp boxed.gro -cs spc216.gro -p topol.top -o solv.gro
```

本例：加入 29951 个水分子，体系到 99138 原子，topol.top 自动追加 SOL。

## 7. 加离子（genion）

先用 ions.mdp（见本目录）grompp 出一个 tpr，再 genion 中和并补到 0.15 M NaCl：

```bash
gmx grompp -f ions.mdp -c solv.gro -p topol.top -o ions.tpr -maxwarn 2
echo SOL | gmx genion -s ions.tpr -o solv_ions.gro -p topol.top \
    -pname NA -nname CL -neutral -conc 0.15
```

本例：加 109 个 Na⁺ 和 93 个 Cl⁻。净 +16 正好中和蛋白的 -16，体系电中性，含 0.15 M NaCl。最终 98734 原子。

> grompp 在 genion 之前会提示体系净电荷 -16、Ewald 电中性警告——这是预期的，genion 之后就中性了。

做完这一步，体系就绪，进入 [04 平衡](../04-equilibration/)。
