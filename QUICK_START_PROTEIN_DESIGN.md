# Quick Start: Protein Design Integration

## 🚀 Quick Integration Steps

### 1. Add to BioParserA.py

Add these imports at the top:

```python
from protein_design_integration import design_protein_from_prompt
from protein_design_prompt_integration import (
    detect_protein_design_prompt,
    extract_protein_design_intent,
    generate_protein_design_code
)
```

### 2. Add to Prompt Handler

In your prompt processing function:

```python
def process_user_prompt(prompt: str):
    # Check for protein design prompts
    if detect_protein_design_prompt(prompt):
        intent = extract_protein_design_intent(prompt)
        code = generate_protein_design_code(prompt, intent)
        return code
    
    # ... rest of your prompt processing ...
```

### 3. Add UI Component

In your main menu:

```python
if st.sidebar.button("🧬 Protein Design"):
    from protein_design_ui import render_protein_design_interface
    render_protein_design_interface()
```

## 📝 Example Prompts

Try these prompts in your IDE:

1. **Simple Design:**
   ```
   Design a stable protein with 100 amino acids using AlphaFold
   ```

2. **Enzyme Design:**
   ```
   Design an enzyme that binds to ATP and catalyzes phosphorylation. Use MPNN for sequence design and AlphaFold for structure prediction.
   ```

3. **Structure Prediction:**
   ```
   Predict the structure of sequence MKTAYIAKQRQISFVKSHFSRQLEERLGLIEVQAPILSRVGDGTQDNLSGAEKAVQVKVKALPDAQFEVVHSLAKWKRQTLGQHKS using AlphaFold
   ```

4. **With Molecule Generation:**
   ```
   Design a peptide with 50 amino acids and generate small molecules from it
   ```

## 🔧 Tool Setup

### Minimal Setup (API-based)

No installation needed - uses ColabFold API:

```python
# Works out of the box!
result = design_protein_from_prompt("Design a stable protein")
```

### Full Setup

Install tools for local execution:

```bash
# OmegaFold (easiest)
pip install omegafold

# AlphaFold (complex, see docs)
# Or use ColabFold API (recommended)

# ProteinMPNN
git clone https://github.com/dauparas/ProteinMPNN.git
cd ProteinMPNN
pip install -r requirements.txt
```

## ✅ Test Integration

Run this test:

```python
from protein_design_integration import design_protein_from_prompt

result = design_protein_from_prompt(
    "Design a stable protein with 50 amino acids",
    optimize=True
)

print(f"Sequence: {result.sequence}")
print(f"Length: {len(result.sequence)}")
print(f"Metrics: {result.design_metrics}")
```

## 🎯 What You Get

- ✅ Prompt-based protein design
- ✅ AlphaFold/OmegaFold/RoseTTAFold integration
- ✅ MPNN sequence design
- ✅ Structure optimization
- ✅ Molecule generation from sequences
- ✅ Complete Streamlit UI
- ✅ Integration with existing prompt system

---

*Ready to use! Start designing proteins with natural language prompts.*
