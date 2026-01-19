# Prompt System Integration Guide

## Quick Integration into BioParserA.py

### Step 1: Add Import

Add to the top of `BioParserA.py`:

```python
from unified_prompt_system import process_drug_design_prompt, UnifiedPromptSystem
```

### Step 2: Initialize System

In your `DrugDesignPlatform` class `__init__`:

```python
def __init__(self):
    # ... existing initialization ...
    self.prompt_system = UnifiedPromptSystem()
```

### Step 3: Replace Prompt Handler

Find your prompt processing function and replace with:

```python
def process_user_prompt(self, prompt: str):
    """Process user prompt with unified system"""
    try:
        # Get context from session state
        context = {
            "previous_results": st.session_state.get("previous_results", {}),
            "variables": st.session_state.get("variables", {})
        }
        
        # Process prompt
        code, metadata = process_drug_design_prompt(prompt, context)
        
        # Store metadata
        st.session_state.prompt_metadata = metadata
        
        # Display metadata in sidebar
        with st.sidebar.expander("📊 Prompt Analysis"):
            st.json(metadata)
            if metadata.get("estimated_time"):
                st.info(f"⏱️ Estimated time: {metadata['estimated_time']:.1f}s")
            if metadata.get("dependencies"):
                st.write("📦 Dependencies:", ", ".join(metadata["dependencies"]))
        
        return code
    
    except Exception as e:
        st.error(f"Error processing prompt: {e}")
        return f"# Error: {str(e)}"
```

### Step 4: Add Context Management

After code execution, update context:

```python
def execute_code(self, code: str):
    """Execute generated code and capture results"""
    try:
        # Create execution namespace
        exec_namespace = {
            "__builtins__": __builtins__,
            "st": st,
            "pd": pd,
            "np": np
        }
        
        # Execute code
        exec(code, exec_namespace)
        
        # Capture results
        if "df" in exec_namespace:
            st.session_state.previous_results["last_dataframe"] = exec_namespace["df"]
        if "molecules" in exec_namespace:
            st.session_state.previous_results["last_molecules"] = exec_namespace["molecules"]
        if "mol" in exec_namespace:
            st.session_state.previous_results["last_molecule"] = exec_namespace["mol"]
        
        return True
    
    except Exception as e:
        st.error(f"Execution error: {e}")
        return False
```

### Step 5: Add Prompt Examples

Add to your UI:

```python
def render_prompt_examples():
    """Render prompt examples"""
    examples = [
        {
            "title": "Drug Discovery",
            "prompt": "Generate 20 aspirin analogs, calculate descriptors, filter by LogP 0-5, and visualize in 2D"
        },
        {
            "title": "Protein Analysis",
            "prompt": "Load protein 1ABC, find binding sites, and visualize in 3D"
        },
        {
            "title": "MD Simulation",
            "prompt": "Setup MD system for protein.pdb with AMBER force field, run minimization, then 10ns production MD"
        },
        {
            "title": "Protein Design",
            "prompt": "Design a stable enzyme with 150 amino acids that binds ATP, predict structure with AlphaFold"
        },
        {
            "title": "Multi-Step Workflow",
            "prompt": "Load aspirin, generate 50 analogs, calculate descriptors, filter by drug-likeness, and visualize top 10 in 3D"
        }
    ]
    
    st.sidebar.subheader("💡 Example Prompts")
    for example in examples:
        with st.sidebar.expander(example["title"]):
            st.code(example["prompt"], language=None)
            if st.button(f"Use: {example['title']}", key=f"example_{example['title']}"):
                st.session_state.user_prompt = example["prompt"]
                st.rerun()
```

## Complete Integration Example

Here's a complete example of integrating into the main prompt panel:

