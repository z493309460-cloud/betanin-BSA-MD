# 02 · 配体参数化（acpype / AM1-BCC）

给甜菜红素生成 GROMACS 能用的力场参数（GAFF2 + AM1-BCC 电荷）。这一步有两个坑，任何一个踩了都会让整个模拟从一开始就是错的，而且不报明显的错——所以单独拿出来讲。

## 正确做法

用原始 SDF 的全氢结构，以中性两性离子（净电荷 0）跑 acpype：

```bash
# 从 SDF 生成全氢 mol2（甜菜红素 C24H26N2O13 = 65 原子）
obabel betanin.sdf -O betanin_fullH.mol2

# 先核对 mol2 的电荷总和，确认与要传给 acpype 的 -n 一致
awk 'BEGIN{f=0}/@<TRIPOS>ATOM/{f=1;next}/@<TRIPOS>BOND/{f=0}f{s+=$(NF)}END{printf "%.2f\n",s}' betanin_fullH.mol2

# 参数化（AM1-BCC 在约 65 个原子上要跑几分钟，前台执行）
acpype -i betanin_fullH.mol2 -n 0 -a gaff2 -b LIG -o gmx
```

产物在 `LIG.acpype/`：`LIG_GMX.itp`（拓扑）、`LIG_GMX.gro`（坐标）、`posre_LIG.itp`（位置限制）。

本例验证：`LIG_GMX.itp` 65 个原子，净电荷 0.0000；`LIG_GMX.gro` 65 个原子。对上了。

## 坑 1：传给 acpype 的净电荷必须和 mol2 的质子化状态一致

`obabel -p 7.4` 会把多元酸过度去质子化。甜菜红素有 4 个羧基加 1 个亚胺 N⁺，在 pH 7.4 下被算成净电荷 **-3**。如果这时候还按老习惯给 `acpype -n -1`，电荷和结构对不上，AM1-BCC（sqm）要么直接失败，要么给出一组垃圾电荷，而且不一定报错。

所以两条都要做：**先算 mol2 的电荷总和**，再让 `-n` 跟它一致；或者干脆选一个定义明确的质子化态。甜菜红素在 PubChem 的标准形态就是中性两性离子（净电荷 0，C24H26N2O13），最干净，也避免了后面加反离子时的电荷失衡。

## 坑 2：绝对不要用对接后的 pdbqt 做参数化

AutoDock 会把非极性氢并进碳原子里（united-atom）。把对接产物的 pdbqt 转回 mol2，甜菜红素只剩 5 个氢（本该 26 个），而 `obabel -h` **补不回来**——因为在 united-atom 的价键视角下，这些碳的化合价看起来已经满了。

结果就是你拿着一个缺了 21 个氢的“配体”去参数化，拓扑彻底错。

正确做法：用原始 SDF 的全氢结构（C24 N2 O13 H26 = 65 原子）做参数化，再把它整体平移到对接 pose 的质心去坐到口袋里（见 [03](../03-system-setup/) 和 [scripts/place_ligand_at_pose.py](../scripts/place_ligand_at_pose.py)）。摆放的小偏差在平衡阶段会弛豫掉。

## 小结

这两个坑的共同点是：出错时程序不一定报错，跑出来的东西看着正常，但物理上是错的。所以参数化后一定要核对原子数和净电荷这两个数，对不上就别往下走。
