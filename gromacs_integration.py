# gromacs_integration.py - GROMACS Integration for Drug Design Platform

import subprocess
import os
import json
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from enum import Enum
import shutil
import trace_setup

# Initialize tracer and logger
tracer = trace_setup.init_tracing('GROMACSIntegration')
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
import contextlib


class ForceFieldType(Enum):
    """Available GROMACS force fields"""
    AMBER = "amber"
    CHARMM = "charmm"
    GROMOS = "gromos"
    OPLS = "opls"
    CUSTOM = "custom"


class GMXCommand(Enum):
    """Common GROMACS commands"""
    EDITCONF = "gmx editconf"
    GENBOX = "gmx genbox"
    GROMPP = "gmx grompp"
    MDRUN = "gmx mdrun"
    PDBCONV = "gmx pdbconv"
    ENERGY = "gmx energy"
    TRAJ = "gmx trjconv"
    GENION = "gmx genion"
    GENMDP = "gmx genmdp"
    SOLVATE = "gmx solvate"


@dataclass
class ForceFieldFile:
    """Force field file information"""
    name: str
    description: str
    file_type: str  # .itp, .dat, .ff
    path: Optional[str] = None
    content: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class GROMACSSystem:
    """GROMACS molecular system"""
    id: str
    name: str
    structure_file: str  # .pdb, .gro
    topology_file: str   # .top
    force_field: ForceFieldType
    description: str = ""
    properties: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    modified_at: datetime = field(default_factory=datetime.now)


@dataclass
class SimulationConfig:
    """Simulation configuration"""
    id: str
    system_id: str
    name: str
    simulation_type: str  # "minimization", "nvt", "npt", "md"
    duration: float  # in nanoseconds
    temperature: float  # in Kelvin
    pressure: float  # in bar
    timestep: float  # in fs
    parameters: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class SimulationResult:
    """Simulation result"""
    id: str
    simulation_id: str
    status: str  # "pending", "running", "completed", "failed"
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    trajectory_file: Optional[str] = None
    energy_file: Optional[str] = None
    log_file: Optional[str] = None
    output_files: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)


