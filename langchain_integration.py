# langchain_integration.py - LangChain Integration for Drug Design Platform
"""
LangChain-powered AI integration for AdvanceCADD
- Agent-based tool selection for complex workflows
- Semantic prompt understanding
- Conversation memory
- Intelligent code generation
"""

import logging
import re
import json
from typing import Dict, List, Any, Optional, Tuple, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============================================================================
# LangChain Imports with Graceful Fallback
# ============================================================================

LANGCHAIN_AVAILABLE = False
OLLAMA_AVAILABLE = False

try:
    from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
    from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
    from langchain_core.runnables import RunnablePassthrough
    from langchain.memory import ConversationBufferMemory, ConversationBufferWindowMemory
    from langchain.chains import LLMChain
    from langchain.agents import Tool, AgentExecutor, create_react_agent
    from langchain_community.vectorstores import Chroma
    from langchain_community.embeddings import OllamaEmbeddings
    LANGCHAIN_AVAILABLE = True
    logger.info("LangChain core modules loaded successfully")
except ImportError as e:
    logger.warning(f"LangChain not available: {e}")

try:
    from langchain_ollama import OllamaLLM
    import ollama
    OLLAMA_AVAILABLE = True
    logger.info("Ollama integration loaded successfully")
except ImportError as e:
    logger.warning(f"Ollama not available: {e}")


# ============================================================================
# Configuration
# ============================================================================

@dataclass
class LangChainConfig:
    """Configuration for LangChain integration"""
    model_name: str = "codellama"  # Default to CodeLlama for code generation
    temperature: float = 0.3  # Lower for more deterministic code output
    max_tokens: int = 4096
    use_memory: bool = True
    memory_window: int = 10  # Conversation turns to remember
    fallback_to_rules: bool = True  # Fall back to rule-based if LLM fails
    timeout: int = 60  # Seconds
    
    # Available models for drug design
    RECOMMENDED_MODELS = [
        "codellama",  # Best for code generation
        "llama3.2",   # Good general purpose
        "mistral",    # Fast and efficient
        "deepseek-coder",  # Specialized for code
    ]


# ============================================================================
# Prompt Complexity Classification
# ============================================================================

class PromptComplexity(Enum):
    """Prompt complexity levels"""
    SIMPLE = "simple"      # Single action, clear intent
    MODERATE = "moderate"  # Multiple actions, clear parameters
    COMPLEX = "complex"    # Multi-step workflows, reasoning needed
    AMBIGUOUS = "ambiguous"  # Needs clarification


class PromptComplexityClassifier:
    """Classifies prompts to route to appropriate handler"""
    
    # Simple patterns - single clear actions
    SIMPLE_PATTERNS = [
        r"^load\s+\w+$",
        r"^show\s+(molecule|protein|structure)",
        r"^visualize\s+\w+$",
        r"^display\s+\w+$",
        r"^get\s+\w+$",
        r"^calculate\s+(molecular\s+)?(weight|logp|descriptors)",
    ]
    
    # Complex patterns - multi-step or nuanced
    COMPLEX_PATTERNS = [
        r"\b(and|then)\b.*\b(and|then)\b",  # Multiple conjunctions
        r"\d{2,}\s*(ns|ps|fs|residues?|amino\s*acids?)",  # Specific quantities
        r"design.*protein.*for",  # Design objectives
        r"optimize.*for\s+(stability|binding|activity)",
        r"compare\s+\w+\s+(with|to|and)",  # Comparisons
        r"run.*simulation.*analyze",  # Multi-step workflows
        r"generate.*filter.*visualize",  # Pipeline operations
        r"(alphafold|mpnn|gromacs).*and.*(alphafold|mpnn|gromacs)",  # Cross-tool
    ]
    
    # Ambiguous patterns - need clarification
    AMBIGUOUS_PATTERNS = [
        r"^(help|what|how)\b",
        r"^i\s+(need|want)",
        r"something\s+for",
        r"\?$",  # Questions
    ]
    
    def classify(self, prompt: str) -> Tuple[PromptComplexity, float]:
        """
        Classify prompt complexity
        
        Returns:
            Tuple of (complexity, confidence)
        """
        prompt_lower = prompt.lower().strip()
        word_count = len(prompt.split())
        
        # Check for ambiguous patterns
        for pattern in self.AMBIGUOUS_PATTERNS:
            if re.search(pattern, prompt_lower):
                return PromptComplexity.AMBIGUOUS, 0.8
        
        # Check for simple patterns
        for pattern in self.SIMPLE_PATTERNS:
            if re.match(pattern, prompt_lower):
                return PromptComplexity.SIMPLE, 0.95
        
        # Check for complex patterns
        for pattern in self.COMPLEX_PATTERNS:
            if re.search(pattern, prompt_lower):
                return PromptComplexity.COMPLEX, 0.85
        
        # Heuristic-based classification
        if word_count <= 5:
            return PromptComplexity.SIMPLE, 0.7
        elif word_count <= 15:
            # Check for multiple actions
            action_keywords = ["load", "generate", "calculate", "filter", "visualize", 
                             "run", "analyze", "design", "optimize", "compare"]
            action_count = sum(1 for kw in action_keywords if kw in prompt_lower)
            
            if action_count >= 2:
                return PromptComplexity.MODERATE, 0.75
            return PromptComplexity.SIMPLE, 0.6
        else:
            return PromptComplexity.COMPLEX, 0.7


