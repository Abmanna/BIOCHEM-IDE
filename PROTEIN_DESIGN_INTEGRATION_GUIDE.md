# Protein Design Integration Guide

## Overview

This guide explains how to integrate prompt-based protein design tools (AlphaFold, OmegaFold, RoseTTAFold, MPNN) into the AdvanceCADD platform.

## Quick Start

### 1. Installation

```bash
# Install required packages
pip install biopython numpy pandas

# For structure prediction (choose one or more):
# AlphaFold (via ColabFold API - no installation needed)
# Or install local AlphaFold (complex, see AlphaFold docs)

# OmegaFold
pip install omegafold

# RoseTTAFold (requires separate installation)
# See: https://github.com/RosettaCommons/RoseTTAFold

# ProteinMPNN
# See: https://github.com/dauparas/ProteinMPNN
```

### 2. Basic Usage

```python
from protein_design_integration import design_protein_from_prompt

# Design protein from prompt
result = design_protein_from_prompt(
    "Design a stable enzyme with 150 amino acids that binds to ATP",
    optimize=True,
    generate_molecules=True
)

# Access results
print(f"Sequence: {result.sequence}")
print(f"Structure: {result.predicted_structure}")
print(f"Metrics: {result.design_metrics}")
print(f"Generated molecules: {len(result.generated_molecules)}")
```

## Integration with BioParserA.py

### Step 1: Add Protein Design Module

Add to `BioParserA.py`:

```python
# At the top with other imports
from protein_design_integration import (
    design_protein_from_prompt,
    ProteinDesignIntegration,
    StructurePredictor,
    SequenceDesigner
)
from protein_design_ui import render_protein_design_interface
```

### Step 2: Add to Main Menu

In the `DrugDesignPlatform.run()` method, add:

```python
def run(self):
    # ... existing code ...
    
    # Add protein design to sidebar
    page = st.sidebar.selectbox(
        "Navigation",
        ["Dashboard", "Database", "Workflow", "GROMACS", "Protein Design", "Settings"]
    )
    
    if page == "Protein Design":
        render_protein_design_interface()
    # ... rest of code ...
```

### Step 3: Add Prompt Actions

Extend the prompt system to recognize protein design prompts:

```python
# In the prompt processor, add protein design actions:

PROTEIN_DESIGN_ACTIONS = {
    "design_protein": "Design protein from prompt",
    "predict_structure": "Predict protein structure",
    "optimize_structure": "Optimize protein structure",
    "design_sequence": "Design protein sequence",
    "generate_molecules": "Generate molecules from sequence"
}
```

## Prompt Examples

### Example 1: Simple Design

**Prompt:**
```
Design a stable protein with 100 amino acids
```

**Generated Code:**
```python
from protein_design_integration import design_protein_from_prompt

result = design_protein_from_prompt(
    "Design a stable protein with 100 amino acids",
    use_alphafold=True,
    optimize=True
)

print(f"Designed sequence: {result.sequence}")
```

### Example 2: Enzyme Design

**Prompt:**
```
Design an enzyme that binds to glucose and catalyzes its breakdown. Use AlphaFold for structure prediction and MPNN for sequence design.
```

**Generated Code:**
```python
from protein_design_integration import design_protein_from_prompt

result = design_protein_from_prompt(
    "Design an enzyme that binds to glucose and catalyzes its breakdown",
    use_alphafold=True,
    use_mpnn=True,
    optimize=True,
    generate_molecules=True
)

print(f"Sequence: {result.sequence}")
print(f"Structure: {result.predicted_structure}")
print(f"Generated {len(result.generated_molecules)} molecules")
```

### Example 3: Structure Optimization

**Prompt:**
```
Optimize the structure of protein sequence MKTAYIAKQRQISFVKSHFSRQLEERLGLIEVQAPILSRVGDGTQDNLSGAEKAVQVKVKALPDAQFEVVHSLAKWKRQTLGQHKS using AlphaFold
```

**Generated Code:**
```python
from protein_design_integration import design_protein_from_prompt

sequence = "MKTAYIAKQRQISFVKSHFSRQLEERLGLIEVQAPILSRVGDGTQDNLSGAEKAVQVKVKALPDAQFEVVHSLAKWKRQTLGQHKS"

result = design_protein_from_prompt(
    f"Optimize structure of sequence: {sequence}",
    sequence=sequence,
    use_alphafold=True,
    optimize=True
)

print(f"Optimized structure: {result.optimized_structure}")
```

## Tool Configuration

### AlphaFold Setup

**Option 1: ColabFold API (Recommended for testing)**
```python
# No installation needed, uses API
integration = ProteinDesignIntegration(alphafold_path="api")
```

**Option 2: Local AlphaFold**
```python
# Set path to AlphaFold installation
integration = ProteinDesignIntegration(
    alphafold_path="/path/to/alphafold/run_alphafold.py"
)
```

### OmegaFold Setup

```bash
pip install omegafold
```

```python
integration = ProteinDesignIntegration(
    omegafold_path="omegafold"  # Should be in PATH
)
```

### RoseTTAFold Setup

```bash
# Clone repository
git clone https://github.com/RosettaCommons/RoseTTAFold.git
cd RoseTTAFold
# Follow installation instructions
```

```python
integration = ProteinDesignIntegration(
    rosettafold_path="/path/to/RoseTTAFold/network/predict.py"
)
```

### ProteinMPNN Setup

```bash
# Clone repository
git clone https://github.com/dauparas/ProteinMPNN.git
cd ProteinMPNN
# Install dependencies
pip install -r requirements.txt
```

