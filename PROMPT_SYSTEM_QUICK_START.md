# Prompt System Quick Start

## 🚀 5-Minute Setup

### 1. Import Module

```python
from unified_prompt_system import process_drug_design_prompt
```

### 2. Process Prompt

```python
code, metadata = process_drug_design_prompt(
    "Generate 20 aspirin analogs and calculate descriptors"
)
```

### 3. Execute Code

```python
exec(code)
```

## 📝 Example Prompts

### Cheminformatics
- `"Load aspirin and visualize in 2D"`
- `"Generate 20 caffeine analogs with LogP between 0 and 5"`
- `"Calculate descriptors for aspirin and filter by drug-likeness"`

### Bioinformatics
- `"Load protein 1ABC and find binding sites"`
- `"Analyze protein sequence MKTAYIAKQR..."`
- `"Visualize protein structure in 3D"`

### GROMACS
- `"Setup MD system for protein.pdb with AMBER force field"`
- `"Run minimization then 10ns production MD at 300K"`
- `"Analyze trajectory and calculate RMSD"`

### Protein Design
- `"Design a stable enzyme with 150 amino acids"`
- `"Predict structure of sequence MKTAY... using AlphaFold"`
- `"Design protein that binds ATP and generate molecules"`

### Multi-Domain
- `"Load protein 1ABC, find binding site, generate 10 drug molecules, and run MD"`
- `"Design enzyme, predict structure, optimize, and analyze"`

## 🎯 Productivity Tips

1. **Be Specific**: Include numbers, constraints, and objectives
2. **Chain Prompts**: Reference previous results
3. **Use Templates**: Leverage workflow templates
4. **Review Code**: Always check generated code before execution

## ✅ Ready to Use!

The unified prompt system is ready to increase your drug design productivity!

---

*Quick Start Guide - Get Started in 5 Minutes*