class GROMACSManager:
    """Manages GROMACS simulations"""
    
    def __init__(self, gromacs_path: str = "gmx"):
        """
        Initialize GROMACS manager
        
        Args:
            gromacs_path: Path to GROMACS executable or 'gmx' if in PATH
        """
        self.gromacs_path = gromacs_path
        self.systems: Dict[str, GROMACSSystem] = {}
        self.simulations: Dict[str, SimulationConfig] = {}
        self.results: Dict[str, SimulationResult] = {}
        self.force_fields: Dict[str, ForceFieldFile] = {}
        self._verify_installation()
    
    def _verify_installation(self) -> bool:
        """Verify GROMACS is installed and accessible"""
        with tracer.start_as_current_span("GROMACSManager._verify_installation") if tracer else contextlib.nullcontext():
            try:
                result = subprocess.run(
                    [self.gromacs_path, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    logger.info(f"GROMACS found: {result.stdout.split()[0]}")
                    return True
                else:
                    logger.error("GROMACS not found or not in PATH")
                    return False
            except FileNotFoundError:
                logger.error(f"GROMACS executable not found: {self.gromacs_path}")
                return False
            except Exception as e:
                logger.error(f"Error verifying GROMACS: {e}")
                return False
    
    def register_force_field(self, ff: ForceFieldFile) -> bool:
        """Register a force field"""
        with tracer.start_as_current_span("GROMACSManager.register_force_field") if tracer else contextlib.nullcontext():
            try:
                self.force_fields[ff.name] = ff
                logger.info(f"Registered force field: {ff.name}")
                return True
            except Exception as e:
                logger.error(f"Error registering force field: {e}")
                return False
    
    def create_system(self, system: GROMACSSystem) -> bool:
        """Create a new molecular system"""
        with tracer.start_as_current_span("GROMACSManager.create_system") if tracer else contextlib.nullcontext():
            try:
                # Verify structure file exists
                if not os.path.exists(system.structure_file):
                    logger.error(f"Structure file not found: {system.structure_file}")
                    return False
                
                self.systems[system.id] = system
                logger.info(f"Created system: {system.name}")
                return True
            except Exception as e:
                logger.error(f"Error creating system: {e}")
                return False
    
    def prepare_system(self, system_id: str, output_dir: str = ".") -> Optional[str]:
        """
        Prepare system with editconf
        
        Returns:
            Path to processed structure file
        """
        with tracer.start_as_current_span("GROMACSManager.prepare_system") if tracer else contextlib.nullcontext():
            try:
                system = self.systems.get(system_id)
                if not system:
                    logger.error(f"System not found: {system_id}")
                    return None
                
                output_file = os.path.join(output_dir, f"{system.name}_processed.gro")
                
                cmd = [
                    self.gromacs_path, "editconf",
                    "-f", system.structure_file,
                    "-o", output_file,
                    "-c",  # Center molecule
                    "-d", "1.0"  # Distance from box edge
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                
                if result.returncode == 0:
                    logger.info(f"System prepared: {output_file}")
                    return output_file
                else:
                    logger.error(f"editconf failed: {result.stderr}")
                    return None
            except Exception as e:
                logger.error(f"Error preparing system: {e}")
                return None
    
    def solvate_system(self, system_id: str, structure_file: str, 
                      output_dir: str = ".") -> Optional[str]:
        """
        Solvate system with water
        
        Returns:
            Path to solvated structure file
        """
        with tracer.start_as_current_span("GROMACSManager.solvate_system") if tracer else contextlib.nullcontext():
            try:
                system = self.systems.get(system_id)
                if not system:
                    logger.error(f"System not found: {system_id}")
                    return None
                
                output_file = os.path.join(output_dir, f"{system.name}_solv.gro")
                
                cmd = [
                    self.gromacs_path, "solvate",
                    "-cp", structure_file,
                    "-cs", "spc216.gro",
                    "-o", output_file,
                    "-p", system.topology_file
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                
                if result.returncode == 0:
                    logger.info(f"System solvated: {output_file}")
                    return output_file
                else:
                    logger.error(f"solvate failed: {result.stderr}")
                    return None
            except Exception as e:
                logger.error(f"Error solvating system: {e}")
                return None
    
    def create_simulation(self, sim_config: SimulationConfig) -> bool:
        """Create simulation configuration"""
        with tracer.start_as_current_span("GROMACSManager.create_simulation") if tracer else contextlib.nullcontext():
            try:
                self.simulations[sim_config.id] = sim_config
                logger.info(f"Created simulation: {sim_config.name}")
                return True
            except Exception as e:
                logger.error(f"Error creating simulation: {e}")
                return False
    
    def generate_mdp(self, sim_config: SimulationConfig, output_file: str) -> bool:
        """
        Generate MDP (molecular dynamics parameters) file
        
        Args:
            sim_config: Simulation configuration
            output_file: Path to output MDP file
        """
        with tracer.start_as_current_span("GROMACSManager.generate_mdp") if tracer else contextlib.nullcontext():
            try:
                mdp_content = self._create_mdp_content(sim_config)
                
                with open(output_file, 'w') as f:
                    f.write(mdp_content)
                
                logger.info(f"MDP file created: {output_file}")
                return True
            except Exception as e:
                logger.error(f"Error generating MDP: {e}")
                return False
    
    def _create_mdp_content(self, sim_config: SimulationConfig) -> str:
        """Generate MDP file content"""
        mdp = f"""
; Generated MDP file for {sim_config.name}
; Created: {datetime.now().isoformat()}

; Run parameters
integrator = md
dt = {sim_config.timestep / 1000.0}  ; in ps
nsteps = {int((sim_config.duration * 1000) / (sim_config.timestep / 1000.0))}
nstxout = 1000
nstvout = 1000
nstlog = 1000
nstcalcenergy = 100
nstenergy = 100

; Periodic boundary conditions
pbc = xyz
cutoff-scheme = Verlet
nstlist = 10

; Van der Waals
vdwtype = Cut-off
vdw-modifier = Force-switch
rvdw = 1.2

; Electrostatics
coulombtype = PME
rcoulomb = 1.2

; Temperature coupling
tcoupl = v-rescale
tau_t = 0.1 0.1
tc-grps = Protein Non-Protein
ref_t = {sim_config.temperature} {sim_config.temperature}

; Pressure coupling
pcoupl = Parrinello-Rahman
pcoupltype = isotropic
tau_p = 2.0
ref_p = {sim_config.pressure}
compressibility = 4.5e-5

; Constraints
constraint_algorithm = LINCS
constraints = h-bonds
lincs_iter = 1
lincs_order = 4

; Output
compressed-x-grps = System
energygrps = Protein Non-Protein
"""
        return mdp
    
    def run_minimization(self, system_id: str, sim_id: str, 
                        structure_file: str, mdp_file: str,
                        topology_file: str, output_dir: str = ".") -> Optional[SimulationResult]:
        """
        Run energy minimization
        
        Returns:
            SimulationResult with minimization output
        """
        with tracer.start_as_current_span("GROMACSManager.run_minimization") if tracer else contextlib.nullcontext():
            try:
                result_id = f"result_{sim_id}_{datetime.now().timestamp()}"
                result = SimulationResult(
                    id=result_id,
                    simulation_id=sim_id,
                    status="running"
                )
                
                self.results[result_id] = result
                
                # Generate TPR file
                tpr_file = os.path.join(output_dir, "em.tpr")
                cmd_grompp = [
                    self.gromacs_path, "grompp",
                    "-f", mdp_file,
                    "-c", structure_file,
                    "-p", topology_file,
                    "-o", tpr_file,
                    "-pp", os.path.join(output_dir, "processed.top")
                ]
                
                sub_result = subprocess.run(cmd_grompp, capture_output=True, text=True, timeout=120)
                if sub_result.returncode != 0:
                    logger.error(f"grompp failed: {sub_result.stderr}")
                    result.status = "failed"
                    result.errors.append(f"grompp failed: {sub_result.stderr}")
                    return result
                
                # Run minimization
                output_file = os.path.join(output_dir, "em.gro")
                energy_file = os.path.join(output_dir, "em.edr")
                log_file = os.path.join(output_dir, "em.log")
                
                cmd_mdrun = [
                    self.gromacs_path, "mdrun",
                    "-v",
                    "-deffnm", os.path.join(output_dir, "em")
                ]
                
                sub_result = subprocess.run(cmd_mdrun, capture_output=True, text=True, timeout=600)
                
                if sub_result.returncode == 0:
                    result.status = "completed"
                    result.trajectory_file = output_file
                    result.energy_file = energy_file
                    result.log_file = log_file
                    result.end_time = datetime.now()
                    result.output_files = [output_file, energy_file, log_file]
                    logger.info(f"Minimization completed: {result_id}")
                else:
                    result.status = "failed"
                    result.errors.append(f"mdrun failed: {sub_result.stderr}")
                    logger.error(f"mdrun failed: {sub_result.stderr}")
                
                return result
            except Exception as e:
                logger.error(f"Error running minimization: {e}")
                return None
    
    def extract_energy(self, energy_file: str, properties: List[str] = None) -> Dict[str, List[float]]:
        """
        Extract energy data from EDR file
        
        Args:
            energy_file: Path to EDR file
            properties: List of energy properties to extract
        """
        with tracer.start_as_current_span("GROMACSManager.extract_energy") if tracer else contextlib.nullcontext():
            try:
                if properties is None:
                    properties = ["Potential", "Kinetic-En.", "Total-Energy"]
                
                output = {}
                
                for prop in properties:
                    cmd = [
                        self.gromacs_path, "energy",
                        "-f", energy_file,
                        "-o", f"energy_{prop}.xvg",
                        "-xvg", "none"
                    ]
                    
                    # Use echo to provide input
                    result = subprocess.run(
                        f"echo '{prop}' | {' '.join(cmd)}",
                        shell=True,
                        capture_output=True,
                        text=True,
                        timeout=60
                    )
                    
                    if result.returncode == 0:
                        logger.info(f"Extracted energy property: {prop}")
                
                return output
            except Exception as e:
                logger.error(f"Error extracting energy: {e}")
                return {}
    
    def get_simulation_result(self, result_id: str) -> Optional[SimulationResult]:
        """Get simulation result"""
        return self.results.get(result_id)
    
    def list_systems(self) -> List[GROMACSSystem]:
        """List all systems"""
        return list(self.systems.values())
    
    def list_simulations(self) -> List[SimulationConfig]:
        """List all simulations"""
        return list(self.simulations.values())
    
    def export_system(self, system_id: str, format: str = "pdb") -> Optional[str]:
        """
        Export system to different format
        
        Args:
            system_id: System ID
            format: "pdb" or "gro"
        """
        with tracer.start_as_current_span("GROMACSManager.export_system") if tracer else contextlib.nullcontext():
            try:
                system = self.systems.get(system_id)
                if not system:
                    return None
                
                output_file = f"{system.name}.{format}"
                
                cmd = [
                    self.gromacs_path, "trjconv",
                    "-f", system.structure_file,
                    "-o", output_file,
                    "-s", system.structure_file
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                
                if result.returncode == 0:
                    logger.info(f"System exported: {output_file}")
                    return output_file
                else:
                    logger.error(f"trjconv failed: {result.stderr}")
                    return None
            except Exception as e:
                logger.error(f"Error exporting system: {e}")
                return None


class ForceFieldLibrary:
    """Manages force field files and parameters"""
    
    def __init__(self, data_dir: str = "force_fields"):
        self.data_dir = data_dir
        self.force_fields: Dict[str, ForceFieldFile] = {}
        self._load_default_force_fields()
    
    def _load_default_force_fields(self):
        """Load default GROMACS force fields"""
        default_ff = {
            "amber99sb": {
                "description": "AMBER99SB force field",
                "file_type": ".ff",
                "parameters": {"type": "AMBER", "version": "99SB"}
            },
            "charmm27": {
                "description": "CHARMM27 force field",
                "file_type": ".ff",
                "parameters": {"type": "CHARMM", "version": "27"}
            },
            "gromos54a7": {
                "description": "GROMOS 54a7 force field",
                "file_type": ".ff",
                "parameters": {"type": "GROMOS", "version": "54a7"}
            },
            "oplsaa": {
                "description": "OPLS-AA force field",
                "file_type": ".ff",
                "parameters": {"type": "OPLS", "version": "AA"}
            }
        }
        
        for name, info in default_ff.items():
            ff = ForceFieldFile(
                name=name,
                description=info["description"],
                file_type=info["file_type"],
                parameters=info["parameters"]
            )
            self.force_fields[name] = ff
    
    def get_force_field(self, name: str) -> Optional[ForceFieldFile]:
        """Get force field by name"""
        return self.force_fields.get(name)
    
    def list_force_fields(self) -> List[str]:
        """List available force fields"""
        return list(self.force_fields.keys())
    
    def export_force_field(self, name: str, output_path: str) -> bool:
        """Export force field to file"""
        try:
            ff = self.force_fields.get(name)
            if not ff:
                return False
            
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            with open(output_path, 'w') as f:
                f.write(f"Force Field: {ff.name}\n")
                f.write(f"Description: {ff.description}\n")
                f.write(f"Type: {ff.file_type}\n")
                f.write(f"Parameters: {json.dumps(ff.parameters, indent=2)}\n")
            
            logger.info(f"Force field exported: {output_path}")
            return True
        except Exception as e:
            logger.error(f"Error exporting force field: {e}")
            return False


# Utility functions

def create_sample_force_field_files(output_dir: str = "data/force_fields") -> bool:
    """Create sample force field files"""
    try:
        os.makedirs(output_dir, exist_ok=True)
        
        files = {
            "amber99sb.ff": """
; AMBER99SB Force Field
; Protein force field based on AMBER ff99SB

[ atomtypes ]
; name  bond_type    mass    charge    ptype    sigma      epsilon

N       N           14.0067   -0.3150  A   0.32500   0.71128
CA      CA          12.0107   -0.0254  A   0.33997   0.35990
C       C           12.0107    0.6163  A   0.37600   0.43932
O       O           15.9994   -0.5722  A   0.29600   0.50208
            """,
            "charmm27.ff": """
; CHARMM27 Force Field
; All-atom protein force field

[ atomtypes ]
; name  bond_type    mass    charge    ptype    sigma      epsilon

N       N           14.0067   -0.4700  A   0.32500   0.23512
C       C           12.0107    0.5100  A   0.37600   0.48520
O       O           15.9994   -0.5100  A   0.29600   0.50208
H       H            1.0080    0.3100  A   0.22560   0.06276
            """,
            "gromos54a7.ff": """
; GROMOS 54a7 Force Field
; Gromos force field

[ atomtypes ]
; name  bond_type    mass    charge    ptype    sigma      epsilon

N       N           14.0067   -0.4700  A   0.32500   0.59400
C       C           12.0107    0.5200  A   0.37600   0.40768
O       O           15.9994   -0.5200  A   0.29600   0.50208
            """,
            "oplsaa.ff": """
; OPLS-AA Force Field
; OPLS All-Atom

[ atomtypes ]
; name  bond_type    mass    charge    ptype    sigma      epsilon

N       N           14.0067   -0.8300  A   0.32500   0.71128
C       C           12.0107    0.5200  A   0.37600   0.29288
O       O           15.9994   -0.6800  A   0.29600   0.50208
            """
        }
        
        for filename, content in files.items():
            filepath = os.path.join(output_dir, filename)
            with open(filepath, 'w') as f:
                f.write(content.strip())
            logger.info(f"Created: {filepath}")
        
        return True
    except Exception as e:
        logger.error(f"Error creating force field files: {e}")
        return False


def create_sample_topology(output_path: str, molecule_name: str = "molecule") -> bool:
    """Create sample topology file"""
    try:
        topology = f"""
; Topology file for {molecule_name}
; Generated {datetime.now().isoformat()}

#include "amber99sb.ff/forcefield.itp"

[ moleculetype ]
; name  nrexcl
{molecule_name}     3

[ atoms ]
; nr    type   resnr  residue   atom   cgnr    charge    mass
1      N3       1     ALA      N       1     -0.3150   14.0067
2      CA       1     ALA      CA      2     -0.0254   12.0107
3      C        1     ALA      C       3      0.6163   12.0107
4      O        1     ALA      O       4     -0.5722   15.9994

[ bonds ]
; ai    aj funct    c0    c1    c2    c3

[ angles ]
; ai    aj    ak funct    c0    c1    c2    c3

[ dihedrals ]
; ai    aj    ak    al funct    c0    c1    c2    c3    c4    c5
"""
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w') as f:
            f.write(topology)
        
        logger.info(f"Created topology: {output_path}")
        return True
    except Exception as e:
        logger.error(f"Error creating topology: {e}")
        return False