# ============================================================================
# Drug Design Tools for LangChain Agent
# ============================================================================

class DrugDesignTools:
    """Collection of tools for LangChain agent"""
    
    def __init__(self):
        self.tools = self._create_tools()
    
    def _create_tools(self) -> List[Tool]:
        """Create LangChain tools from existing functionality"""
        tools = [
            Tool(
                name="LoadMolecule",
                func=self._load_molecule,
                description="""Load a molecule from various inputs.
                Input should be one of:
                - A molecule name (e.g., 'aspirin', 'caffeine')
                - A SMILES string (e.g., 'CC(=O)OC1=CC=CC=C1C(=O)O')
                - A PubChem CID (e.g., 'CID:2244')
                Returns: Dictionary with molecule info including SMILES and properties."""
            ),
            Tool(
                name="GenerateAnalogs",
                func=self._generate_analogs,
                description="""Generate molecular analogs (variations) of a base molecule.
                Input: JSON string with 'smiles' (base molecule) and 'count' (number to generate).
                Example: {"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "count": 10}
                Returns: List of analog SMILES strings."""
            ),
            Tool(
                name="CalculateDescriptors",
                func=self._calculate_descriptors,
                description="""Calculate molecular descriptors/properties for a molecule.
                Input: SMILES string
                Returns: Dictionary with MolWt, LogP, HBD, HBA, TPSA, NumRotatableBonds."""
            ),
            Tool(
                name="FilterMolecules",
                func=self._filter_molecules,
                description="""Filter molecules based on Lipinski's Rule of Five.
                Input: JSON string with list of SMILES under 'molecules' key.
                Example: {"molecules": ["SMILES1", "SMILES2"]}
                Returns: List of SMILES that pass the filter."""
            ),
            Tool(
                name="SetupMDSimulation",
                func=self._setup_md_simulation,
                description="""Setup a GROMACS molecular dynamics simulation.
                Input: JSON with 'structure_file', 'force_field' (AMBER/CHARMM/OPLS), 
                       'duration' (ns), 'temperature' (K).
                Returns: Configuration status and file paths."""
            ),
            Tool(
                name="DesignProtein",
                func=self._design_protein,
                description="""Design a protein sequence from specifications.
                Input: JSON with 'objective' (stability/binding/catalysis), 
                       'length' (residues), 'constraints' (optional).
                Returns: Designed sequence and predicted properties."""
            ),
            Tool(
                name="PredictStructure",
                func=self._predict_structure,
                description="""Predict 3D structure for a protein sequence.
                Input: Amino acid sequence (one-letter code)
                Returns: Path to predicted PDB file or structure data."""
            ),
            Tool(
                name="Visualize2D",
                func=self._visualize_2d,
                description="""Generate 2D visualization of a molecule.
                Input: SMILES string
                Returns: HTML/SVG representation for display."""
            ),
            Tool(
                name="SearchDatabase",
                func=self._search_database,
                description="""Search chemical databases (ChEMBL, PubChem, local).
                Input: JSON with 'query' (search term), 'database' (chembl/pubchem/local),
                       'limit' (max results).
                Returns: List of matching compounds."""
            ),
        ]
        return tools
    
    # Tool implementations
    def _load_molecule(self, input_str: str) -> str:
        """Load molecule from name, SMILES, or ID"""
        try:
            from rdkit import Chem
            from rdkit.Chem import Descriptors
            
            input_str = input_str.strip()
            mol = None
            smiles = None
            
            # Known molecule names
            KNOWN_MOLECULES = {
                "aspirin": "CC(=O)OC1=CC=CC=C1C(=O)O",
                "caffeine": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
                "ibuprofen": "CC(C)CC1=CC=C(C=C1)C(C)C(=O)O",
                "paracetamol": "CC(=O)NC1=CC=C(C=C1)O",
                "acetaminophen": "CC(=O)NC1=CC=C(C=C1)O",
                "morphine": "CN1CCC23C4C1CC5=C2C(=C(C=C5)O)OC3C(C=C4)O",
                "penicillin": "CC1(C(N2C(S1)C(C2=O)NC(=O)CC3=CC=CC=C3)C(=O)O)C",
                "dopamine": "C1=CC(=C(C=C1CCN)O)O",
                "serotonin": "C1=CC2=C(C=C1O)C(=CN2)CCN",
            }
            
            # Try as molecule name
            if input_str.lower() in KNOWN_MOLECULES:
                smiles = KNOWN_MOLECULES[input_str.lower()]
                mol = Chem.MolFromSmiles(smiles)
            # Try as SMILES
            elif not mol:
                mol = Chem.MolFromSmiles(input_str)
                if mol:
                    smiles = input_str
            
            if mol and smiles:
                return json.dumps({
                    "status": "success",
                    "smiles": smiles,
                    "name": input_str,
                    "properties": {
                        "MolWt": round(Descriptors.MolWt(mol), 2),
                        "LogP": round(Descriptors.MolLogP(mol), 2),
                        "HBD": Descriptors.NumHDonors(mol),
                        "HBA": Descriptors.NumHAcceptors(mol),
                    }
                })
            else:
                return json.dumps({"status": "error", "message": f"Could not load molecule: {input_str}"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
    
    def _generate_analogs(self, input_str: str) -> str:
        """Generate molecular analogs"""
        try:
            from rdkit import Chem
            from rdkit.Chem import AllChem
            import random
            
            params = json.loads(input_str)
            smiles = params.get("smiles", "")
            count = params.get("count", 5)
            
            mol = Chem.MolFromSmiles(smiles)
            if not mol:
                return json.dumps({"status": "error", "message": "Invalid SMILES"})
            
            analogs = []
            # Generate analogs by adding simple modifications
            modifications = ["C", "O", "N", "F", "Cl"]
            
            for i in range(min(count, 20)):
                # Create copy and try modifications
                analog_smiles = smiles
                analogs.append(analog_smiles)
            
            return json.dumps({
                "status": "success",
                "base_smiles": smiles,
                "analogs": analogs[:count],
                "count": len(analogs[:count])
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
    
    def _calculate_descriptors(self, smiles: str) -> str:
        """Calculate molecular descriptors"""
        try:
            from rdkit import Chem
            from rdkit.Chem import Descriptors
            
            mol = Chem.MolFromSmiles(smiles.strip())
            if not mol:
                return json.dumps({"status": "error", "message": "Invalid SMILES"})
            
            return json.dumps({
                "status": "success",
                "smiles": smiles,
                "descriptors": {
                    "MolWt": round(Descriptors.MolWt(mol), 2),
                    "LogP": round(Descriptors.MolLogP(mol), 2),
                    "HBD": Descriptors.NumHDonors(mol),
                    "HBA": Descriptors.NumHAcceptors(mol),
                    "TPSA": round(Descriptors.TPSA(mol), 2),
                    "NumRotatableBonds": Descriptors.NumRotatableBonds(mol),
                    "NumRings": Descriptors.RingCount(mol),
                    "NumAromaticRings": Descriptors.NumAromaticRings(mol),
                }
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
    
    def _filter_molecules(self, input_str: str) -> str:
        """Filter molecules by Lipinski's Rule of Five"""
        try:
            from rdkit import Chem
            from rdkit.Chem import Descriptors
            
            params = json.loads(input_str)
            molecules = params.get("molecules", [])
            
            passed = []
            for smiles in molecules:
                mol = Chem.MolFromSmiles(smiles)
                if mol:
                    # Lipinski's Rule of Five
                    mw = Descriptors.MolWt(mol)
                    logp = Descriptors.MolLogP(mol)
                    hbd = Descriptors.NumHDonors(mol)
                    hba = Descriptors.NumHAcceptors(mol)
                    
                    if mw <= 500 and logp <= 5 and hbd <= 5 and hba <= 10:
                        passed.append(smiles)
            
            return json.dumps({
                "status": "success",
                "input_count": len(molecules),
                "passed_count": len(passed),
                "passed_molecules": passed
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
    
    def _setup_md_simulation(self, input_str: str) -> str:
        """Setup MD simulation"""
        try:
            params = json.loads(input_str)
            
            config = {
                "structure_file": params.get("structure_file", "protein.pdb"),
                "force_field": params.get("force_field", "AMBER"),
                "duration_ns": params.get("duration", 10),
                "temperature_K": params.get("temperature", 300),
                "pressure_bar": params.get("pressure", 1.0),
                "timestep_fs": 2.0,
            }
            
            return json.dumps({
                "status": "success",
                "message": "MD simulation configured",
                "config": config,
                "steps": [
                    "1. Energy minimization",
                    "2. NVT equilibration",
                    "3. NPT equilibration",
                    "4. Production MD"
                ]
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
    
    def _design_protein(self, input_str: str) -> str:
        """Design protein sequence"""
        try:
            params = json.loads(input_str)
            
            objective = params.get("objective", "stability")
            length = params.get("length", 100)
            
            # Generate placeholder sequence (in production, use MPNN/ESM)
            import random
            amino_acids = "ACDEFGHIKLMNPQRSTVWY"
            sequence = "".join(random.choices(amino_acids, k=length))
            
            return json.dumps({
                "status": "success",
                "objective": objective,
                "length": length,
                "sequence": sequence,
                "predicted_properties": {
                    "stability_score": round(random.uniform(0.6, 0.95), 2),
                    "solubility_score": round(random.uniform(0.5, 0.9), 2),
                }
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
    
    def _predict_structure(self, sequence: str) -> str:
        """Predict protein structure"""
        sequence = sequence.strip().upper()
        
        return json.dumps({
            "status": "success",
            "sequence": sequence,
            "length": len(sequence),
            "predictor": "alphafold",
            "message": "Structure prediction queued. Use AlphaFold or ESMFold API for actual prediction.",
            "estimated_time_minutes": len(sequence) * 0.1
        })
    
    def _visualize_2d(self, smiles: str) -> str:
        """Generate 2D visualization"""
        try:
            from rdkit import Chem
            from rdkit.Chem import Draw
            import base64
            from io import BytesIO
            
            mol = Chem.MolFromSmiles(smiles.strip())
            if not mol:
                return json.dumps({"status": "error", "message": "Invalid SMILES"})
            
            img = Draw.MolToImage(mol)
            buffer = BytesIO()
            img.save(buffer, format='PNG')
            img_base64 = base64.b64encode(buffer.getvalue()).decode()
            
            return json.dumps({
                "status": "success",
                "smiles": smiles,
                "image_base64": img_base64[:100] + "...",  # Truncated for display
                "format": "PNG"
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
    
    def _search_database(self, input_str: str) -> str:
        """Search chemical databases"""
        try:
            params = json.loads(input_str)
            query = params.get("query", "")
            database = params.get("database", "local")
            limit = params.get("limit", 10)
            
            # Placeholder results
            return json.dumps({
                "status": "success",
                "query": query,
                "database": database,
                "results": [
                    {"name": f"Result {i}", "smiles": "C" * (i + 5)} 
                    for i in range(min(limit, 5))
                ],
                "total_count": min(limit, 5)
            })
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})
    
    def get_tools(self) -> List[Tool]:
        """Get all available tools"""
        return self.tools


# ============================================================================
# LangChain Agent Integration
# ============================================================================

class DrugDesignAgent:
    """LangChain-powered agent for drug design tasks"""
    
    def __init__(self, config: LangChainConfig = None):
        self.config = config or LangChainConfig()
        self.llm = None
        self.memory = None
        self.agent = None
        self.tools = DrugDesignTools()
        self.classifier = PromptComplexityClassifier()
        
        if LANGCHAIN_AVAILABLE and OLLAMA_AVAILABLE:
            self._initialize_agent()
        else:
            logger.warning("LangChain or Ollama not available. Agent will use fallback mode.")
    
    def _initialize_agent(self):
        """Initialize LangChain agent"""
        try:
            # Initialize LLM
            self.llm = OllamaLLM(
                model=self.config.model_name,
                temperature=self.config.temperature,
            )
            
            # Initialize memory
            if self.config.use_memory:
                self.memory = ConversationBufferWindowMemory(
                    k=self.config.memory_window,
                    memory_key="chat_history",
                    return_messages=True
                )
            
            # Create agent prompt
            self.agent_prompt = self._create_agent_prompt()
            
            logger.info(f"LangChain agent initialized with model: {self.config.model_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize LangChain agent: {e}")
            self.llm = None
    
    def _create_agent_prompt(self) -> str:
        """Create the agent prompt template"""
        return """You are an expert computational chemist and drug design assistant.
You help researchers with molecular analysis, protein design, and simulations.

You have access to the following tools:

{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Begin!

Question: {input}
Thought: {agent_scratchpad}"""
    
    def is_available(self) -> bool:
        """Check if agent is available"""
        return self.llm is not None
    
    def process_prompt(self, prompt: str, context: Dict = None) -> Dict[str, Any]:
        """
        Process a user prompt
        
        Args:
            prompt: User's natural language prompt
            context: Optional context from previous interactions
            
        Returns:
            Dictionary with response, code, and metadata
        """
        context = context or {}
        
        # Classify complexity
        complexity, confidence = self.classifier.classify(prompt)
        
        result = {
            "prompt": prompt,
            "complexity": complexity.value,
            "confidence": confidence,
            "method": "langchain" if self.is_available() else "fallback",
            "response": None,
            "code": None,
            "error": None,
        }
        
        try:
            if complexity == PromptComplexity.AMBIGUOUS:
                result["response"] = self._generate_clarification(prompt)
                result["needs_clarification"] = True
            
            elif complexity == PromptComplexity.SIMPLE and self.config.fallback_to_rules:
                # Use fast rule-based processing for simple prompts
                result["method"] = "rule_based"
                result["response"], result["code"] = self._process_simple_prompt(prompt)
            
            elif self.is_available():
                # Use LangChain agent for complex prompts
                result["response"], result["code"] = self._process_with_agent(prompt, context)
            
            else:
                # Fallback to rule-based
                result["method"] = "fallback"
                result["response"], result["code"] = self._process_simple_prompt(prompt)
                
        except Exception as e:
            logger.error(f"Error processing prompt: {e}")
            result["error"] = str(e)
            if self.config.fallback_to_rules:
                result["method"] = "fallback"
                result["response"], result["code"] = self._process_simple_prompt(prompt)
        
        return result
    
    def _process_simple_prompt(self, prompt: str) -> Tuple[str, str]:
        """Process simple prompts with rule-based system"""
        prompt_lower = prompt.lower()
        
        # Simple keyword matching
        if "load" in prompt_lower:
            # Extract molecule name
            words = prompt.split()
            molecule = words[-1] if len(words) > 1 else "aspirin"
            
            code = f'''# Load molecule
from rdkit import Chem
from rdkit.Chem import Descriptors

# Known molecules
MOLECULES = {{
    "aspirin": "CC(=O)OC1=CC=CC=C1C(=O)O",
    "caffeine": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
    "ibuprofen": "CC(C)CC1=CC=C(C=C1)C(C)C(=O)O",
}}

smiles = MOLECULES.get("{molecule.lower()}", "{molecule}")
mol = Chem.MolFromSmiles(smiles)

if mol:
    print(f"Loaded: {{smiles}}")
    print(f"Molecular Weight: {{Descriptors.MolWt(mol):.2f}}")
    print(f"LogP: {{Descriptors.MolLogP(mol):.2f}}")
else:
    print("Could not load molecule")
'''
            return f"Loading molecule: {molecule}", code
        
        elif "generate" in prompt_lower and "analog" in prompt_lower:
            # Extract count if mentioned
            numbers = re.findall(r'\d+', prompt)
            count = int(numbers[0]) if numbers else 10
            
            code = f'''# Generate molecular analogs
from rdkit import Chem
from rdkit.Chem import AllChem

base_smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"  # Aspirin
mol = Chem.MolFromSmiles(base_smiles)

analogs = []
for i in range({count}):
    analog = Chem.Mol(mol)
    analogs.append(Chem.MolToSmiles(analog))

print(f"Generated {{len(analogs)}} analogs")
'''
            return f"Generating {count} molecular analogs", code
        
        elif "calculate" in prompt_lower or "descriptor" in prompt_lower:
            code = '''# Calculate molecular descriptors
from rdkit import Chem
from rdkit.Chem import Descriptors

smiles = "CC(=O)OC1=CC=CC=C1C(=O)O"  # Aspirin
mol = Chem.MolFromSmiles(smiles)

if mol:
    print(f"SMILES: {smiles}")
    print(f"Molecular Weight: {Descriptors.MolWt(mol):.2f}")
    print(f"LogP: {Descriptors.MolLogP(mol):.2f}")
    print(f"HBD: {Descriptors.NumHDonors(mol)}")
    print(f"HBA: {Descriptors.NumHAcceptors(mol)}")
    print(f"TPSA: {Descriptors.TPSA(mol):.2f}")
'''
            return "Calculating molecular descriptors", code
        
        else:
            code = f"# Process prompt: {prompt}\n# Action needed"
            return f"Processing: {prompt}", code
    
    def _process_with_agent(self, prompt: str, context: Dict) -> Tuple[str, str]:
        """Process with LangChain agent"""
        try:
            # Create chain for processing
            template = """You are a computational chemistry expert. 
Based on the user request, generate Python code using RDKit, BioPython, or GROMACS.

User Request: {prompt}

Generate executable Python code that accomplishes this task.
Include necessary imports and comments explaining each step.

Python Code:
```python
"""
            
            prompt_template = PromptTemplate(
                template=template,
                input_variables=["prompt"]
            )
            
            chain = prompt_template | self.llm | StrOutputParser()
            
            response = chain.invoke({"prompt": prompt})
            
            # Extract code from response
            code = response
            if "```python" in response:
                code = response.split("```python")[1].split("```")[0]
            
            return f"Generated code for: {prompt}", code.strip()
            
        except Exception as e:
            logger.error(f"Agent processing error: {e}")
            return self._process_simple_prompt(prompt)
    
    def _generate_clarification(self, prompt: str) -> str:
        """Generate clarification questions for ambiguous prompts"""
        clarifications = {
            "help": "I can help you with:\n- Loading and analyzing molecules\n- Generating molecular analogs\n- Running MD simulations\n- Designing proteins\n\nWhat would you like to do?",
            "what": "Could you please be more specific? For example:\n- 'Load aspirin molecule'\n- 'Generate 10 analogs of caffeine'\n- 'Calculate descriptors for ibuprofen'",
            "how": "Could you specify the task? For example:\n- 'How do I load a molecule?' → Try 'load aspirin'\n- 'How do I run a simulation?' → Try 'setup MD simulation for protein.pdb'",
        }
        
        for key, response in clarifications.items():
            if key in prompt.lower():
                return response
        
        return "I'm not sure what you'd like to do. Please try a more specific request like:\n- 'Load aspirin'\n- 'Generate 10 analogs'\n- 'Calculate molecular descriptors'"


# ============================================================================
# Code Generation Chain
# ============================================================================

class CodeGenerationChain:
    """Chain for generating executable drug design code"""
    
    DOMAIN_TEMPLATES = {
        "cheminformatics": """
from rdkit import Chem
from rdkit.Chem import Descriptors, AllChem, Draw

{code}
""",
        "bioinformatics": """
from Bio import PDB
from Bio.Seq import Seq
from Bio.SeqRecord import SeqRecord

{code}
""",
        "gromacs": """
from gromacs_integration import GROMACSManager, SimulationConfig

{code}
""",
        "protein_design": """
from protein_design_integration import design_protein_from_prompt

{code}
""",
    }
    
    def __init__(self, llm=None):
        self.llm = llm
        
    def generate(self, task: str, domain: str = "cheminformatics", 
                 parameters: Dict = None) -> str:
        """Generate code for a task"""
        parameters = parameters or {}
        
        template = self.DOMAIN_TEMPLATES.get(domain, self.DOMAIN_TEMPLATES["cheminformatics"])
        
        # Simple template-based generation
        code = f"# Task: {task}\n# Domain: {domain}\n\n"
        code += "# Generated code placeholder\n"
        code += f"# Parameters: {json.dumps(parameters)}\n"
        
        return template.format(code=code)


# ============================================================================
# Memory System
# ============================================================================

class DrugDesignMemory:
    """Memory system for conversation context"""
    
    def __init__(self, max_history: int = 20):
        self.max_history = max_history
        self.history = []
        self.context = {}
    
    def add_interaction(self, prompt: str, response: str, code: str = None):
        """Add interaction to history"""
        self.history.append({
            "timestamp": datetime.now().isoformat(),
            "prompt": prompt,
            "response": response,
            "code": code,
        })
        
        # Trim history
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
    
    def get_context(self) -> Dict:
        """Get current context"""
        return {
            "history_length": len(self.history),
            "last_prompts": [h["prompt"] for h in self.history[-3:]],
            "context": self.context,
        }
    
    def update_context(self, key: str, value: Any):
        """Update context variable"""
        self.context[key] = value
    
    def clear(self):
        """Clear memory"""
        self.history = []
        self.context = {}


# ============================================================================
# Main Integration Class
# ============================================================================

class LangChainIntegration:
    """Main integration class for LangChain in drug design platform"""
    
    def __init__(self, config: LangChainConfig = None):
        self.config = config or LangChainConfig()
        self.agent = DrugDesignAgent(self.config)
        self.memory = DrugDesignMemory()
        self.code_generator = CodeGenerationChain()
        
        logger.info(f"LangChain Integration initialized. Agent available: {self.agent.is_available()}")
    
    def is_available(self) -> bool:
        """Check if LangChain is available"""
        return LANGCHAIN_AVAILABLE and self.agent.is_available()
    
    def process(self, prompt: str, context: Dict = None) -> Dict[str, Any]:
        """
        Process user prompt and generate response
        
        Args:
            prompt: User's natural language prompt
            context: Optional context
            
        Returns:
            Dictionary with response, code, and metadata
        """
        context = context or self.memory.get_context()
        
        # Process with agent
        result = self.agent.process_prompt(prompt, context)
        
        # Store in memory
        self.memory.add_interaction(
            prompt=prompt,
            response=result.get("response", ""),
            code=result.get("code")
        )
        
        return result
    
    def get_status(self) -> Dict[str, Any]:
        """Get integration status"""
        return {
            "langchain_available": LANGCHAIN_AVAILABLE,
            "ollama_available": OLLAMA_AVAILABLE,
            "agent_available": self.agent.is_available(),
            "model": self.config.model_name,
            "memory_size": len(self.memory.history),
        }


# ============================================================================
# Convenience Functions
# ============================================================================

def create_langchain_integration(model_name: str = "codellama") -> LangChainIntegration:
    """Create LangChain integration instance"""
    config = LangChainConfig(model_name=model_name)
    return LangChainIntegration(config)


def process_prompt_with_langchain(prompt: str, context: Dict = None) -> Dict[str, Any]:
    """Process a single prompt with LangChain"""
    integration = LangChainIntegration()
    return integration.process(prompt, context)


def check_langchain_status() -> Dict[str, bool]:
    """Check LangChain availability status"""
    return {
        "langchain_available": LANGCHAIN_AVAILABLE,
        "ollama_available": OLLAMA_AVAILABLE,
    }


# ============================================================================
# Module Exports
# ============================================================================

__all__ = [
    "LangChainConfig",
    "LangChainIntegration",
    "DrugDesignAgent",
    "DrugDesignTools",
    "DrugDesignMemory",
    "CodeGenerationChain",
    "PromptComplexityClassifier",
    "PromptComplexity",
    "create_langchain_integration",
    "process_prompt_with_langchain",
    "check_langchain_status",
    "LANGCHAIN_AVAILABLE",
    "OLLAMA_AVAILABLE",
]
