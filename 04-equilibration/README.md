# 04 · 平衡（EM → NVT → NPT）

能量最小化去掉搭建时的坏接触，再分两步把温度和压强平衡到目标值。全部用 GPU（`-nb gpu -pme gpu -bonded gpu`）。这三步都短，可以前台跑完（各约 1-2 分钟）。

mdp 文件都在本目录：`em.mdp` / `nvt.mdp` / `npt.mdp`。

## 能量最小化（EM）

```bash
gmx grompp -f em.mdp -c solv_ions.gro -p topol.top -o em.tpr -maxwarn 1
gmx mdrun -v -deffnm em -nb gpu
```

本例：steepest descent 在 1619 步收敛到 Fmax < 1000，势能 -1.563×10⁶ kJ/mol。最大力 920，低于 1000 的判据，合格。

## 索引组

控温要分两组：`Protein_LIG`（蛋白+配体）和 `Water_and_ions`。后者 make_ndx 已自动生成，前者要手动合并：

```bash
printf "1 | 13\nname 21 Protein_LIG\nq\n" | gmx make_ndx -f em.gro -o index.ndx
```

（组号以你自己的 `make_ndx` 列表为准：本例蛋白是 1，配体 UNL 是 13。）

本例：`Protein_LIG` 9285 原子，`Water_and_ions` 89449 原子。

## NVT（100 ps，限位）

对蛋白和配体加位置限制（`-DPOSRES -DPOSRES_LIG`），让溶剂先在固定的溶质周围平衡，V-rescale 控温到 300 K。

```bash
gmx grompp -f nvt.mdp -c em.gro -r em.gro -p topol.top -n index.ndx -o nvt.tpr -maxwarn 1
gmx mdrun -deffnm nvt -nb gpu -pme gpu -bonded gpu
```

本例：约 95 秒跑完，性能 96 ns/day。

## NPT（100 ps，限位）

继续限位，C-rescale 控压到 1 bar，`refcoord_scaling = com`。

```bash
gmx grompp -f npt.mdp -c nvt.gro -r nvt.gro -t nvt.cpt -p topol.top -n index.ndx -o npt.tpr -maxwarn 1
gmx mdrun -deffnm npt -nb gpu -pme gpu -bonded gpu
```

本例：密度收敛到 **1023.9 kg/m³**（±1.4），正是蛋白+0.15 M NaCl 水溶液该有的密度。体系平衡良好。

检查密度：

```bash
echo Density | gmx energy -f npt.edr -o density.xvg
```

密度稳定在 1000-1025 之间就说明平衡到位，可以进入 [05 生产](../05-production/)。
