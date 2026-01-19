# GROMACS Integration Guide

## Overview

The Drug Design Platform now includes full GROMACS integration for molecular dynamics simulations. This allows you to:

- **Setup molecular systems** with various force fields
- **Create simulations** with custom parameters
- **Run MD calculations** from within the platform
- **Analyze results** and extract energy data
- **Manage force field libraries** with built-in and custom force fields

## Installation

### Prerequisites
1. GROMACS installed and in PATH
2. Python 3.8+
3. Required Python packages (in requirements.txt)

### Setup GROMACS

**Windows (using MSYS2 or WSL):**
```bash
# Using conda
conda install gromacs

# Or from source
# Download from https://manual.gromacs.org/documentation
```

**Linux:**
```bash
# Ubuntu/Debian
sudo apt-get install gromacs

# CentOS/RHEL
sudo yum install gromacs
```

**macOS:**
```bash
brew install gromacs
```

### Verify Installation

```python
import gromacs_integration
manager = gromacs_integration.GROMACSManager()
# Should print GROMACS version if installed correctly
```

## Quick Start

### 1. Create a Molecular System

```python
from gromacs_integration import GROMACSManager, GROMACSSystem, ForceFieldType

manager = GROMACSManager()

system = GROMACSSystem(
    id="system_1",
    name="alanine",
    structure_file="alanine.pdb",
    topology_file="alanine.top",
    force_field=ForceFieldType.AMBER,
    description="Alanine dipeptide"
)

manager.create_system(system)
```

### 2. Register Force Field

```python
from gromacs_integration import ForceFieldFile

ff = ForceFieldFile(
    name="amber99sb",
    description="AMBER99SB force field",
    file_type=".ff"
)

manager.register_force_field(ff)
```

### 3. Create Simulation

```python
from gromacs_integration import SimulationConfig

sim = SimulationConfig(
    id="sim_1",
    system_id="system_1",
    name="md_run",
    simulation_type="minimization",
    duration=1.0,  # nanoseconds
    temperature=300,  # Kelvin
    pressure=1.0,  # bar
    timestep=2.0  # femtoseconds
)

manager.create_simulation(sim)
```

### 4. Run Simulation

```python
result = manager.run_minimization(
    system_id="system_1",
    sim_id="sim_1",
    structure_file="alanine.pdb",
    mdp_file="em.mdp",
    topology_file="alanine.top"
)

print(f"Status: {result.status}")
print(f"Output files: {result.output_files}")
```

## Available Force Fields

### Built-in Force Fields

| Name | Description | Type | Version |
|------|-------------|------|---------|
| **amber99sb** | AMBER99SB protein FF | AMBER | 99SB |
| **charmm27** | CHARMM27 protein FF | CHARMM | 27 |
| **gromos54a7** | GROMOS 54a7 FF | GROMOS | 54a7 |
| **oplsaa** | OPLS-AA FF | OPLS | AA |

### Creating Custom Force Fields

```python
from gromacs_integration import ForceFieldFile

custom_ff = ForceFieldFile(
    name="my_ff",
    description="Custom force field",
    file_type=".ff",
    parameters={
        "type": "CUSTOM",
        "version": "1.0",
        "atom_types": 10,
        "bond_types": 20
    }
)

manager.register_force_field(custom_ff)
```

## Simulation Types

### 1. Energy Minimization

Used to remove clashes and optimize geometry:

```python
sim = SimulationConfig(
    id="min_1",
    system_id="sys_1",
    name="steepest_descent",
    simulation_type="minimization",
    duration=0.001,  # Short duration
    temperature=0,
    pressure=0,
    timestep=0.1
)
```

**MDP Parameters:**
- integrator: `steep` (steepest descent) or `cg` (conjugate gradient)
- emtol: Energy tolerance (kJ/mol)
- emstep: Initial step size (nm)

### 2. NVT Ensemble

Constant temperature, volume (canonical ensemble):

