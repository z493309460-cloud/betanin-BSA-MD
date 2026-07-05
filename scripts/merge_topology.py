#!/usr/bin/env python3
"""
merge_topology.py

把 acpype 生成的配体拓扑合并进 pdb2gmx 生成的蛋白 topol.top。

GROMACS 拓扑有一条硬规则：所有 [ atomtypes ] 必须出现在任何 [ moleculetype ]
之前。acpype 的 LIG_GMX.itp 把 [ atomtypes ] 和配体的 [ moleculetype ] 放在同
一个文件里，直接 #include 会因为 atomtypes 出现在蛋白 moleculetype 之后而报错。

本脚本做三件事：
  1. 从 LIG_GMX.itp 拆出 [ atomtypes ] 块，插到 topol.top 的力场 include 之后、
     蛋白 [ moleculetype ] 之前；
  2. 把 LIG_GMX.itp 里 [ moleculetype ] 及之后的部分单独存为 LIG.itp，并追加
     POSRES_LIG 的位置限制开关；
  3. 在 topol.top 的 [ system ] 之前 #include "LIG.itp"，并在 [ molecules ]
     末尾加一行 "LIG 1"。

用法：
  python3 merge_topology.py <acpype_dir> <run_dir>
      acpype_dir 含 LIG_GMX.itp / posre_LIG.itp
      run_dir    含 pdb2gmx 生成的 topol.top（会被就地修改，先自动备份 .bak）
"""
import os
import shutil
import sys


def sec_idx(lines, name):
    for i, l in enumerate(lines):
        if l.strip().startswith("[") and name in l:
            return i
    return -1


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    acp, run = sys.argv[1], sys.argv[2]

    shutil.copy(os.path.join(run, "topol.top"), os.path.join(run, "topol.top.bak"))

    itp = open(os.path.join(acp, "LIG_GMX.itp")).readlines()
    at_i = sec_idx(itp, "atomtypes")
    mt_i = sec_idx(itp, "moleculetype")
    assert at_i >= 0 and mt_i > at_i, "在 LIG_GMX.itp 里找不到 atomtypes / moleculetype 段"
    atomtypes_block = itp[at_i:mt_i]
    lig_mol = itp[mt_i:]
    print("atomtypes 块 %d 行, 配体 moleculetype 块 %d 行" % (len(atomtypes_block), len(lig_mol)))

    # 写 LIG.itp（moleculetype + posres 开关）
    with open(os.path.join(run, "LIG.itp"), "w") as f:
        f.writelines(lig_mol)
        f.write('\n#ifdef POSRES_LIG\n#include "posre_LIG.itp"\n#endif\n')
    shutil.copy(os.path.join(acp, "posre_LIG.itp"), os.path.join(run, "posre_LIG.itp"))

    top = open(os.path.join(run, "topol.top")).readlines()

    # 1) 力场 include 之后插入 atomtypes
    out, done_at = [], False
    for l in top:
        out.append(l)
        if (not done_at) and "forcefield.itp" in l and l.strip().startswith("#include"):
            out.append("\n; --- ligand atomtypes (must precede any moleculetype) ---\n")
            out.extend(atomtypes_block)
            out.append("\n")
            done_at = True

    # 2) [ system ] 之前 include LIG.itp
    final, done_inc = [], False
    for l in out:
        if (not done_inc) and l.strip().startswith("[") and "system" in l:
            final.append('; --- include ligand topology ---\n#include "LIG.itp"\n\n')
            done_inc = True
        final.append(l)

    # 3) [ molecules ] 末尾加 LIG 1
    final.append("LIG                 1\n")
    open(os.path.join(run, "topol.top"), "w").writelines(final)

    print("atomtypes inserted=%s, LIG.itp included=%s" % (done_at, done_inc))
    assert done_at and done_inc, "插入失败，检查 topol.top 的段落名"
    print("done. 记得手动确认 topol.top 的 [ molecules ] 段：Protein_chain_A 1 / LIG 1")


if __name__ == "__main__":
    main()
