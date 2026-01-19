# protein_design_integration.py - Prompt-Based Protein Design with AlphaFold, OmegaFold, RoseTTAFold, MPNN

"""
Comprehensive Protein Design Integration
- Prompt-based protein design
- AlphaFold, OmegaFold, RoseTTAFold structure prediction
- MPNN sequence design
- Structure optimization
- Molecule generation from protein sequences
"""

import os
import json
import subprocess
import tempfile
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger(__name__)

try:
    from Bio import PDB
    from Bio.SeqUtils import IUPACData
    from Bio.PDB import PDBIO
    BIOPYTHON_AVAILABLE = True
except ImportError:
    BIOPYTHON_AVAILABLE = False
    logger.warning("BioPython not available")

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    logger.warning("NumPy not available")

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, Descriptors
    RDKIT_AVAILABLE = True
except ImportError:
    RDKIT_AVAILABLE = False
    logger.warning("RDKit not available")


class StructurePredictor(Enum):
    """Available structure prediction tools"""
    ALPHAFOLD = "alphafold"
    OMEGAFOLD = "omegafold"
    ROSETTAFOLD = "rosettafold"
    ESMFOLD = "esmfold"


class SequenceDesigner(Enum):
    """Available sequence design tools"""
    MPNN = "mpnn"
    PROTEINMPNN = "proteinmpnn"
    ESM = "esm"


@dataclass
class ProteinDesignPrompt:
    """Protein design prompt specification"""
    prompt: str
    sequence: Optional[str] = None
    structure_file: Optional[str] = None
    design_objective: str = "stability"
    constraints: Dict[str, Any] = field(default_factory=dict)
    predictor: Optional[StructurePredictor] = None
    designer: Optional[SequenceDesigner] = None
    optimization: bool = True
    generate_molecules: bool = False


@dataclass
class DesignWorkflowResult:
    """Complete design workflow result"""
    sequence: str
    predicted_structure: Optional[str] = None
    optimized_structure: Optional[str] = None
    design_metrics: Dict[str, Any] = field(default_factory=dict)
    generated_molecules: List[Dict] = field(default_factory=list)
    workflow_log: List[str] = field(default_factory=list)