```python
integration = ProteinDesignIntegration(
    mpnn_path="/path/to/ProteinMPNN/protein_mpnn_run.py"
)
```

## Workflow Integration

### Complete Design Workflow

```python
from protein_design_integration import (
    ProteinDesignPrompt,
    ProteinDesignIntegration,
    StructurePredictor,
    SequenceDesigner
)

# Create design prompt
prompt = ProteinDesignPrompt(
    prompt="Design a stable enzyme with 150 amino acids",
    design_objective="stability",
    predictor=StructurePredictor.ALPHAFOLD,
    designer=SequenceDesigner.MPNN,
    optimization=True,
    generate_molecules=True
)

# Process design
integration = ProteinDesignIntegration()
result = integration.process_design_prompt(prompt)

# Use results
print(f"Sequence: {result.sequence}")
print(f"Structure: {result.predicted_structure}")
print(f"Metrics: {result.design_metrics}")
```

## Streamlit UI Integration

### Add to BioParserA.py

```python
# In the main menu
if st.sidebar.button("🧬 Protein Design"):
    from protein_design_ui import render_protein_design_interface
    render_protein_design_interface()
```

### UI Features

1. **Prompt Design Tab**: Natural language protein design
2. **Manual Design Tab**: Direct sequence input and analysis
3. **Results Tab**: View all design results
4. **Settings Tab**: Configure tool paths

## Prompt System Integration

### Extend Prompt Actions

Add to `enhanced_prompt_optimization.py`:

```python
PROTEIN_DESIGN_ACTIONS = {
    "design_protein": {
        "description": "Design protein from natural language prompt",
        "parameters": ["prompt", "objective", "length"],
        "code_template": """
from protein_design_integration import design_protein_from_prompt

result = design_protein_from_prompt(
    "{prompt}",
    use_alphafold=True,
    optimize={optimize}
)

print(f"Designed sequence: {{result.sequence}}")
"""
    },
    "predict_structure": {
        "description": "Predict protein structure",
        "parameters": ["sequence", "predictor"],
        "code_template": """
from protein_design_integration import design_protein_from_prompt

result = design_protein_from_prompt(
    "Predict structure of sequence: {sequence}",
    sequence="{sequence}",
    use_{predictor}=True
)

print(f"Structure: {{result.predicted_structure}}")
"""
    }
}
```

## Advanced Usage

### Custom Design Constraints

```python
from protein_design_integration import ProteinDesignPrompt, ProteinDesignIntegration

prompt = ProteinDesignPrompt(
    prompt="Design a stable protein",
    sequence="MKTAYIAKQR...",
    constraints={
        "min_length": 100,
        "max_length": 200,
        "required_residues": ["H", "D", "E"],  # Catalytic triad
        "disallowed_regions": [(50, 60)]  # Avoid certain regions
    },
    design_objective="catalysis"
)

integration = ProteinDesignIntegration()
result = integration.process_design_prompt(prompt)
```

### Batch Design

```python
prompts = [
    "Design a stable protein with 100 amino acids",
    "Design an enzyme that binds ATP",
    "Design an antibody fragment"
]

results = []
for prompt_text in prompts:
    result = design_protein_from_prompt(prompt_text)
    results.append(result)

# Analyze results
for i, result in enumerate(results):
    print(f"Design {i+1}: {result.sequence[:50]}...")
    print(f"  Fitness: {result.design_metrics.get('fitness_score', 0)}")
```

## Troubleshooting

### Tool Not Found

If a tool is not found:
1. Check if it's installed: `which alphafold` (Linux/Mac) or `where alphafold` (Windows)
2. Add to PATH or specify full path in settings
3. For API-based tools (ColabFold), ensure internet connection

### Structure Prediction Fails

1. Check sequence length (some tools have limits)
2. Verify input format (FASTA)
3. Check tool-specific error messages
4. Try alternative predictor

### MPNN Design Fails

1. Ensure structure file is valid PDB format
2. Check if structure has required atoms
3. Verify MPNN installation and dependencies

## Performance Tips

1. **Use ColabFold API** for quick testing (no local installation)
2. **Cache results** to avoid redundant predictions
3. **Use shorter sequences** for faster testing
4. **Parallel processing** for batch designs

## Example Integration

Complete example integrating with existing prompt system:

```python
# In BioParserA.py prompt handler

def handle_protein_design_prompt(prompt_text: str):
    """Handle protein design prompts"""
    from protein_design_integration import design_protein_from_prompt
    
    # Extract design parameters from prompt
    if "alphafold" in prompt_text.lower():
        use_alphafold = True
    elif "omegafold" in prompt_text.lower():
        use_omegafold = True
    else:
        use_alphafold = True  # Default
    
    # Generate code
    code = f"""
from protein_design_integration import design_protein_from_prompt

result = design_protein_from_prompt(
    "{prompt_text}",
    use_alphafold={use_alphafold},
    optimize=True,
    generate_molecules=True
)

# Display results
print(f"Designed sequence: {{result.sequence}}")
print(f"Sequence length: {{len(result.sequence)}}")
print(f"Design metrics: {{result.design_metrics}}")

if result.predicted_structure:
    print(f"Predicted structure: {{result.predicted_structure}}")

if result.generated_molecules:
    print(f"Generated {{len(result.generated_molecules)}} molecules:")
    for mol in result.generated_molecules:
        print(f"  - {{mol['smiles']}}")
"""
    
    return code
```

## Next Steps

1. Install required tools
2. Configure tool paths in settings
3. Test with example prompts
4. Integrate with existing workflow system
5. Add custom constraints and objectives

---

*Last Updated: January 2026*
