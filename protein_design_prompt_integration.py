# protein_design_prompt_integration.py - Integration with BioParserA.py Prompt System

"""
Integration code to add protein design capabilities to the existing prompt system
Add this to BioParserA.py to enable prompt-based protein design
"""

from typing import Dict, List, Optional, Any
import re
from protein_design_integration import (
    design_protein_from_prompt,
    ProteinDesignPrompt,
    StructurePredictor,
    SequenceDesigner
)


# Add these actions to the prompt system
PROTEIN_DESIGN_ACTIONS = {
    "design_protein": {
        "description": "Design protein from natural language prompt",
        "domain": "protein_design",
        "parameters": ["prompt", "objective", "length", "predictor"]
    },
    "predict_structure": {
        "description": "Predict protein structure using AlphaFold/OmegaFold/RoseTTAFold",
        "domain": "protein_design",
        "parameters": ["sequence", "predictor"]
    },
    "optimize_structure": {
        "description": "Optimize protein structure",
        "domain": "protein_design",
        "parameters": ["structure_file", "method"]
    },
    "design_sequence": {
        "description": "Design protein sequence using MPNN",
        "domain": "protein_design",
        "parameters": ["structure", "constraints"]
    },
    "generate_molecules": {
        "description": "Generate small molecules from protein sequence",
        "domain": "protein_design",
        "parameters": ["sequence", "fragment_length"]
    }
}


# Code templates for prompt-to-code generation
PROTEIN_DESIGN_CODE_TEMPLATES = {
    "design_protein": """
# Protein Design from Prompt
from protein_design_integration import design_protein_from_prompt

# Design protein
result = design_protein_from_prompt(
    "{prompt}",
    sequence={sequence},
    use_alphafold={use_alphafold},
    use_omegafold={use_omegafold},
    use_rosettafold={use_rosettafold},
    use_mpnn={use_mpnn},
    optimize={optimize},
    generate_molecules={generate_molecules}
)

# Display results
print("=" * 60)
print("PROTEIN DESIGN RESULTS")
print("=" * 60)
print(f"\\nDesigned Sequence:")
print(result.sequence)
print(f"\\nSequence Length: {{len(result.sequence)}} amino acids")
print(f"\\nDesign Metrics:")
for key, value in result.design_metrics.items():
    print(f"  - {{key}}: {{value}}")

if result.predicted_structure:
    print(f"\\nPredicted Structure: {{result.predicted_structure}}")
    if os.path.exists(result.predicted_structure):
        print("  ✓ Structure file available")

if result.optimized_structure:
    print(f"\\nOptimized Structure: {{result.optimized_structure}}")
    if os.path.exists(result.optimized_structure):
        print("  ✓ Optimized structure file available")

if result.generated_molecules:
    print(f"\\nGenerated Molecules ({{len(result.generated_molecules)}}):")
    for i, mol in enumerate(result.generated_molecules[:10], 1):
        print(f"  {{i}}. {{mol.get('smiles', 'N/A')}}")
        if 'molecular_weight' in mol:
            print(f"     MW: {{mol['molecular_weight']:.2f}}")

print("\\n" + "=" * 60)
""",

    "predict_structure": """
# Predict Protein Structure
from protein_design_integration import design_protein_from_prompt

sequence = "{sequence}"

result = design_protein_from_prompt(
    f"Predict structure of sequence: {{sequence}}",
    sequence=sequence,
    use_alphafold={use_alphafold},
    use_omegafold={use_omegafold},
    use_rosettafold={use_rosettafold},
    optimize={optimize}
)

print(f"Sequence: {{result.sequence}}")
print(f"Predicted Structure: {{result.predicted_structure}}")
if result.predicted_structure and os.path.exists(result.predicted_structure):
    print("✓ Structure file ready")
""",

    "optimize_structure": """
# Optimize Protein Structure
from protein_design_integration import design_protein_from_prompt

structure_file = "{structure_file}"

result = design_protein_from_prompt(
    f"Optimize structure from file: {{structure_file}}",
    structure_file=structure_file,
    optimize=True
)

print(f"Optimized Structure: {{result.optimized_structure}}")
print(f"Optimization Metrics: {{result.design_metrics}}")
""",

    "design_sequence": """
# Design Protein Sequence
from protein_design_integration import design_protein_from_prompt

structure_file = "{structure_file}"

result = design_protein_from_prompt(
    f"Design sequence for structure: {{structure_file}}",
    structure_file=structure_file,
    use_mpnn=True
)

print(f"Designed Sequence: {{result.sequence}}")
print(f"Design Metrics: {{result.design_metrics}}")
""",

    "generate_molecules": """
# Generate Molecules from Protein Sequence
from protein_design_integration import design_protein_from_prompt

sequence = "{sequence}"

result = design_protein_from_prompt(
    f"Generate molecules from sequence: {{sequence}}",
    sequence=sequence,
    generate_molecules=True
)

print(f"Sequence: {{result.sequence}}")
print(f"\\nGenerated {{len(result.generated_molecules)}} molecules:")

for i, mol in enumerate(result.generated_molecules, 1):
    print(f"\\n{{i}}. {{mol.get('smiles', 'N/A')}}")
    print(f"   Sequence fragment: {{mol.get('sequence', 'N/A')}}")
    if 'molecular_weight' in mol:
        print(f"   Molecular Weight: {{mol['molecular_weight']:.2f}}")
    if 'logp' in mol:
        print(f"   LogP: {{mol['logp']:.2f}}")
"""
}