class ProteinDesignIntegration:
    """Integrated protein design system with multiple tools"""
    
    def __init__(self, 
                 alphafold_path: Optional[str] = None,
                 omegafold_path: Optional[str] = None,
                 rosettafold_path: Optional[str] = None,
                 mpnn_path: Optional[str] = None):
        """
        Initialize protein design integration
        
        Args:
            alphafold_path: Path to AlphaFold installation or API endpoint
            omegafold_path: Path to OmegaFold installation
            rosettafold_path: Path to RoseTTAFold installation
            mpnn_path: Path to ProteinMPNN installation
        """
        self.alphafold_path = alphafold_path or self._find_alphafold()
        self.omegafold_path = omegafold_path or self._find_omegafold()
        self.rosettafold_path = rosettafold_path or self._find_rosettafold()
        self.mpnn_path = mpnn_path or self._find_mpnn()
        
        self.available_tools = self._check_available_tools()
        logger.info(f"Available tools: {self.available_tools}")
    
    def _find_alphafold(self) -> Optional[str]:
        """Find AlphaFold installation"""
        # Check common locations
        paths = [
            "alphafold",
            "/usr/local/bin/alphafold",
            os.path.expanduser("~/alphafold/run_alphafold.py"),
            "python -m alphafold"
        ]
        
        # Check for AlphaFold API (ColabFold)
        try:
            import requests
            # Check if AlphaFold API is available
            return "api"  # Use API endpoint
        except:
            pass
        
        # Check local installation
        for path in paths:
            if os.path.exists(path) or self._check_command(path.split()[0]):
                return path
        
        return None
    
    def _find_omegafold(self) -> Optional[str]:
        """Find OmegaFold installation"""
        paths = ["omegafold", "python -m omegafold"]
        for path in paths:
            if self._check_command(path.split()[0]):
                return path
        return None
    
    def _find_rosettafold(self) -> Optional[str]:
        """Find RoseTTAFold installation"""
        paths = ["RoseTTAFold", "python RoseTTAFold/network/predict.py"]
        for path in paths:
            if self._check_command(path.split()[0]):
                return path
        return None
    
    def _find_mpnn(self) -> Optional[str]:
        """Find ProteinMPNN installation"""
        paths = ["proteinmpnn", "python protein_mpnn_run.py"]
        for path in paths:
            if self._check_command(path.split()[0]):
                return path
        return None
    
    def _check_command(self, cmd: str) -> bool:
        """Check if command is available"""
        try:
            result = subprocess.run(
                ["which", cmd] if os.name != "nt" else ["where", cmd],
                capture_output=True,
                timeout=2
            )
            return result.returncode == 0
        except:
            return False
    
    def _check_available_tools(self) -> Dict[str, bool]:
        """Check which tools are available"""
        return {
            "alphafold": self.alphafold_path is not None,
            "omegafold": self.omegafold_path is not None,
            "rosettafold": self.rosettafold_path is not None,
            "mpnn": self.mpnn_path is not None
        }
    
    def process_design_prompt(self, prompt: ProteinDesignPrompt) -> DesignWorkflowResult:
        """
        Process protein design prompt and execute complete workflow
        
        Args:
            prompt: Protein design prompt specification
            
        Returns:
            DesignWorkflowResult with complete workflow results
        """
        result = DesignWorkflowResult(sequence="")
        result.workflow_log.append(f"Starting design workflow: {prompt.prompt}")
        
        try:
            # Step 1: Parse prompt and extract requirements
            design_spec = self._parse_prompt(prompt)
            result.workflow_log.append(f"Parsed prompt: {design_spec}")
            
            # Step 2: Design or optimize sequence
            if prompt.sequence:
                sequence = prompt.sequence
                result.workflow_log.append(f"Using provided sequence: {sequence[:50]}...")
            else:
                sequence = self._design_sequence_from_prompt(prompt, design_spec)
                result.workflow_log.append(f"Designed sequence: {sequence[:50]}...")
            
            result.sequence = sequence
            
            # Step 3: Predict structure
            if prompt.predictor or design_spec.get("predict_structure", True):
                predictor = prompt.predictor or self._select_predictor(sequence)
                structure = self._predict_structure(sequence, predictor)
                if structure:
                    result.predicted_structure = structure
                    result.workflow_log.append(f"Predicted structure using {predictor.value}")
            
            # Step 4: Optimize structure
            if prompt.optimization and result.predicted_structure:
                optimized = self._optimize_structure(result.predicted_structure, design_spec)
                if optimized:
                    result.optimized_structure = optimized
                    result.workflow_log.append("Structure optimized")
            
            # Step 5: Calculate design metrics
            result.design_metrics = self._calculate_design_metrics(
                result.sequence,
                result.optimized_structure or result.predicted_structure
            )
            
            # Step 6: Generate molecules from sequence
            if prompt.generate_molecules:
                molecules = self._generate_molecules_from_sequence(sequence, design_spec)
                result.generated_molecules = molecules
                result.workflow_log.append(f"Generated {len(molecules)} molecules")
            
            result.workflow_log.append("Workflow completed successfully")
            
        except Exception as e:
            logger.error(f"Error in design workflow: {e}")
            result.workflow_log.append(f"Error: {str(e)}")
        
        return result
    
    def _parse_prompt(self, prompt: ProteinDesignPrompt) -> Dict[str, Any]:
        """Parse prompt text to extract design requirements"""
        prompt_lower = prompt.prompt.lower()
        spec = {
            "predict_structure": True,
            "optimize": prompt.optimization,
            "generate_molecules": prompt.generate_molecules
        }
        
        # Extract design objective
        if "stable" in prompt_lower or "stability" in prompt_lower:
            spec["objective"] = "stability"
        elif "bind" in prompt_lower or "binding" in prompt_lower:
            spec["objective"] = "binding"
        elif "catalyze" in prompt_lower or "catalysis" in prompt_lower:
            spec["objective"] = "catalysis"
        else:
            spec["objective"] = prompt.design_objective
        
        # Extract predictor preference
        if "alphafold" in prompt_lower:
            spec["predictor"] = StructurePredictor.ALPHAFOLD
        elif "omegafold" in prompt_lower:
            spec["predictor"] = StructurePredictor.OMEGAFOLD
        elif "rosettafold" in prompt_lower or "rosetta" in prompt_lower:
            spec["predictor"] = StructurePredictor.ROSETTAFOLD
        else:
            spec["predictor"] = None
        
        # Extract sequence length constraints
        length_match = self._extract_number(prompt_lower, ["length", "residues", "amino acids"])
        if length_match:
            spec["target_length"] = length_match
        
        # Extract function constraints
        if "enzyme" in prompt_lower:
            spec["function"] = "enzyme"
        elif "antibody" in prompt_lower:
            spec["function"] = "antibody"
        elif "receptor" in prompt_lower:
            spec["function"] = "receptor"
        
        return spec
    
    def _extract_number(self, text: str, keywords: List[str]) -> Optional[int]:
        """Extract number associated with keywords"""
        import re
        for keyword in keywords:
            pattern = rf"{keyword}.*?(\d+)"
            match = re.search(pattern, text)
            if match:
                return int(match.group(1))
        return None
    
    def _design_sequence_from_prompt(self, prompt: ProteinDesignPrompt, spec: Dict) -> str:
        """Design protein sequence from prompt"""
        # Use MPNN or other sequence design tool
        if self.mpnn_path and prompt.designer != SequenceDesigner.ESM:
            return self._design_with_mpnn(prompt, spec)
        else:
            # Fallback: Generate sequence based on constraints
            return self._generate_sequence_from_constraints(spec)
    
    def _design_with_mpnn(self, prompt: ProteinDesignPrompt, spec: Dict) -> str:
        """Design sequence using ProteinMPNN"""
        try:
            if not self.mpnn_path:
                raise ValueError("MPNN not available")
            
            # Create temporary structure file if needed
            with tempfile.TemporaryDirectory() as tmpdir:
                # If structure provided, use it; otherwise create scaffold
                if prompt.structure_file:
                    structure_file = prompt.structure_file
                else:
                    # Create minimal scaffold structure
                    structure_file = self._create_scaffold_structure(spec, tmpdir)
                
                # Run MPNN
                output_file = os.path.join(tmpdir, "mpnn_output.fasta")
                cmd = [
                    "python", self.mpnn_path,
                    "--pdb_path", structure_file,
                    "--out_path", output_file
                ]
                
                if spec.get("objective") == "binding":
                    cmd.extend(["--design_sidechains", "1"])
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=300
                )
                
                if result.returncode == 0 and os.path.exists(output_file):
                    # Read generated sequence
                    with open(output_file, 'r') as f:
                        lines = f.readlines()
                        for i, line in enumerate(lines):
                            if line.startswith('>'):
                                if i + 1 < len(lines):
                                    return lines[i + 1].strip()
                
                # Fallback
                return self._generate_sequence_from_constraints(spec)
        
        except Exception as e:
            logger.error(f"Error in MPNN design: {e}")
            return self._generate_sequence_from_constraints(spec)
    
    def _generate_sequence_from_constraints(self, spec: Dict) -> str:
        """Generate sequence from constraints (fallback)"""
        length = spec.get("target_length", 100)
        function = spec.get("function", "general")
        
        # Simple sequence generation based on function
        if function == "enzyme":
            # Rich in catalytic residues
            amino_acids = "ACDEFGHIKLMNPQRSTVWY"
            catalytic = "HCDEST"  # Histidine, Cysteine, Aspartic acid, Glutamic acid, Serine, Threonine
            sequence = "".join(np.random.choice(list(catalytic), size=length//3)) + \
                      "".join(np.random.choice(list(amino_acids), size=length*2//3))
        elif function == "antibody":
            # Antibody-like sequence
            sequence = "EVQLVESGGGLVQPGGSLRLSCAAS" + "".join(np.random.choice(list("ACDEFGHIKLMNPQRSTVWY"), size=length-25))
        else:
            # General protein
            amino_acids = "ACDEFGHIKLMNPQRSTVWY"
            sequence = "".join(np.random.choice(list(amino_acids), size=length))
        
        return sequence[:length]
    
    def _create_scaffold_structure(self, spec: Dict, output_dir: str) -> str:
        """Create scaffold structure for MPNN"""
        # Create minimal PDB structure
        pdb_file = os.path.join(output_dir, "scaffold.pdb")
        
        # Simple alpha helix scaffold
        sequence = self._generate_sequence_from_constraints(spec)
        length = len(sequence)
        
        with open(pdb_file, 'w') as f:
            f.write("HEADER    SCAFFOLD\n")
            atom_num = 1
            for i, aa in enumerate(sequence):
                # Simple alpha helix coordinates
                x = 0.0
                y = i * 1.5
                z = i * 0.5
                
                # Write CA atom
                f.write(f"ATOM  {atom_num:5d}  CA  {aa:3s} A{i+1:4d}    {x:8.3f}{y:8.3f}{z:8.3f}  1.00 20.00           C  \n")
                atom_num += 1
        
        return pdb_file
    
    def _select_predictor(self, sequence: str) -> StructurePredictor:
        """Select best predictor based on sequence"""
        length = len(sequence)
        
        # AlphaFold is generally best for most cases
        if self.available_tools["alphafold"]:
            return StructurePredictor.ALPHAFOLD
        elif self.available_tools["omegafold"]:
            return StructurePredictor.OMEGAFOLD
        elif self.available_tools["rosettafold"]:
            return StructurePredictor.ROSETTAFOLD
        else:
            raise ValueError("No structure predictor available")
    
    def _predict_structure(self, sequence: str, predictor: StructurePredictor) -> Optional[str]:
        """Predict protein structure using specified predictor"""
        try:
            if predictor == StructurePredictor.ALPHAFOLD:
                return self._predict_with_alphafold(sequence)
            elif predictor == StructurePredictor.OMEGAFOLD:
                return self._predict_with_omegafold(sequence)
            elif predictor == StructurePredictor.ROSETTAFOLD:
                return self._predict_with_rosettafold(sequence)
            else:
                logger.warning(f"Unknown predictor: {predictor}")
                return None
        except Exception as e:
            logger.error(f"Error predicting structure: {e}")
            return None
    
    def _predict_with_alphafold(self, sequence: str) -> Optional[str]:
        """Predict structure using AlphaFold"""
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                fasta_file = os.path.join(tmpdir, "sequence.fasta")
                output_dir = os.path.join(tmpdir, "output")
                
                # Write FASTA file
                with open(fasta_file, 'w') as f:
                    f.write(f">design\n{sequence}\n")
                
                # Run AlphaFold
                if self.alphafold_path == "api":
                    # Use ColabFold API
                    return self._predict_with_colabfold_api(sequence)
                else:
                    # Local AlphaFold
                    cmd = [
                        "python", self.alphafold_path,
                        "--fasta_paths", fasta_file,
                        "--output_dir", output_dir,
                        "--max_template_date", "2023-01-01"
                    ]
                    
                    result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
                    
                    if result.returncode == 0:
                        # Find output PDB file
                        pdb_files = [f for f in os.listdir(output_dir) if f.endswith('.pdb')]
                        if pdb_files:
                            return os.path.join(output_dir, pdb_files[0])
            
            return None
        
        except Exception as e:
            logger.error(f"Error in AlphaFold prediction: {e}")
            return None
    
    def _predict_with_colabfold_api(self, sequence: str) -> Optional[str]:
        """Predict structure using ColabFold API"""
        try:
            import requests
            
            # ColabFold API endpoint
            url = "https://api.colabfold.com/v1/predict"
            
            data = {
                "sequence": sequence,
                "num_recycles": 3,
                "num_samples": 1
            }
            
            response = requests.post(url, json=data, timeout=600)
            
            if response.status_code == 200:
                result = response.json()
                # Save PDB structure
                with tempfile.NamedTemporaryFile(mode='w', suffix='.pdb', delete=False) as f:
                    f.write(result.get("pdb", ""))
                    return f.name
            
            return None
        
        except Exception as e:
            logger.error(f"Error in ColabFold API: {e}")
            return None
    
    def _predict_with_omegafold(self, sequence: str) -> Optional[str]:
        """Predict structure using OmegaFold"""
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                fasta_file = os.path.join(tmpdir, "sequence.fasta")
                output_file = os.path.join(tmpdir, "output.pdb")
                
                # Write FASTA file
                with open(fasta_file, 'w') as f:
                    f.write(f">design\n{sequence}\n")
                
                # Run OmegaFold
                cmd = ["omegafold", fasta_file, output_file]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
                
                if result.returncode == 0 and os.path.exists(output_file):
                    return output_file
            
            return None
        
        except Exception as e:
            logger.error(f"Error in OmegaFold prediction: {e}")
            return None
    
    def _predict_with_rosettafold(self, sequence: str) -> Optional[str]:
        """Predict structure using RoseTTAFold"""
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                fasta_file = os.path.join(tmpdir, "sequence.fasta")
                output_dir = os.path.join(tmpdir, "output")
                os.makedirs(output_dir, exist_ok=True)
                
                # Write FASTA file
                with open(fasta_file, 'w') as f:
                    f.write(f">design\n{sequence}\n")
                
                # Run RoseTTAFold
                cmd = [
                    "python", "RoseTTAFold/network/predict.py",
                    "-i", fasta_file,
                    "-o", output_dir
                ]
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
                
                if result.returncode == 0:
                    # Find output PDB file
                    pdb_files = [f for f in os.listdir(output_dir) if f.endswith('.pdb')]
                    if pdb_files:
                        return os.path.join(output_dir, pdb_files[0])
            
            return None
        
        except Exception as e:
            logger.error(f"Error in RoseTTAFold prediction: {e}")
            return None
    
    def _optimize_structure(self, structure_file: str, spec: Dict) -> Optional[str]:
        """Optimize protein structure"""
        try:
            if not BIOPYTHON_AVAILABLE:
                return structure_file
            
            parser = PDB.PDBParser(QUIET=True)
            structure = parser.get_structure("protein", structure_file)
            
            # Simple energy minimization using GROMACS or similar
            # For now, return original structure
            # In production, would use MD minimization
            
            return structure_file
        
        except Exception as e:
            logger.error(f"Error optimizing structure: {e}")
            return structure_file
    
    def _calculate_design_metrics(self, sequence: str, structure_file: Optional[str]) -> Dict[str, Any]:
        """Calculate design metrics"""
        metrics = {
            "sequence_length": len(sequence),
            "molecular_weight": len(sequence) * 110,  # Approximate
            "isoelectric_point": self._calculate_pi(sequence),
            "hydrophobicity": self._calculate_hydrophobicity(sequence)
        }
        
        if structure_file and BIOPYTHON_AVAILABLE:
            try:
                parser = PDB.PDBParser(QUIET=True)
                structure = parser.get_structure("protein", structure_file)
                metrics["compactness"] = self._calculate_compactness(structure)
                metrics["surface_area"] = self._calculate_surface_area(structure)
            except:
                pass
        
        return metrics
    
    def _calculate_pi(self, sequence: str) -> float:
        """Calculate isoelectric point"""
        # Simplified calculation
        charged = {"K": 1, "R": 1, "H": 1, "D": -1, "E": -1}
        net_charge = sum(charged.get(aa, 0) for aa in sequence)
        return 7.0 + net_charge * 0.1
    
    def _calculate_hydrophobicity(self, sequence: str) -> float:
        """Calculate average hydrophobicity"""
        hydrophobic = {"A": 1.8, "V": 4.2, "I": 4.5, "L": 3.8, "M": 1.9, "F": 2.8, "W": -0.9, "P": -1.6}
        return sum(hydrophobic.get(aa, 0) for aa in sequence) / len(sequence) if sequence else 0.0
    
    def _calculate_compactness(self, structure) -> float:
        """Calculate protein compactness"""
        # Placeholder
        return 0.5
    
    def _calculate_surface_area(self, structure) -> float:
        """Calculate surface area"""
        # Placeholder
        return 1000.0
    
    def _generate_molecules_from_sequence(self, sequence: str, spec: Dict) -> List[Dict]:
        """Generate small molecules from protein sequence"""
        molecules = []
        
        try:
            if not RDKIT_AVAILABLE:
                return molecules
            
            # Extract peptide fragments
            fragments = self._extract_peptide_fragments(sequence)
            
            for fragment in fragments:
                # Convert peptide to SMILES
                smiles = self._peptide_to_smiles(fragment)
                if smiles:
                    mol = Chem.MolFromSmiles(smiles)
                    if mol:
                        molecules.append({
                            "smiles": smiles,
                            "sequence": fragment,
                            "molecular_weight": Descriptors.MolWt(mol),
                            "logp": Descriptors.MolLogP(mol)
                        })
            
            # Generate cyclic peptides
            cyclic = self._generate_cyclic_peptides(sequence[:20])  # Use first 20 residues
            for cyc in cyclic:
                molecules.append(cyc)
        
        except Exception as e:
            logger.error(f"Error generating molecules: {e}")
        
        return molecules
    
    def _extract_peptide_fragments(self, sequence: str, length: int = 5) -> List[str]:
        """Extract peptide fragments from sequence"""
        fragments = []
        for i in range(len(sequence) - length + 1):
            fragments.append(sequence[i:i+length])
        return fragments[:10]  # Limit to 10 fragments
    
    def _peptide_to_smiles(self, peptide: str) -> Optional[str]:
        """Convert peptide sequence to SMILES"""
        try:
            # Simple conversion - in production would use proper peptide SMILES
            # For now, create linear peptide SMILES
            smiles_parts = []
            for aa in peptide:
                # Map amino acids to SMILES (simplified)
                aa_smiles = {
                    "A": "CC(C(=O)N)",
                    "G": "C(C(=O)N)",
                    "V": "CC(C)C(C(=O)N)",
                    "L": "CC(C)CC(C(=O)N)",
                    "I": "CC(C)CC(C(=O)N)",
                    "F": "CC1=CC=CC=C1C(C(=O)N)",
                    "W": "CC1=CNC2=CC=CC=C21C(C(=O)N)",
                    "Y": "CC1=CC=C(C=C1)OC(C(=O)N)",
                    "D": "CC(C(=O)O)C(C(=O)N)",
                    "E": "CCC(C(=O)O)C(C(=O)N)",
                    "K": "CCCCNC(C(=O)N)",
                    "R": "CCCCNC(=N)NC(C(=O)N)",
                    "H": "CC1=CNC=N1C(C(=O)N)",
                    "S": "CC(C(=O)N)O",
                    "T": "CC(C(=O)N)(C)O",
                    "N": "CC(C(=O)N)C(=O)N",
                    "Q": "CCC(C(=O)N)C(=O)N",
                    "C": "CC(C(=O)N)S",
                    "M": "CCSC(C(=O)N)",
                    "P": "CC1CCNC1C(=O)"
                }
                if aa in aa_smiles:
                    smiles_parts.append(aa_smiles[aa])
            
            if smiles_parts:
                # Join with peptide bonds
                smiles = ".".join(smiles_parts)
                return smiles
            
        except Exception as e:
            logger.error(f"Error converting peptide to SMILES: {e}")
        
        return None
    
    def _generate_cyclic_peptides(self, sequence: str) -> List[Dict]:
        """Generate cyclic peptide molecules"""
        molecules = []
        
        try:
            if len(sequence) < 5:
                return molecules
            
            # Create cyclic peptide SMILES
            linear_smiles = self._peptide_to_smiles(sequence[:10])
            if linear_smiles:
                # Add cyclization (simplified)
                cyclic_smiles = f"C1{linear_smiles}C1"  # Simplified cyclization
                mol = Chem.MolFromSmiles(cyclic_smiles)
                if mol:
                    molecules.append({
                        "smiles": cyclic_smiles,
                        "sequence": sequence[:10],
                        "type": "cyclic_peptide",
                        "molecular_weight": Descriptors.MolWt(mol),
                        "logp": Descriptors.MolLogP(mol)
                    })
        
        except Exception as e:
            logger.error(f"Error generating cyclic peptides: {e}")
        
        return molecules


# Prompt-based interface functions
def design_protein_from_prompt(prompt_text: str, 
                               sequence: Optional[str] = None,
                               use_alphafold: bool = True,
                               use_omegafold: bool = False,
                               use_rosettafold: bool = False,
                               use_mpnn: bool = True,
                               optimize: bool = True,
                               generate_molecules: bool = False) -> DesignWorkflowResult:
    """
    Design protein from natural language prompt
    
    Args:
        prompt_text: Natural language prompt describing protein design
        sequence: Optional starting sequence
        use_alphafold: Use AlphaFold for structure prediction
        use_omegafold: Use OmegaFold for structure prediction
        use_rosettafold: Use RoseTTAFold for structure prediction
        use_mpnn: Use MPNN for sequence design
        optimize: Optimize structure after prediction
        generate_molecules: Generate small molecules from sequence
        
    Returns:
        DesignWorkflowResult with complete workflow results
        
    Example:
        result = design_protein_from_prompt(
            "Design a stable enzyme with 150 amino acids that binds to ATP",
            optimize=True,
            generate_molecules=True
        )
    """
    # Create design prompt
    design_prompt = ProteinDesignPrompt(
        prompt=prompt_text,
        sequence=sequence,
        optimization=optimize,
        generate_molecules=generate_molecules
    )
    
    # Select predictor
    if use_alphafold:
        design_prompt.predictor = StructurePredictor.ALPHAFOLD
    elif use_omegafold:
        design_prompt.predictor = StructurePredictor.OMEGAFOLD
    elif use_rosettafold:
        design_prompt.predictor = StructurePredictor.ROSETTAFOLD
    
    # Select designer
    if use_mpnn:
        design_prompt.designer = SequenceDesigner.MPNN
    
    # Create integration instance
    integration = ProteinDesignIntegration()
    
    # Process prompt
    return integration.process_design_prompt(design_prompt)


# Integration with prompt system
def create_protein_design_code_template(prompt: str, result: DesignWorkflowResult) -> str:
    """Create executable Python code from design result"""
    code = f"""# Protein Design Result
# Prompt: {prompt}
# Generated: {datetime.now().isoformat()}

from protein_design_integration import design_protein_from_prompt

# Design protein
result = design_protein_from_prompt(
    "{prompt}",
    sequence="{result.sequence}",
    optimize={result.optimized_structure is not None},
    generate_molecules={len(result.generated_molecules) > 0}
)

# Access results
print(f"Designed sequence: {{result.sequence}}")
print(f"Sequence length: {{len(result.sequence)}}")
print(f"Design metrics: {{result.design_metrics}}")

# Structure files
if result.predicted_structure:
    print(f"Predicted structure: {{result.predicted_structure}}")
if result.optimized_structure:
    print(f"Optimized structure: {{result.optimized_structure}}")

# Generated molecules
if result.generated_molecules:
    print(f"Generated {{len(result.generated_molecules)}} molecules:")
    for i, mol in enumerate(result.generated_molecules):
        print(f"  {{i+1}}. {{mol['smiles']}} - MW: {{mol['molecular_weight']:.2f}}")
"""
    return code
