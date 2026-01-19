# unified_prompt_system.py - Complete Prompt-Based Drug Design System

"""
Unified Prompt System for Drug Design Platform
Integrates all modules: Cheminformatics, Bioinformatics, GROMACS, Protein Design
Increases productivity through intelligent prompt-to-code generation
"""

import json
import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger(__name__)

# Import all modules
try:
    from enhanced_prompt_optimization import AdvancedPromptProcessor, PromptDomain
    from protein_design_prompt_integration import (
        detect_protein_design_prompt,
        extract_protein_design_intent,
        generate_protein_design_code
    )
    from protein_design_integration import design_protein_from_prompt
    PROMPT_MODULES_AVAILABLE = True
except ImportError:
    PROMPT_MODULES_AVAILABLE = False
    logger.warning("Some prompt modules not available")


class DrugDesignDomain(Enum):
    """Drug design domains"""
    CHEMINFORMATICS = "cheminformatics"
    BIOINFORMATICS = "bioinformatics"
    GROMACS = "gromacs"
    PROTEIN_DESIGN = "protein_design"
    VISUALIZATION = "visualization"
    ANALYSIS = "analysis"
    WORKFLOW = "workflow"
    MIXED = "mixed"


class ActionCategory(Enum):
    """Action categories"""
    MOLECULE_OPERATIONS = "molecule_operations"
    PROTEIN_OPERATIONS = "protein_operations"
    SIMULATION = "simulation"
    DESIGN = "design"
    ANALYSIS = "analysis"
    VISUALIZATION = "visualization"
    DATABASE = "database"
    WORKFLOW = "workflow"


@dataclass
class UnifiedPromptIntent:
    """Unified prompt intent across all domains"""
    domains: List[DrugDesignDomain]
    primary_action: str
    secondary_actions: List[str] = field(default_factory=list)
    parameters: Dict[str, Any] = field(default_factory=dict)
    context: Dict[str, Any] = field(default_factory=dict)
    complexity: str = "simple"
    estimated_time: Optional[float] = None
    dependencies: List[str] = field(default_factory=list)