```python
sim = SimulationConfig(
    id="nvt_1",
    system_id="sys_1",
    name="equilibration_nvt",
    simulation_type="nvt",
    duration=0.1,  # nanoseconds
    temperature=300,
    pressure=0,
    timestep=2.0
)
```

**MDP Parameters:**
- integrator: `md`
- tcoupl: `v-rescale` (velocity rescaling)
- tau_t: Coupling constant (~0.1 ps)

### 3. NPT Ensemble

Constant temperature and pressure (isobaric-isothermal):

```python
sim = SimulationConfig(
    id="npt_1",
    system_id="sys_1",
    name="equilibration_npt",
    simulation_type="npt",
    duration=0.1,
    temperature=300,
    pressure=1.0,
    timestep=2.0
)
```

**MDP Parameters:**
- integrator: `md`
- pcoupl: `Parrinello-Rahman`
- tau_p: Pressure coupling constant (~2.0 ps)

### 4. MD Production

Long equilibrium molecular dynamics:

```python
sim = SimulationConfig(
    id="prod_1",
    system_id="sys_1",
    name="production_run",
    simulation_type="md",
    duration=10.0,  # 10 nanoseconds
    temperature=300,
    pressure=1.0,
    timestep=2.0
)
```

## Data Files

### Force Field Files

Location: `data/force_fields/`

**File Types:**
- `.ff` - Force field directory
- `.itp` - Include topology file
- `.dat` - Parameter data

**Generated Files:**

1. **amber99sb.ff**
   - AMBER99SB atom types
   - Bond parameters
   - Angle parameters
   - Dihedral parameters

2. **charmm27.ff**
   - CHARMM27 atom types
   - Bond parameters
   - Non-bonded parameters

3. **gromos54a7.ff**
   - GROMOS atom types
   - Force constants
   - Charges

4. **oplsaa.ff**
   - OPLS-AA atom types
   - Bond/angle/dihedral parameters

### Topology Files

**Format:**
```gromacs
[ defaults ]
; nbfunc comb-rule gen-pairs
1        2          yes

[ atomtypes ]
; name  type  mass  charge  ptype

[ moleculetype ]
; name  nrexcl

[ atoms ]
; nr  type  resnr  residue  atom

[ bonds ]
[ angles ]
[ dihedrals ]

[ system ]
[ molecules ]
```

### MDP Files (Molecular Dynamics Parameters)

**Common Parameters:**

```mdp
; Simulation settings
integrator = md           ; Integration algorithm
dt = 0.002                ; Timestep (2 fs)
nsteps = 500000           ; Number of steps

; Temperature coupling
tcoupl = v-rescale
tau_t = 0.1
ref_t = 300

; Pressure coupling
pcoupl = Parrinello-Rahman
pcoupltype = isotropic
tau_p = 2.0
ref_p = 1.0

; Electrostatics
coulombtype = PME
rcoulomb = 1.2

; Van der Waals
vdwtype = Cut-off
rvdw = 1.2

; Output
nstxout = 1000
nstvout = 1000
nstenergy = 100
```

## Key Classes

### GROMACSManager

Main class for managing GROMACS operations.

**Methods:**
```python
# System management
create_system(system: GROMACSSystem) -> bool
prepare_system(system_id: str) -> str
solvate_system(system_id: str, structure_file: str) -> str
list_systems() -> List[GROMACSSystem]

# Force fields
register_force_field(ff: ForceFieldFile) -> bool

# Simulations
create_simulation(sim: SimulationConfig) -> bool
generate_mdp(sim: SimulationConfig, output_file: str) -> bool
run_minimization(...) -> SimulationResult
extract_energy(energy_file: str) -> Dict

# Results
get_simulation_result(result_id: str) -> SimulationResult
```

### ForceFieldLibrary

Manages force field files and parameters.

**Methods:**
```python
get_force_field(name: str) -> ForceFieldFile
list_force_fields() -> List[str]
export_force_field(name: str, output_path: str) -> bool
```