def detect_protein_design_prompt(prompt: str) -> bool:
    """Detect if prompt is for protein design"""
    protein_keywords = [
        "design protein", "design enzyme", "design antibody",
        "predict structure", "protein structure", "alphafold", "omegafold",
        "rosettafold", "mpnn", "protein sequence", "amino acid",
        "peptide", "optimize structure", "protein design"
    ]
    
    prompt_lower = prompt.lower()
    return any(keyword in prompt_lower for keyword in protein_keywords)


def extract_protein_design_intent(prompt: str) -> Dict[str, Any]:
    """Extract protein design intent from prompt"""
    prompt_lower = prompt.lower()
    intent = {
        "action": "design_protein",
        "use_alphafold": False,
        "use_omegafold": False,
        "use_rosettafold": False,
        "use_mpnn": False,
        "optimize": True,
        "generate_molecules": False,
        "sequence": None,
        "structure_file": None
    }
    
    # Detect predictor
    if "alphafold" in prompt_lower:
        intent["use_alphafold"] = True
    elif "omegafold" in prompt_lower:
        intent["use_omegafold"] = True
    elif "rosettafold" in prompt_lower or "rosetta" in prompt_lower:
        intent["use_rosettafold"] = True
    else:
        intent["use_alphafold"] = True  # Default
    
    # Detect MPNN
    if "mpnn" in prompt_lower or "design sequence" in prompt_lower:
        intent["use_mpnn"] = True
    
    # Detect optimization
    if "optimize" in prompt_lower or "minimize" in prompt_lower:
        intent["optimize"] = True
    
    # Detect molecule generation
    if "generate molecule" in prompt_lower or "create molecule" in prompt_lower:
        intent["generate_molecules"] = True
    
    # Extract sequence (look for amino acid sequences)
    sequence_match = re.search(r'[ACDEFGHIKLMNPQRSTVWY]{10,}', prompt.upper())
    if sequence_match:
        intent["sequence"] = sequence_match.group(0)
    
    # Detect action type
    if "predict" in prompt_lower and "structure" in prompt_lower:
        intent["action"] = "predict_structure"
    elif "optimize" in prompt_lower:
        intent["action"] = "optimize_structure"
    elif "design sequence" in prompt_lower:
        intent["action"] = "design_sequence"
    elif "generate molecule" in prompt_lower:
        intent["action"] = "generate_molecules"
    
    return intent


def generate_protein_design_code(prompt: str, intent: Dict[str, Any]) -> str:
    """Generate Python code for protein design"""
    action = intent["action"]
    template = PROTEIN_DESIGN_CODE_TEMPLATES.get(action, PROTEIN_DESIGN_CODE_TEMPLATES["design_protein"])
    
    # Format template with intent parameters
    code = template.format(
        prompt=prompt,
        sequence=f'"{intent["sequence"]}"' if intent["sequence"] else "None",
        use_alphafold=intent["use_alphafold"],
        use_omegafold=intent["use_omegafold"],
        use_rosettafold=intent["use_rosettafold"],
        use_mpnn=intent["use_mpnn"],
        optimize=intent["optimize"],
        generate_molecules=intent["generate_molecules"],
        structure_file=intent.get("structure_file", ""),
        sequence=intent.get("sequence", "")
    )
    
    return code


# Integration function for BioParserA.py
def handle_protein_design_in_prompt_system(prompt: str) -> Optional[str]:
    """
    Handle protein design prompts in the existing prompt system
    
    Usage in BioParserA.py:
    
    # In the prompt processing function:
    if detect_protein_design_prompt(prompt):
        intent = extract_protein_design_intent(prompt)
        code = generate_protein_design_code(prompt, intent)
        return code
    """
    if detect_protein_design_prompt(prompt):
        intent = extract_protein_design_intent(prompt)
        code = generate_protein_design_code(prompt, intent)
        return code
    return None


# Example integration in BioParserA.py prompt handler
EXAMPLE_INTEGRATION = """
# Add to BioParserA.py in the prompt processing section:

from protein_design_prompt_integration import (
    detect_protein_design_prompt,
    extract_protein_design_intent,
    generate_protein_design_code
)

# In your prompt processing function:
def process_prompt(prompt: str):
    # ... existing prompt processing ...
    
    # Check for protein design prompts
    if detect_protein_design_prompt(prompt):
        intent = extract_protein_design_intent(prompt)
        code = generate_protein_design_code(prompt, intent)
        
        # Add import if not present
        if "from protein_design_integration import" not in code:
            code = "from protein_design_integration import design_protein_from_prompt\nimport os\n\n" + code
        
        return code
    
    # ... rest of prompt processing ...
"""