class UnifiedPromptSystem:
    """Unified prompt system for complete drug design workflows"""
    
    def __init__(self):
        self.action_registry = {}
        self.code_templates = {}
        self.workflow_templates = {}
        self.context_memory = {}
        self._initialize_action_registry()
        self._initialize_code_templates()
        self._initialize_workflow_templates()
    
    def _initialize_action_registry(self):
        """Initialize comprehensive action registry"""
        self.action_registry = {
            # Cheminformatics Actions
            "load_molecule": {
                "domain": DrugDesignDomain.CHEMINFORMATICS,
                "category": ActionCategory.MOLECULE_OPERATIONS,
                "description": "Load molecule from SMILES, name, or file",
                "parameters": ["smiles", "molecule_name", "file_path"]
            },
            "generate_analogs": {
                "domain": DrugDesignDomain.CHEMINFORMATICS,
                "category": ActionCategory.MOLECULE_OPERATIONS,
                "description": "Generate molecular analogs",
                "parameters": ["base_molecule", "count", "method"]
            },
            "calculate_descriptors": {
                "domain": DrugDesignDomain.CHEMINFORMATICS,
                "category": ActionCategory.ANALYSIS,
                "description": "Calculate molecular descriptors",
                "parameters": ["molecules", "descriptor_list"]
            },
            "filter_molecules": {
                "domain": DrugDesignDomain.CHEMINFORMATICS,
                "category": ActionCategory.MOLECULE_OPERATIONS,
                "description": "Filter molecules by properties",
                "parameters": ["molecules", "filters"]
            },
            "similarity_search": {
                "domain": DrugDesignDomain.CHEMINFORMATICS,
                "category": ActionCategory.DATABASE,
                "description": "Search for similar molecules",
                "parameters": ["query_molecule", "database", "threshold"]
            },
            
            # Bioinformatics Actions
            "load_protein": {
                "domain": DrugDesignDomain.BIOINFORMATICS,
                "category": ActionCategory.PROTEIN_OPERATIONS,
                "description": "Load protein from PDB ID or file",
                "parameters": ["pdb_id", "file_path"]
            },
            "analyze_protein": {
                "domain": DrugDesignDomain.BIOINFORMATICS,
                "category": ActionCategory.ANALYSIS,
                "description": "Analyze protein structure/sequence",
                "parameters": ["protein", "analysis_type"]
            },
            "find_binding_site": {
                "domain": DrugDesignDomain.BIOINFORMATICS,
                "category": ActionCategory.ANALYSIS,
                "description": "Find protein binding sites",
                "parameters": ["protein", "ligand"]
            },
            
            # GROMACS Actions
            "setup_md_system": {
                "domain": DrugDesignDomain.GROMACS,
                "category": ActionCategory.SIMULATION,
                "description": "Setup molecular dynamics system",
                "parameters": ["structure", "force_field", "box_size"]
            },
            "run_minimization": {
                "domain": DrugDesignDomain.GROMACS,
                "category": ActionCategory.SIMULATION,
                "description": "Run energy minimization",
                "parameters": ["system", "steps"]
            },
            "run_md_simulation": {
                "domain": DrugDesignDomain.GROMACS,
                "category": ActionCategory.SIMULATION,
                "description": "Run MD simulation",
                "parameters": ["system", "duration", "temperature", "pressure"]
            },
            "analyze_trajectory": {
                "domain": DrugDesignDomain.GROMACS,
                "category": ActionCategory.ANALYSIS,
                "description": "Analyze MD trajectory",
                "parameters": ["trajectory", "analysis_type"]
            },
            
            # Protein Design Actions
            "design_protein": {
                "domain": DrugDesignDomain.PROTEIN_DESIGN,
                "category": ActionCategory.DESIGN,
                "description": "Design protein from prompt",
                "parameters": ["prompt", "objective", "predictor"]
            },
            "predict_structure": {
                "domain": DrugDesignDomain.PROTEIN_DESIGN,
                "category": ActionCategory.DESIGN,
                "description": "Predict protein structure",
                "parameters": ["sequence", "predictor"]
            },
            "optimize_structure": {
                "domain": DrugDesignDomain.PROTEIN_DESIGN,
                "category": ActionCategory.DESIGN,
                "description": "Optimize protein structure",
                "parameters": ["structure", "method"]
            },
            
            # Visualization Actions
            "visualize_2d": {
                "domain": DrugDesignDomain.VISUALIZATION,
                "category": ActionCategory.VISUALIZATION,
                "description": "Generate 2D visualization",
                "parameters": ["molecule", "style"]
            },
            "visualize_3d": {
                "domain": DrugDesignDomain.VISUALIZATION,
                "category": ActionCategory.VISUALIZATION,
                "description": "Generate 3D visualization",
                "parameters": ["molecule", "style"]
            },
            "visualize_trajectory": {
                "domain": DrugDesignDomain.VISUALIZATION,
                "category": ActionCategory.VISUALIZATION,
                "description": "Visualize MD trajectory",
                "parameters": ["trajectory", "frames"]
            },
            
            # Workflow Actions
            "create_workflow": {
                "domain": DrugDesignDomain.WORKFLOW,
                "category": ActionCategory.WORKFLOW,
                "description": "Create workflow from steps",
                "parameters": ["steps", "name"]
            },
            "run_batch": {
                "domain": DrugDesignDomain.WORKFLOW,
                "category": ActionCategory.WORKFLOW,
                "description": "Run batch processing",
                "parameters": ["workflow", "input_data"]
            }
        }
    
    def _initialize_code_templates(self):
        """Initialize comprehensive code templates"""
        self.code_templates = {
            "load_molecule": """
# Load Molecule
from rdkit import Chem

{molecule_code}
if mol is None:
    print("Error: Could not load molecule")
else:
    print(f"Loaded molecule: {{Chem.MolToSmiles(mol)}}")
""",
            
            "generate_analogs": """
# Generate Molecular Analogs
from rdkit import Chem
from rdkit.Chem import AllChem
import random

base_mol = {base_mol_code}
analogs = []

# Generate analogs using scaffold hopping
for i in range({count}):
    # Simplified analog generation
    analog = Chem.Mol(base_mol)
    if analog:
        analogs.append(analog)

print(f"Generated {{len(analogs)}} analogs")
""",
            
            "calculate_descriptors": """
# Calculate Molecular Descriptors
from rdkit.Chem import Descriptors
import pandas as pd

molecules = {molecules_code}
descriptors = []

for mol in molecules:
    if mol:
        desc = {{
            "MolWt": Descriptors.MolWt(mol),
            "LogP": Descriptors.MolLogP(mol),
            "HBD": Descriptors.NumHDonors(mol),
            "HBA": Descriptors.NumHAcceptors(mol),
            "TPSA": Descriptors.TPSA(mol),
            "NumRotatableBonds": Descriptors.NumRotatableBonds(mol)
        }}
        descriptors.append(desc)

df = pd.DataFrame(descriptors)
print(df)
""",
            
            "setup_md_system": """
# Setup GROMACS MD System
from gromacs_integration import GROMACSManager, GROMACSSystem, ForceFieldType

manager = GROMACSManager()
system = GROMACSSystem(
    id="sys_1",
    name="molecule_system",
    structure_file="{structure_file}",
    topology_file="{topology_file}",
    force_field=ForceFieldType.{force_field}
)

manager.create_system(system)
print("System created successfully")
""",
            
            "run_md_simulation": """
# Run MD Simulation
from gromacs_integration import SimulationConfig

sim_config = SimulationConfig(
    id="md_1",
    system_id="sys_1",
    name="production_md",
    simulation_type="md",
    duration={duration},
    temperature={temperature},
    pressure={pressure},
    timestep=2.0
)

manager.create_simulation(sim_config)
print("Simulation configured")
""",
            
            "design_protein": """
# Design Protein from Prompt
from protein_design_integration import design_protein_from_prompt

result = design_protein_from_prompt(
    "{prompt}",
    use_alphafold={use_alphafold},
    use_mpnn={use_mpnn},
    optimize={optimize},
    generate_molecules={generate_molecules}
)

print(f"Designed sequence: {{result.sequence}}")
print(f"Structure: {{result.predicted_structure}}")
if result.generated_molecules:
    print(f"Generated {{len(result.generated_molecules)}} molecules")
"""
        }
    
    def _initialize_workflow_templates(self):
        """Initialize workflow templates for common tasks"""
        self.workflow_templates = {
            "drug_discovery_pipeline": {
                "name": "Drug Discovery Pipeline",
                "description": "Complete drug discovery workflow",
                "steps": [
                    {"action": "load_molecule", "params": {}},
                    {"action": "generate_analogs", "params": {"count": 20}},
                    {"action": "calculate_descriptors", "params": {}},
                    {"action": "filter_molecules", "params": {"filters": {"LogP": (0, 5)}}},
                    {"action": "visualize_2d", "params": {}}
                ]
            },
            "protein_ligand_docking": {
                "name": "Protein-Ligand Docking",
                "description": "Docking workflow",
                "steps": [
                    {"action": "load_protein", "params": {}},
                    {"action": "load_molecule", "params": {}},
                    {"action": "find_binding_site", "params": {}},
                    {"action": "visualize_3d", "params": {}}
                ]
            },
            "md_analysis": {
                "name": "MD Analysis",
                "description": "Molecular dynamics analysis",
                "steps": [
                    {"action": "setup_md_system", "params": {}},
                    {"action": "run_minimization", "params": {}},
                    {"action": "run_md_simulation", "params": {"duration": 10.0}},
                    {"action": "analyze_trajectory", "params": {}}
                ]
            },
            "protein_design_workflow": {
                "name": "Protein Design",
                "description": "Complete protein design workflow",
                "steps": [
                    {"action": "design_protein", "params": {}},
                    {"action": "predict_structure", "params": {}},
                    {"action": "optimize_structure", "params": {}},
                    {"action": "analyze_protein", "params": {}}
                ]
            }
        }
    
    def process_prompt(self, prompt: str, context: Dict = {}) -> Tuple[str, Dict]:
        """
        Process unified prompt and generate executable code
        
        Args:
            prompt: Natural language prompt
            context: Additional context (previous results, variables, etc.)
            
        Returns:
            Tuple of (generated_code, metadata)
        """
        try:
            # Step 1: Detect domains
            domains = self._detect_domains(prompt)
            
            # Step 2: Extract intent
            intent = self._extract_intent(prompt, domains, context)
            
            # Step 3: Check for workflow template match
            template = self._match_workflow_template(intent)
            
            if template:
                code = self._generate_workflow_code(template, intent, context)
            else:
                code = self._generate_code_from_intent(intent, context)
            
            # Step 4: Add context and imports
            code = self._add_imports_and_context(code, intent, context)
            
            # Step 5: Optimize code
            code = self._optimize_code(code, intent)
            
            metadata = {
                "domains": [d.value for d in domains],
                "primary_action": intent.primary_action,
                "complexity": intent.complexity,
                "estimated_time": intent.estimated_time,
                "dependencies": intent.dependencies
            }
            
            return code, metadata
        
        except Exception as e:
            logger.error(f"Error processing prompt: {e}")
            return f"# Error processing prompt: {str(e)}", {"error": str(e)}
    
    def _detect_domains(self, prompt: str) -> List[DrugDesignDomain]:
        """Detect domains from prompt"""
        prompt_lower = prompt.lower()
        domains = []
        
        # Cheminformatics keywords
        if any(kw in prompt_lower for kw in ["molecule", "smiles", "analog", "descriptor", "drug", "compound"]):
            domains.append(DrugDesignDomain.CHEMINFORMATICS)
        
        # Bioinformatics keywords
        if any(kw in prompt_lower for kw in ["protein", "pdb", "sequence", "amino acid", "enzyme", "binding site"]):
            domains.append(DrugDesignDomain.BIOINFORMATICS)
        
        # GROMACS keywords
        if any(kw in prompt_lower for kw in ["md", "simulation", "gromacs", "trajectory", "force field", "minimization"]):
            domains.append(DrugDesignDomain.GROMACS)
        
        # Protein design keywords
        if any(kw in prompt_lower for kw in ["design protein", "alphafold", "mpnn", "predict structure"]):
            domains.append(DrugDesignDomain.PROTEIN_DESIGN)
        
        # Visualization keywords
        if any(kw in prompt_lower for kw in ["visualize", "plot", "display", "show", "2d", "3d"]):
            domains.append(DrugDesignDomain.VISUALIZATION)
        
        # Analysis keywords
        if any(kw in prompt_lower for kw in ["analyze", "calculate", "compute", "rmsd", "energy"]):
            domains.append(DrugDesignDomain.ANALYSIS)
        
        if not domains:
            domains.append(DrugDesignDomain.CHEMINFORMATICS)  # Default
        
        return domains
    
    def _extract_intent(self, prompt: str, domains: List[DrugDesignDomain], context: Dict) -> UnifiedPromptIntent:
        """Extract unified intent from prompt"""
        prompt_lower = prompt.lower()
        
        # Detect primary action
        primary_action = self._detect_primary_action(prompt, domains)
        
        # Extract parameters
        parameters = self._extract_parameters(prompt, primary_action, context)
        
        # Detect secondary actions
        secondary_actions = self._detect_secondary_actions(prompt, domains)
        
        # Determine complexity
        complexity = self._determine_complexity(prompt, secondary_actions)
        
        # Estimate time
        estimated_time = self._estimate_execution_time(primary_action, secondary_actions, parameters)
        
        # Get dependencies
        dependencies = self._get_dependencies(domains, primary_action)
        
        return UnifiedPromptIntent(
            domains=domains,
            primary_action=primary_action,
            secondary_actions=secondary_actions,
            parameters=parameters,
            context=context,
            complexity=complexity,
            estimated_time=estimated_time,
            dependencies=dependencies
        )
    
    def _detect_primary_action(self, prompt: str, domains: List[DrugDesignDomain]) -> str:
        """Detect primary action from prompt"""
        prompt_lower = prompt.lower()
        
        # Check each action in registry
        for action, info in self.action_registry.items():
            if info["domain"] in domains:
                # Check if action keywords are in prompt
                action_keywords = {
                    "load_molecule": ["load", "import", "read"],
                    "generate_analogs": ["generate", "create", "analog", "variant"],
                    "calculate_descriptors": ["calculate", "compute", "descriptor", "property"],
                    "filter_molecules": ["filter", "select", "screen"],
                    "setup_md_system": ["setup", "prepare", "create system"],
                    "run_md_simulation": ["run", "simulate", "md", "molecular dynamics"],
                    "design_protein": ["design", "create protein"],
                    "predict_structure": ["predict", "structure"],
                    "visualize_2d": ["visualize", "show", "display", "2d"],
                    "visualize_3d": ["visualize", "show", "display", "3d"]
                }
                
                keywords = action_keywords.get(action, [])
                if any(kw in prompt_lower for kw in keywords):
                    return action
        
        # Default based on domain
        if DrugDesignDomain.CHEMINFORMATICS in domains:
            return "load_molecule"
        elif DrugDesignDomain.BIOINFORMATICS in domains:
            return "load_protein"
        elif DrugDesignDomain.GROMACS in domains:
            return "setup_md_system"
        elif DrugDesignDomain.PROTEIN_DESIGN in domains:
            return "design_protein"
        else:
            return "load_molecule"
    
    def _extract_parameters(self, prompt: str, action: str, context: Dict) -> Dict[str, Any]:
        """Extract parameters from prompt"""
        parameters = {}
        prompt_lower = prompt.lower()
        
        # Extract molecule names
        molecule_names = ["aspirin", "caffeine", "ibuprofen", "paracetamol", "morphine", "penicillin"]
        for name in molecule_names:
            if name in prompt_lower:
                parameters["molecule_name"] = name
                break
        
        # Extract numbers
        numbers = re.findall(r'\d+', prompt)
        if numbers:
            if "count" in prompt_lower or "generate" in prompt_lower:
                parameters["count"] = int(numbers[0])
            elif "temperature" in prompt_lower:
                parameters["temperature"] = int(numbers[0])
            elif "pressure" in prompt_lower:
                parameters["pressure"] = float(numbers[0])
            elif "duration" in prompt_lower or "time" in prompt_lower:
                parameters["duration"] = float(numbers[0])
            elif "length" in prompt_lower or "residues" in prompt_lower:
                parameters["length"] = int(numbers[0])
        
        # Extract SMILES
        smiles_match = re.search(r'[A-Z][a-z]?[0-9]*([A-Z][a-z]?[0-9]*)*', prompt)
        if smiles_match and len(smiles_match.group()) > 5:
            parameters["smiles"] = smiles_match.group()
        
        # Extract PDB IDs
        pdb_match = re.search(r'\b[0-9][A-Z0-9]{3}\b', prompt.upper())
        if pdb_match:
            parameters["pdb_id"] = pdb_match.group()
        
        # Extract sequences
        sequence_match = re.search(r'[ACDEFGHIKLMNPQRSTVWY]{10,}', prompt.upper())
        if sequence_match:
            parameters["sequence"] = sequence_match.group()
        
        # Merge with context
        parameters.update(context.get("parameters", {}))
        
        return parameters
    
    def _detect_secondary_actions(self, prompt: str, domains: List[DrugDesignDomain]) -> List[str]:
        """Detect secondary actions"""
        actions = []
        prompt_lower = prompt.lower()
        
        # Common secondary actions
        if "and" in prompt_lower or "then" in prompt_lower:
            parts = re.split(r'\s+(and|then)\s+', prompt_lower)
            for part in parts[1:]:
                if part not in ["and", "then"]:
                    action = self._detect_primary_action(part, domains)
                    if action:
                        actions.append(action)
        
        return actions
    
    def _determine_complexity(self, prompt: str, secondary_actions: List[str]) -> str:
        """Determine workflow complexity"""
        if len(secondary_actions) >= 3:
            return "advanced"
        elif len(secondary_actions) >= 2:
            return "complex"
        elif len(secondary_actions) >= 1:
            return "moderate"
        else:
            return "simple"
    
    def _estimate_execution_time(self, primary_action: str, secondary_actions: List[str], parameters: Dict) -> float:
        """Estimate execution time in seconds"""
        time_estimates = {
            "load_molecule": 0.1,
            "generate_analogs": 5.0,
            "calculate_descriptors": 2.0,
            "setup_md_system": 10.0,
            "run_md_simulation": 300.0,  # 5 minutes default
            "design_protein": 600.0,  # 10 minutes
            "predict_structure": 300.0,  # 5 minutes
        }
        
        total_time = time_estimates.get(primary_action, 5.0)
        for action in secondary_actions:
            total_time += time_estimates.get(action, 2.0)
        
        return total_time
    
    def _get_dependencies(self, domains: List[DrugDesignDomain], action: str) -> List[str]:
        """Get required dependencies"""
        deps = []
        
        if DrugDesignDomain.CHEMINFORMATICS in domains:
            deps.append("rdkit")
        if DrugDesignDomain.BIOINFORMATICS in domains:
            deps.append("biopython")
        if DrugDesignDomain.GROMACS in domains:
            deps.append("gromacs")
        if DrugDesignDomain.PROTEIN_DESIGN in domains:
            deps.extend(["alphafold", "mpnn"])
        if DrugDesignDomain.VISUALIZATION in domains:
            deps.append("py3dmol")
        
        return deps
    
    def _match_workflow_template(self, intent: UnifiedPromptIntent) -> Optional[Dict]:
        """Match intent to workflow template"""
        for template_name, template in self.workflow_templates.items():
            # Simple matching logic
            if intent.primary_action in [step["action"] for step in template["steps"]]:
                return template
        return None
    
    def _generate_workflow_code(self, template: Dict, intent: UnifiedPromptIntent, context: Dict) -> str:
        """Generate code from workflow template"""
        code_blocks = []
        
        for step in template["steps"]:
            action = step["action"]
            params = {**step.get("params", {}), **intent.parameters}
            
            if action in self.code_templates:
                code = self.code_templates[action].format(**params)
                code_blocks.append(code)
        
        return "\n\n".join(code_blocks)
    
    def _generate_code_from_intent(self, intent: UnifiedPromptIntent, context: Dict) -> str:
        """Generate code from intent"""
        code_blocks = []
        
        # Primary action
        if intent.primary_action in self.code_templates:
            code = self.code_templates[intent.primary_action].format(**intent.parameters)
            code_blocks.append(code)
        
        # Secondary actions
        for action in intent.secondary_actions:
            if action in self.code_templates:
                code = self.code_templates[action].format(**intent.parameters)
                code_blocks.append(code)
        
        return "\n\n".join(code_blocks)
    
    def _add_imports_and_context(self, code: str, intent: UnifiedPromptIntent, context: Dict) -> str:
        """Add necessary imports and context"""
        imports = []
        
        # Add imports based on domains
        if DrugDesignDomain.CHEMINFORMATICS in intent.domains:
            imports.append("from rdkit import Chem")
            imports.append("from rdkit.Chem import Descriptors, AllChem")
            imports.append("import pandas as pd")
        
        if DrugDesignDomain.BIOINFORMATICS in intent.domains:
            imports.append("from Bio import PDB")
        
        if DrugDesignDomain.GROMACS in intent.domains:
            imports.append("from gromacs_integration import GROMACSManager, GROMACSSystem")
        
        if DrugDesignDomain.PROTEIN_DESIGN in intent.domains:
            imports.append("from protein_design_integration import design_protein_from_prompt")
        
        if DrugDesignDomain.VISUALIZATION in intent.domains:
            imports.append("import py3Dmol")
        
        imports.append("import os")
        imports.append("import numpy as np")
        
        # Add context variables
        context_code = ""
        if context.get("previous_results"):
            context_code = "# Context from previous steps\n"
            for key, value in context["previous_results"].items():
                context_code += f"{key} = {value}\n"
            context_code += "\n"
        
        return "\n".join(imports) + "\n\n" + context_code + code
    
    def _optimize_code(self, code: str, intent: UnifiedPromptIntent) -> str:
        """Optimize generated code"""
        # Remove duplicate imports
        lines = code.split("\n")
        seen_imports = set()
        optimized_lines = []
        
        for line in lines:
            if line.strip().startswith("import") or line.strip().startswith("from"):
                if line not in seen_imports:
                    seen_imports.add(line)
                    optimized_lines.append(line)
            else:
                optimized_lines.append(line)
        
        return "\n".join(optimized_lines)