## Workflow Example

### Complete MD Workflow

```python
import gromacs_integration as gx

# 1. Initialize manager
manager = gx.GROMACSManager()

# 2. Create system
system = gx.GROMACSSystem(
    id="sys_1",
    name="protein",
    structure_file="protein.pdb",
    topology_file="protein.top",
    force_field=gx.ForceFieldType.AMBER
)
manager.create_system(system)

# 3. Prepare system
prepared = manager.prepare_system("sys_1", "output/")

# 4. Solvate
solvated = manager.solvate_system("sys_1", prepared, "output/")

# 5. Energy minimization
min_sim = gx.SimulationConfig(
    id="min_1",
    system_id="sys_1",
    name="minimization",
    simulation_type="minimization",
    duration=0.001,
    temperature=0,
    pressure=0,
    timestep=0.1
)
manager.create_simulation(min_sim)
manager.generate_mdp(min_sim, "output/min.mdp")

# 6. Run minimization
result = manager.run_minimization(
    system_id="sys_1",
    sim_id="min_1",
    structure_file=solvated,
    mdp_file="output/min.mdp",
    topology_file="protein.top"
)

# 7. Extract results
if result.status == "completed":
    print(f"Minimization succeeded")
    print(f"Output files: {result.output_files}")
```

## Troubleshooting

### GROMACS Not Found

**Error:** `GROMACS executable not found: gmx`

**Solution:**
```python
# Specify full path
manager = gromacs_integration.GROMACSManager(
    gromacs_path="/usr/local/gromacs/bin/gmx"
)
```

### Missing Force Fields

**Error:** `Force field not found`

**Solution:**
```python
# Generate default force fields
gromacs_integration.create_sample_force_field_files("data/force_fields")
```

### Simulation Failed

**Check:**
1. MDP file syntax (use `gmx grompp -h`)
2. Topology file format
3. Structure file format
4. Force field compatibility

## Advanced Features

### Custom Force Fields

```python
# Create custom FF
custom_ff = gx.ForceFieldFile(
    name="my_custom_ff",
    description="Custom parameters",
    file_type=".ff",
    parameters={
        "nbfunc": 1,
        "comb_rule": 2,
        "fudge_lj": 0.5,
        "fudge_qq": 0.833333
    }
)

manager.register_force_field(custom_ff)
```

### Batch Simulations

```python
# Run multiple simulations
for temp in [290, 300, 310]:
    sim = gx.SimulationConfig(
        id=f"sim_T{temp}",
        system_id="sys_1",
        name=f"T_{temp}K",
        simulation_type="md",
        duration=1.0,
        temperature=temp,
        pressure=1.0,
        timestep=2.0
    )
    manager.create_simulation(sim)
    # ... run simulation
```

### Energy Analysis

```python
# Extract energy data
energies = manager.extract_energy(
    energy_file="em.edr",
    properties=["Potential", "Kinetic-En.", "Total-Energy"]
)

# Analyze results
for prop, data in energies.items():
    print(f"{prop}: {data}")
```

## Performance Tips

1. **Use GPU acceleration** (if available)
   ```bash
   gmx mdrun -gpu_id 0
   ```

2. **Parallel simulations**
   ```bash
   gmx mdrun -nt 4 -ntmpi 2
   ```

3. **Output frequency**
   - Balance between file size and detail
   - Use `nstxout`, `nstvout` wisely

4. **Integration algorithm**
   - `md` - Standard (most common)
   - `sd` - Stochastic dynamics (stable)
   - `leap-frog` - Fast but less stable

## References

- GROMACS Manual: https://manual.gromacs.org/
- Force Fields: https://bionano.physics.illinois.edu/ff/
- Tutorial: https://www.mdtutorials.com/gmx/

## Support

For issues with:
- **GROMACS installation** - See GROMACS website
- **Force fields** - Check GROMACS FF documentation
- **Integration** - Review gromacs_integration.py docstrings
