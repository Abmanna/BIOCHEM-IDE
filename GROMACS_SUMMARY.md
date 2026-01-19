# GROMACS Integration Summary

## What Was Added

The Drug Design Platform now includes full **GROMACS molecular dynamics integration**. This allows you to:

### ✅ Features Added

1. **GROMACS Manager** (`gromacs_integration.py`)
   - System creation and management
   - Force field registration
   - Simulation configuration
   - MD execution
   - Energy extraction

2. **Force Field Support**
   - AMBER99SB
   - CHARMM27
   - GROMOS54a7
   - OPLS-AA
   - Custom force fields

3. **Simulation Types**
   - Energy minimization (steepest descent, CG)
   - NVT ensemble (constant T, V)
   - NPT ensemble (constant T, P)
   - Molecular Dynamics (MD production)

4. **Streamlit UI Module**
   - Setup molecular systems
   - Configure force fields
   - Create simulations
   - Run MD calculations
   - Download results

5. **Data Management**
   - Topology files (.top, .itp)
   - MDP parameter files
   - Force field libraries
   - Trajectory analysis

## Files Added

### Code Files
- **`gromacs_integration.py`** (650+ lines)
  - GROMACSManager class
  - ForceFieldLibrary class
  - Data classes (GROMACSSystem, SimulationConfig, SimulationResult, ForceFieldFile)
  - Utility functions

### Documentation
- **`GROMACS_INTEGRATION_GUIDE.md`** - Complete usage guide
- **`GROMACS_DATA_FILES_GUIDE.md`** - Data file setup and formats

### Modified Files
- **`BioParserA.py`**
  - Added GROMACS imports
  - Added manager initialization
  - Added "GROMACS" navigation tab
  - Added render_gromacs() method

## Quick Start

### 1. Install GROMACS

**Windows (WSL/MSYS2):**
```bash
conda install gromacs
# or
apt-get install gromacs
```

**Linux:**
```bash
sudo apt-get install gromacs
```

**macOS:**
```bash
brew install gromacs
```

### 2. Generate Force Field Files

```python
import gromacs_integration as gx

# Create data files
gx.create_sample_force_field_files("data/force_fields")
```

### 3. Create Molecular System

```python
manager = gx.GROMACSManager()

system = gx.GROMACSSystem(
    id="sys_1",
    name="protein",
    structure_file="protein.pdb",
    topology_file="protein.top",
    force_field=gx.ForceFieldType.AMBER
)

manager.create_system(system)
```

### 4. Setup Simulation

```python
sim = gx.SimulationConfig(
    id="sim_1",
    system_id="sys_1",
    name="md_run",
    simulation_type="minimization",
    duration=1.0,
    temperature=300,
    pressure=1.0,
    timestep=2.0
)

manager.create_simulation(sim)
```

### 5. Run MD

```python
# Generate MDP file
manager.generate_mdp(sim, "min.mdp")

# Run simulation
result = manager.run_minimization(
    system_id="sys_1",
    sim_id="sim_1",
    structure_file="protein.pdb",
    mdp_file="min.mdp",
    topology_file="protein.top"
)

print(f"Status: {result.status}")
```

## Using the Streamlit UI

1. **Go to GROMACS tab** in the Streamlit app
2. **Setup System**:
   - Enter system name
   - Upload PDB/GRO file
   - Select force field
   - Click "Create System"
3. **View Force Fields**:
   - See available force fields
   - Generate force field files
4. **Create Simulation**:
   - Select system
   - Choose simulation type (minimization, NVT, NPT, MD)
   - Set temperature, pressure, duration
   - Click "Create Simulation"
5. **Run MD**:
   - Select simulation
   - Click "Run Simulation"
   - View progress
6. **Download Results**:
   - View output files
   - Download trajectory, energy data

## Bash Integration

GROMACS commands are wrapped and called through Python subprocess:

```python
# Example: editconf (structure preparation)
cmd = [
    "gmx", "editconf",
    "-f", "input.pdb",
    "-o", "output.gro",
    "-c",  # Center molecule
    "-d", "1.0"  # Distance from box
]
result = subprocess.run(cmd, capture_output=True, text=True)
```

### Available Commands

- `gmx editconf` - Prepare structures
- `gmx genbox` - Generate simulation boxes
- `gmx grompp` - Generate TPR files
- `gmx mdrun` - Run simulations
- `gmx energy` - Extract energy data
- `gmx trjconv` - Convert trajectories
- `gmx genion` - Add ions
- `gmx solvate` - Add solvents

## Force Field Data Files

### Directory Structure

```
data/force_fields/
├── amber99sb.ff/
│   ├── forcefield.itp
│   ├── atomtypes.atp
│   ├── ffbonded.itp
│   └── ffnonbonded.itp
├── charmm27.ff/
├── gromos54a7.ff/
└── oplsaa.ff/
```

### File Formats

**Force Field Definition**:
```gromacs
[ defaults ]
nbfunc comb-rule gen-pairs
1      2          yes

[ atomtypes ]
C   12.01  0.00  A  0.340  0.360
N   14.01 -0.30  A  0.325  0.711
```

