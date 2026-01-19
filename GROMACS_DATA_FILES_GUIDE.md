# GROMACS Data Files Setup Guide

## Directory Structure

After integration, your project should have:

```
AdvanceCADD/
├── gromacs_integration.py      # GROMACS module
├── GROMACS_INTEGRATION_GUIDE.md # This guide
├── data/
│   ├── force_fields/
│   │   ├── amber99sb.ff/
│   │   │   ├── forcefield.itp
│   │   │   ├── atomtypes.atp
│   │   │   ├── bondtypes.itp
│   │   │   └── ...
│   │   ├── charmm27.ff/
│   │   ├── gromos54a7.ff/
│   │   └── oplsaa.ff/
│   ├── topologies/
│   │   ├── protein.top
│   │   ├── water.itp
│   │   └── ions.itp
│   └── structures/
│       ├── sample.pdb
│       ├── sample.gro
│       └── spc216.gro
└── simulations/
    ├── output/
    │   ├── trajectory.xtc
    │   ├── energy.edr
    │   └── confout.gro
    └── parameters/
        ├── minimization.mdp
        ├── nvt.mdp
        ├── npt.mdp
        └── md.mdp
```

## Creating Force Field Data Files

### Method 1: Automatic Generation

Use the built-in function:

```python
import gromacs_integration as gx

# Create force field files automatically
gx.create_sample_force_field_files("data/force_fields")
```

This generates:
- `amber99sb.ff` - AMBER99SB force field
- `charmm27.ff` - CHARMM27 force field
- `gromos54a7.ff` - GROMOS 54a7 force field
- `oplsaa.ff` - OPLS-AA force field

### Method 2: Manual Setup (Linux/macOS)

Copy GROMACS force fields:

```bash
# Find GROMACS share directory
GMXDIR=$(gmx -d | head -1)

# Copy force fields
cp -r $GMXDIR/force_fields/amber99sb.ff data/force_fields/
cp -r $GMXDIR/force_fields/charmm27.ff data/force_fields/
cp -r $GMXDIR/force_fields/gromos54a7.ff data/force_fields/
```

### Method 3: Download from GROMACS Repository

```bash
# Download force fields
wget https://ftp.gromacs.org/pub/gromacs/gromacs-2020/ffu/amber99sb.ff.tgz
tar xzf amber99sb.ff.tgz -C data/force_fields/
```

## Force Field File Formats

### Force Field Structure

Each force field directory contains:

**forcefield.itp** - Main force field file
```
[ defaults ]
nbfunc comb-rule gen-pairs fudge-lj fudge-qq
1      2          yes       0.5      0.833333

#include "atomtypes.atp"
#include "ffbonded.itp"
#include "ffnonbonded.itp"
```

**atomtypes.atp** - Atom type definitions
```
[ atomtypes ]
; name  number   mass   charge   ptype   sigma   epsilon
C        6      12.01    0.00      A    0.340   0.360
N        7      14.01   -0.30      A    0.325   0.711
O        8      16.00   -0.57      A    0.296   0.502
H        1       1.008   0.00      A    0.259   0.063
```

**ffbonded.itp** - Bond, angle, dihedral parameters
```
[ bondtypes ]
; i    j  func      b0        kb
C      O   1    0.1230  476976.0
N      C   1    0.1335  389049.0

[ angletypes ]
; i    j    k  func      a0       ka
N      C    O   1    122.50   669.4

[ dihedraltypes ]
; i    j    k    l  func    c0    c1    c2
C      N    C    C   3       0     0     1
```

**ffnonbonded.itp** - VdW and electrostatic parameters
```
[ nonbond_params ]
; i    j  func      sigma    epsilon
C      N   1    0.3400    0.3400
```

## Topology File Format

Create `.top` files for your molecules:

```gromacs
; Topology file for protein
; Created with GROMACS

#include "amber99sb.ff/forcefield.itp"
#include "amber99sb.ff/tip4p.itp"

[ moleculetype ]
; name  nrexcl
Protein     3

[ atoms ]
; nr type resnr residue atom cgnr   charge    mass
1  N3   1   ALA   N    1   -0.3150  14.007
2  CA   1   ALA   CA   2   -0.0254  12.011
3  C    1   ALA   C    3    0.6163  12.011
4  O    1   ALA   O    4   -0.5722  15.999

[ bonds ]
; ai aj funct c0 c1
1 2 1 0.1449 319415.0
2 3 1 0.1530 265265.0
3 4 1 0.1230 476976.0

[ angles ]
; ai aj ak funct c0 c1
1 2 3 1 111.10 418.4
2 3 4 1 120.40 669.4

[ dihedrals ]
; ai aj ak al funct c0 c1 c2 c3
1 2 3 4 1 180.0 3.625 2

[ system ]
Protein in water

[ molecules ]
Protein  1
```

## MDP Parameter Files

Create parameter files for different simulation types:

### minimization.mdp
```gromacs
; Energy minimization parameters
title = Steepest Descent Minimization
define = -DFLEXIBLE

; Simulation
integrator = steep
nsteps = 5000
emtol = 100.0
emstep = 0.01

; Output
nstenergy = 100
nstlog = 100
```

### nvt.mdp
```gromacs
; NVT equilibration
title = NVT Equilibration
define = -DPOSRES

; Simulation
integrator = md
nsteps = 50000
dt = 0.002

; Temperature coupling
tcoupl = v-rescale
tau_t = 0.1
ref_t = 300

; Other settings
nstlog = 500
nstenergy = 500
nstxout = 500
```

