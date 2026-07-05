# 01 · 分子对接（AutoDock Vina）

用 Vina 把甜菜红素对接到 BSA 的药物结合位点，拿到一个合理的结合 pose，作为后续 MD 的起始构象。

## 蛋白准备

BSA 用 PDB `4F5S`。只保留 A 链的 `ATOM` 记录，去掉水、HETATM、脂肪酸配体：

```bash
# 从 4F5S.pdb 提取 A 链蛋白原子
grep '^ATOM' 4F5S.pdb | awk 'substr($0,22,1)=="A"' > BSA_chainA.pdb
# 加氢、赋电荷（pH 7.4），转 pdbqt
obabel BSA_chainA.pdb -O receptor.pdbqt -xr -p 7.4
```

本例的 `BSA_chainA.pdb`：4672 个 ATOM 记录，0 个 HETATM，单 A 链，583 残基。干净。

## 配体准备（仅对接用）

```bash
obabel betanin.sdf -O betanin.pdbqt -p 7.4
```

注意：这个 pdbqt 只用于对接。**参数化不能用对接产物**，原因见 [02](../02-ligand-parameterization/)。

## 结合位点与盒子

BSA 的药物结合位点是 Sudlow site I，位于 subdomain IIA，中心在 **Trp213** 附近。盒子以 Trp213 的 CA 为中心，24×24×24 Å，exhaustiveness 16。

```bash
vina --receptor receptor.pdbqt --ligand betanin.pdbqt \
     --center_x <Trp213_CA_x> --center_y <Trp213_CA_y> --center_z <Trp213_CA_z> \
     --size_x 24 --size_y 24 --size_z 24 \
     --exhaustiveness 16 --out betanin_docked.pdbqt
```

## pose 提取

```bash
# 取第一个 pose 转 mol2
obabel betanin_docked.pdbqt -f 1 -l 1 -O ligand_docked.mol2
```

`ligand_docked.mol2` 就是后面 MD 里配体就位用的目标 pose。

## 关于打分值

甜菜红素在 Sudlow site I 的结合打分约 **-7.8 kcal/mol**，是一个合理的强结合数值。早期出现过的“-12”这类数字通常是位点或打分设置的假象，不要当真。真正判断结合强弱要靠后续的 MD 轨迹稳定性和结合自由能，而不是对接打分。