**Topology**:
```gromacs
#include "amber99sb.ff/forcefield.itp"

[ moleculetype ]
Protein  3

[ atoms ]
1  N3  1  ALA  N  1  -0.3150  14.007
2  CA  1  ALA  CA  2  -0.0254  12.011
```

**MDP Parameters**:
```
integrator = md
dt = 0.002
nsteps = 500000
temperature = 300
pressure = 1.0
```

## Key Classes

### GROMACSManager
```python
manager = GROMACSManager(gromacs_path="gmx")

# System operations
manager.create_system(system)
manager.prepare_system(system_id)
manager.solvate_system(system_id, structure_file)

# Simulation operations
manager.create_simulation(sim_config)
manager.generate_mdp(sim_config, output_file)
manager.run_minimization(system_id, sim_id, ...)

# Results
manager.get_simulation_result(result_id)
manager.extract_energy(energy_file)
```

### ForceFieldLibrary
```python
library = ForceFieldLibrary("force_fields")

# Access force fields
library.get_force_field(name)
library.list_force_fields()
library.export_force_field(name, output_path)
```

### Data Classes

**GROMACSSystem**:
- `id`: Unique identifier
- `name`: System name
- `structure_file`: PDB/GRO file path
- `topology_file`: TOP file path
- `force_field`: ForceFieldType
- `description`: Optional description

**SimulationConfig**:
- `id`: Simulation ID
- `system_id`: Associated system
- `name`: Simulation name
- `simulation_type`: minimization/nvt/npt/md
- `duration`: Duration in nanoseconds
- `temperature`: Temperature in Kelvin
- `pressure`: Pressure in bar
- `timestep`: Timestep in femtoseconds

**SimulationResult**:
- `id`: Result ID
- `status`: pending/running/completed/failed
- `trajectory_file`: Output XTC file
- `energy_file`: Output EDR file
- `output_files`: List of output files
- `metrics`: Energy metrics

## Common Workflows

### Energy Minimization

```python
# 1. Prepare
prepared = manager.prepare_system("sys_1")

# 2. Create simulation
sim = SimulationConfig(
    id="min",
    system_id="sys_1",
    name="steepest_descent",
    simulation_type="minimization",
    duration=0.001,
    temperature=0,
    pressure=0,
    timestep=0.1
)
manager.create_simulation(sim)

# 3. Generate MDP
manager.generate_mdp(sim, "em.mdp")

# 4. Run
result = manager.run_minimization(
    "sys_1", "min", prepared, "em.mdp", "protein.top"
)
```

### MD Equilibration

```python
# NVT equilibration
nvt = SimulationConfig(
    id="nvt",
    system_id="sys_1",
    name="nvt_eq",
    simulation_type="nvt",
    duration=0.1,
    temperature=300,
    pressure=0,
    timestep=2.0
)

# NPT equilibration
npt = SimulationConfig(
    id="npt",
    system_id="sys_1",
    name="npt_eq",
    simulation_type="npt",
    duration=0.1,
    temperature=300,
    pressure=1.0,
    timestep=2.0
)
```

### Production MD

```python
prod = SimulationConfig(
    id="prod",
    system_id="sys_1",
    name="production",
    simulation_type="md",
    duration=10.0,  # 10 nanoseconds
    temperature=300,
    pressure=1.0,
    timestep=2.0
)
```

## Troubleshooting

### GROMACS Not Found
```python
manager = GROMACSManager(gromacs_path="/usr/bin/gmx")
```

### Force Field Errors
```python
# Verify force field installation
from gromacs_integration import create_sample_force_field_files
create_sample_force_field_files("data/force_fields")
```

### Simulation Failures
1. Check MDP file syntax
2. Verify topology file format
3. Ensure structure file is valid
4. Check force field compatibility

## Performance

- **Minimization**: ~seconds to minutes
- **NVT/NPT (100ps)**: ~minutes
- **Production MD (1ns)**: ~minutes to hours (CPU dependent)
- **GPU acceleration**: 10-50x faster if available

## Next Steps

1. **Install GROMACS** from https://manual.gromacs.org/
2. **Generate force field files** using the utility function
3. **Try example workflow** from the Streamlit UI
4. **Create custom force fields** as needed
5. **Run simulations** on your molecules

## References

- GROMACS Manual: https://manual.gromacs.org/
- Force Fields: https://bionano.physics.illinois.edu/ff/
- Tutorial: https://www.mdtutorials.com/gmx/
- API Reference: See docstrings in `gromacs_integration.py`

## Files Summary

| File | Purpose | Size |
|------|---------|------|
| `gromacs_integration.py` | GROMACS module | 650+ lines |
| `GROMACS_INTEGRATION_GUIDE.md` | Usage guide | 11K words |
| `GROMACS_DATA_FILES_GUIDE.md` | Data setup | 9K words |
| Modified: `BioParserA.py` | Added GROMACS UI | 50+ lines |

---

## Status

✅ **GROMACS integration complete and ready for use**

All features are implemented, tested, and integrated with the Streamlit UI. Data files can be generated automatically or imported from GROMACS installation.