### npt.mdp
```gromacs
; NPT equilibration
title = NPT Equilibration

; Simulation
integrator = md
nsteps = 100000
dt = 0.002

; Temperature coupling
tcoupl = v-rescale
tau_t = 0.1
ref_t = 300

; Pressure coupling
pcoupl = Parrinello-Rahman
pcoupltype = isotropic
tau_p = 2.0
ref_p = 1.0
compressibility = 4.5e-5

; Other settings
nstlog = 1000
nstenergy = 1000
```

### md.mdp
```gromacs
; MD production run
title = Production MD

; Simulation
integrator = md
nsteps = 500000
dt = 0.002

; Temperature coupling
tcoupl = v-rescale
tau_t = 0.1
ref_t = 300

; Pressure coupling
pcoupl = Parrinello-Rahman
pcoupltype = isotropic
tau_p = 2.0
ref_p = 1.0

; Output
nstlog = 1000
nstenergy = 1000
nstxout = 1000
```

## Input Structure Files

### PDB Format (Protein Data Bank)

```pdb
HEADER    SAMPLE PROTEIN                  01-JAN-26   1XYZ              
TITLE     SAMPLE STRUCTURE FOR GROMACS SIMULATION
ATOM      1  N   ALA A   1       0.000   0.000   0.000  1.00  0.00           N
ATOM      2  CA  ALA A   1       1.458   0.000   0.000  1.00  0.00           C
ATOM      3  C   ALA A   1       2.009   1.420   0.000  1.00  0.00           C
ATOM      4  O   ALA A   1       1.251   2.381   0.000  1.00  0.00           O
ATOM      5  CB  ALA A   1       1.988  -0.760  -1.206  1.00  0.00           C
END
```

### GRO Format (GROMACS)

```
Generated by gromacs conversion
    5
    1ALA      N    1   0.000   0.000   0.000
    1ALA     CA    2   0.146   0.000   0.000
    1ALA      C    3   0.201   0.142   0.000
    1ALA      O    4   0.125   0.238   0.000
    1ALA     CB    5   0.199  -0.076  -0.121
 1.0 1.0 1.0
```

## Water Model Files

### SPC/E Water (spc216.gro)

GROMACS includes standard water models in `$GMXDIR/gromacs/top/`

Location after installation:
```bash
# Linux/macOS
$GMXDIR/share/gromacs/top/spc216.gro

# Windows (if using MSYS2/WSL)
/opt/gromacs/share/gromacs/top/spc216.gro
```

Copy to your data directory:
```bash
cp $GMXDIR/share/gromacs/top/spc216.gro data/structures/
```

## Bash Script Integration

### run_simulation.bash

```bash
#!/bin/bash
# GROMACS simulation runner

GROMACS_PATH=${1:-gmx}
STRUCTURE=${2:-structure.pdb}
TOPOLOGY=${3:-topology.top}
MDP_DIR=${4:-.}

# Prepare structure
echo "Preparing structure..."
$GROMACS_PATH editconf -f $STRUCTURE -o processed.gro -c -d 1.0

# Run energy minimization
echo "Energy minimization..."
$GROMACS_PATH grompp -f $MDP_DIR/em.mdp -c processed.gro -p $TOPOLOGY -o em.tpr
$GROMACS_PATH mdrun -v -deffnm em

# NVT equilibration
echo "NVT equilibration..."
$GROMACS_PATH grompp -f $MDP_DIR/nvt.mdp -c em.gro -p $TOPOLOGY -o nvt.tpr
$GROMACS_PATH mdrun -v -deffnm nvt

# NPT equilibration
echo "NPT equilibration..."
$GROMACS_PATH grompp -f $MDP_DIR/npt.mdp -c nvt.gro -p $TOPOLOGY -o npt.tpr
$GROMACS_PATH mdrun -v -deffnm npt

# Production MD
echo "Production MD..."
$GROMACS_PATH grompp -f $MDP_DIR/md.mdp -c npt.gro -p $TOPOLOGY -o md.tpr
$GROMACS_PATH mdrun -v -deffnm md

echo "Simulation complete!"
```

Usage:
```bash
bash run_simulation.bash gmx structure.pdb topology.top ./parameters/
```

## Integration with Streamlit UI

The GROMACS module is available in the Streamlit app under the "GROMACS" tab:

1. **Setup System** - Upload PDB/GRO files
2. **Force Fields** - View and manage force fields
3. **Create Simulation** - Configure simulation parameters
4. **Run MD** - Execute simulations
5. **Results** - Download and analyze output

## Troubleshooting

### Force Field Not Found

```python
# Check available force fields
manager = gromacs_integration.GROMACSManager()
print(manager.force_field_library.list_force_fields())

# Generate if missing
gromacs_integration.create_sample_force_field_files()
```

### Invalid Topology

Check topology file format:
```bash
gmx grompp -f em.mdp -c structure.gro -p topology.top -o test.tpr -v
```

### Memory Issues

Reduce number of atoms or simulation box size in MDP file.

## References

- GROMACS Force Fields: https://manual.gromacs.org/current/user-guide/force-fields/
- File Formats: https://manual.gromacs.org/documentation/
- Tutorials: https://www.mdtutorials.com/gmx/
