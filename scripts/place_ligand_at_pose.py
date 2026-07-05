#!/usr/bin/env python3
"""
place_ligand_at_pose.py

把 acpype 生成的全氢配体结构 (LIG_GMX.gro) 刚体平移到分子对接 pose 的质心，
让配体坐落在蛋白结合口袋里。

为什么不能直接用对接后的坐标：
  AutoDock 输出的 pose 会把非极性氢并进碳里，甜菜红素回来只剩 5 个氢（本该 26 个），
  原子数和顺序都和参数化用的全氢结构对不上。所以正确做法是——
  用全氢结构做参数化，再把它整体平移到对接 pose 的重原子质心。
  两者重原子数一致（甜菜红素 C24 N2 O13 = 39 个重原子），质心对齐即可，
  轻微的摆放偏差在能量最小化和平衡阶段会自然弛豫掉。

坐标系说明：
  pdb2gmx 不改变坐标（只把 Å 换算成 nm），所以蛋白 .gro 与对接用的
  受体 PDB 处于同一坐标系。对接 pose (mol2, 单位 Å) 除以 10 就是目标质心 (nm)。

用法：
  python3 place_ligand_at_pose.py <docked_pose.mol2> <LIG_GMX.gro> <output.gro>
"""
import sys


def mol2_heavy_com(path):
    """读 mol2 文件，返回重原子质心 (x, y, z) 和重原子数。"""
    xs, ys, zs = [], [], []
    in_atoms = False
    for line in open(path):
        if line.startswith("@<TRIPOS>ATOM"):
            in_atoms = True
            continue
        if line.startswith("@<TRIPOS>"):
            if in_atoms:
                break
            continue
        if in_atoms and line.strip():
            p = line.split()
            if len(p) < 6:
                continue
            elem = p[5].split(".")[0]
            if elem.upper() != "H":
                try:
                    xs.append(float(p[2]))
                    ys.append(float(p[3]))
                    zs.append(float(p[4]))
                except ValueError:
                    continue
    n = len(xs)
    return (sum(xs) / n, sum(ys) / n, sum(zs) / n), n


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(1)
    pose_mol2, lig_gro, out_gro = sys.argv[1:4]

    com_dock, nd = mol2_heavy_com(pose_mol2)
    target = (com_dock[0] / 10, com_dock[1] / 10, com_dock[2] / 10)  # Å -> nm
    print("docked pose heavy COM (A): %.3f %.3f %.3f  N_heavy=%d"
          % (com_dock[0], com_dock[1], com_dock[2], nd))
    print("target COM (nm):           %.3f %.3f %.3f" % target)

    lines = open(lig_gro).readlines()
    n = int(lines[1])
    atoms = lines[2:2 + n]

    hx, hy, hz = [], [], []
    for line in atoms:
        if not line[10:15].strip().startswith("H"):
            hx.append(float(line[20:28]))
            hy.append(float(line[28:36]))
            hz.append(float(line[36:44]))
    nh = len(hx)
    com = (sum(hx) / nh, sum(hy) / nh, sum(hz) / nh)
    print("ligand fullH heavy COM (nm): %.3f %.3f %.3f  N_heavy=%d"
          % (com[0], com[1], com[2], nh))

    if nh != nd:
        print("WARNING: 重原子数不一致 (%d vs %d)，检查是不是用错了结构文件" % (nh, nd))

    dx, dy, dz = target[0] - com[0], target[1] - com[1], target[2] - com[2]
    print("shift (nm): %.3f %.3f %.3f" % (dx, dy, dz))

    out = [lines[0], lines[1]]
    for line in atoms:
        x = float(line[20:28]) + dx
        y = float(line[28:36]) + dy
        z = float(line[36:44]) + dz
        rest = line[44:] if len(line) > 44 else "\n"
        out.append(line[:20] + "%8.3f%8.3f%8.3f" % (x, y, z) + rest)
    out.append(lines[2 + n])  # box line
    open(out_gro, "w").writelines(out)
    print("wrote %s (%d atoms)" % (out_gro, n))


if __name__ == "__main__":
    main()