```python
def render_prompt_panel():
    """Render enhanced prompt panel with unified system"""
    
    st.header("📝 Prompt-Based Drug Design")
    
    # Example prompts
    render_prompt_examples()
    
    # Main prompt input
    col1, col2 = st.columns([2, 1])
    
    with col1:
        user_prompt = st.text_area(
            "Enter your drug design prompt:",
            height=150,
            placeholder="e.g., 'Generate 20 aspirin analogs, calculate descriptors, and visualize in 2D and 3D'",
            key="user_prompt",
            help="Describe what you want to do. The system will generate executable code."
        )
    
    with col2:
        st.subheader("Options")
        use_context = st.checkbox("Use previous results", value=True)
        show_metadata = st.checkbox("Show analysis", value=True)
        auto_execute = st.checkbox("Auto-execute", value=False)
    
    # Process button
    if st.button("🚀 Generate Code", type="primary", use_container_width=True):
        if user_prompt:
            with st.spinner("Processing prompt..."):
                # Get context
                context = {}
                if use_context:
                    context = {
                        "previous_results": st.session_state.get("previous_results", {}),
                        "variables": st.session_state.get("variables", {})
                    }
                
                # Process prompt
                code, metadata = process_drug_design_prompt(user_prompt, context)
                
                # Store results
                st.session_state.generated_code = code
                st.session_state.prompt_metadata = metadata
                
                st.success("✅ Code generated successfully!")
                
                # Show metadata
                if show_metadata:
                    with st.expander("📊 Prompt Analysis"):
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Domains", len(metadata.get("domains", [])))
                        with col2:
                            st.metric("Complexity", metadata.get("complexity", "unknown"))
                        with col3:
                            if metadata.get("estimated_time"):
                                st.metric("Est. Time", f"{metadata['estimated_time']:.1f}s")
                        
                        st.write("**Domains:**", ", ".join(metadata.get("domains", [])))
                        st.write("**Primary Action:**", metadata.get("primary_action", "unknown"))
                        if metadata.get("dependencies"):
                            st.write("**Dependencies:**", ", ".join(metadata["dependencies"]))
                
                # Auto-execute if enabled
                if auto_execute:
                    execute_code(code)
        else:
            st.warning("Please enter a prompt")
    
    # Display generated code
    if st.session_state.get("generated_code"):
        st.subheader("💻 Generated Code")
        st.code(st.session_state.generated_code, language="python")
        
        # Execute button
        if st.button("▶️ Execute Code", type="primary"):
            execute_code(st.session_state.generated_code)
```

## Advanced Features

### 1. Context Chaining

```python
# First prompt
code1, _ = process_drug_design_prompt("Load aspirin and generate 20 analogs")

# Execute and capture
exec(code1)
context = {"previous_results": {"analogs": analogs}}

# Second prompt uses previous results
code2, _ = process_drug_design_prompt(
    "Calculate descriptors for the analogs",
    context=context
)
```

### 2. Workflow Templates

```python
# Use predefined workflow
system = UnifiedPromptSystem()
template = system.workflow_templates["drug_discovery_pipeline"]

# Customize template
custom_template = {
    **template,
    "steps": [
        {**step, "params": {**step["params"], "count": 50}}
        for step in template["steps"]
    ]
}

# Generate code from template
code = system._generate_workflow_code(custom_template, intent, context)
```

### 3. Batch Processing

```python
prompts = [
    "Generate 20 aspirin analogs",
    "Generate 20 ibuprofen analogs",
    "Generate 20 paracetamol analogs"
]

results = []
for prompt in prompts:
    code, metadata = process_drug_design_prompt(prompt)
    results.append({"prompt": prompt, "code": code, "metadata": metadata})
```

## Testing

### Test Prompts

```python
test_prompts = [
    "Load aspirin",
    "Generate 10 aspirin analogs",
    "Calculate descriptors for aspirin",
    "Load protein 1ABC",
    "Setup MD system for protein.pdb",
    "Design a stable protein with 100 amino acids",
    "Generate 20 analogs, calculate descriptors, and visualize"
]

for prompt in test_prompts:
    code, metadata = process_drug_design_prompt(prompt)
    print(f"\nPrompt: {prompt}")
    print(f"Domains: {metadata.get('domains')}")
    print(f"Action: {metadata.get('primary_action')}")
    print(f"Complexity: {metadata.get('complexity')}")
```

## Troubleshooting

### Common Issues

1. **Import Errors**: Check that all modules are installed
2. **Context Not Working**: Ensure previous_results are stored correctly
3. **Code Not Executing**: Check execution namespace includes required modules
4. **Metadata Missing**: Verify prompt contains recognizable keywords

### Debug Mode

```python
# Enable debug logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Process with debug
code, metadata = process_drug_design_prompt(prompt, context)
print(f"Debug: {metadata}")
```

---

*Complete Integration Guide*
*Ready for Production Use*