# ============================================================================
# LangChain Integration for Enhanced Processing
# ============================================================================

# Try to import LangChain integration for hybrid processing
_langchain_integration = None
_smart_router = None

try:
    from langchain_integration import LangChainIntegration, LANGCHAIN_AVAILABLE
    from smart_router import HybridPromptProcessor, SmartPromptRouter, RouterDecision
    
    if LANGCHAIN_AVAILABLE:
        _langchain_integration = LangChainIntegration()
        _smart_router = SmartPromptRouter(langchain_available=True)
        logger.info("LangChain integration loaded for enhanced processing")
except ImportError:
    logger.info("LangChain integration not available, using rule-based processing")


def process_drug_design_prompt(prompt: str, context: Dict = {}) -> Tuple[str, Dict]:
    """
    Process drug design prompt and generate code (with LangChain enhancement)
    
    This function uses a hybrid approach:
    - Simple prompts: Fast rule-based processing (~10ms)
    - Complex prompts: LangChain agent reasoning (~500ms-3s)
    
    Args:
        prompt: Natural language prompt
        context: Additional context
        
    Returns:
        Tuple of (code, metadata)
        
    Example:
        code, metadata = process_drug_design_prompt(
            "Generate 20 aspirin analogs, calculate descriptors, and visualize in 2D"
        )
    """
    # Use hybrid routing if available
    if _smart_router and _langchain_integration:
        routing = _smart_router.route(prompt, context)
        
        # Use LangChain for complex prompts
        if routing.decision == RouterDecision.LANGCHAIN:
            try:
                result = _langchain_integration.process(prompt, context)
                return result.get("code", ""), {
                    "method": "langchain",
                    "complexity": result.get("complexity"),
                    "confidence": result.get("confidence"),
                    "response": result.get("response"),
                }
            except Exception as e:
                logger.warning(f"LangChain processing failed, falling back: {e}")
        
        elif routing.decision == RouterDecision.CLARIFICATION:
            # Return clarification response
            return f"# Clarification needed\n# {routing.reason}", {
                "method": "clarification",
                "needs_input": True,
                "reason": routing.reason,
            }
    
    # Default: rule-based processing
    system = UnifiedPromptSystem()
    return system.process_prompt(prompt, context)


def process_with_langchain(prompt: str, context: Dict = {}) -> Dict:
    """
    Force processing with LangChain (bypasses hybrid routing)
    
    Args:
        prompt: Natural language prompt
        context: Additional context
        
    Returns:
        Dictionary with full LangChain response
    """
    if _langchain_integration:
        return _langchain_integration.process(prompt, context)
    else:
        # Fallback to rule-based
        code, metadata = process_drug_design_prompt(prompt, context)
        return {"code": code, "metadata": metadata, "method": "fallback"}


def get_system_status() -> Dict:
    """Get the status of the prompt processing system"""
    return {
        "langchain_available": _langchain_integration is not None,
        "smart_router_available": _smart_router is not None,
        "langchain_status": _langchain_integration.get_status() if _langchain_integration else None,
    }

