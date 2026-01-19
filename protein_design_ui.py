# protein_design_ui.py - Streamlit UI for Protein Design Integration

"""
Streamlit UI Components for Protein Design
Integrates with BioParserA.py for prompt-based protein design
"""

import streamlit as st
from typing import Dict, Optional, List
import json
from protein_design_integration import (
    design_protein_from_prompt,
    ProteinDesignPrompt,
    StructurePredictor,
    SequenceDesigner,
    DesignWorkflowResult,
    ProteinDesignIntegration
)


def render_protein_design_interface():
    """Render protein design interface in Streamlit"""
    
    st.header("🧬 Protein Design Studio")
    st.markdown("Design proteins using natural language prompts with AlphaFold, OmegaFold, RoseTTAFold, and MPNN")
    
    # Tab layout
    tab1, tab2, tab3, tab4 = st.tabs([
        "🎯 Prompt Design",
        "🔧 Manual Design",
        "📊 Results",
        "⚙️ Settings"
    ])
    
    with tab1:
        render_prompt_design_tab()
    
    with tab2:
        render_manual_design_tab()
    
    with tab3:
        render_results_tab()
    
    with tab4:
        render_settings_tab()


def render_prompt_design_tab():
    """Render prompt-based design tab"""
    
    st.subheader("Natural Language Protein Design")
    
    # Prompt input
    prompt_text = st.text_area(
        "Enter your protein design prompt:",
        placeholder="Example: Design a stable enzyme with 150 amino acids that binds to ATP and catalyzes phosphorylation",
        height=100
    )
    
    # Quick examples
    with st.expander("📝 Example Prompts"):
        examples = [
            "Design a stable protein with 100 amino acids",
            "Create an enzyme that binds to glucose and catalyzes its breakdown",
            "Design an antibody fragment that targets cancer cells",
            "Create a receptor protein with high binding affinity for dopamine",
            "Design a stable scaffold protein with 200 residues"
        ]
        for example in examples:
            if st.button(example, key=f"example_{example[:20]}"):
                prompt_text = example
                st.rerun()
    
    if prompt_text:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Design Options")
            
            # Sequence input (optional)
            sequence_input = st.text_input(
                "Starting sequence (optional):",
                placeholder="MKTAYIAKQR...",
                help="Provide a starting sequence or leave blank for de novo design"
            )
            
            # Design objective
            design_objective = st.selectbox(
                "Design Objective:",
                ["stability", "binding", "catalysis", "folding", "expression", "selectivity"]
            )
            
            # Generate molecules option
            generate_molecules = st.checkbox(
                "Generate small molecules from sequence",
                value=False,
                help="Generate peptide fragments and cyclic peptides from designed sequence"
            )
        
        with col2:
            st.subheader("Structure Prediction")
            
            # Predictor selection
            predictor = st.radio(
                "Structure Predictor:",
                ["AlphaFold", "OmegaFold", "RoseTTAFold", "Auto"],
                help="Select structure prediction tool"
            )
            
            # Sequence designer
            use_mpnn = st.checkbox(
                "Use MPNN for sequence design",
                value=True,
                help="Use ProteinMPNN for intelligent sequence design"
            )
            
            # Optimization
            optimize_structure = st.checkbox(
                "Optimize structure",
                value=True,
                help="Perform structure optimization after prediction"
            )
        
        # Run design
        if st.button("🚀 Design Protein", type="primary", use_container_width=True):
            with st.spinner("Designing protein..."):
                try:
                    # Map predictor
                    predictor_map = {
                        "AlphaFold": StructurePredictor.ALPHAFOLD,
                        "OmegaFold": StructurePredictor.OMEGAFOLD,
                        "RoseTTAFold": StructurePredictor.ROSETTAFOLD,
                        "Auto": None
                    }
                    
                    # Create design prompt
                    design_prompt = ProteinDesignPrompt(
                        prompt=prompt_text,
                        sequence=sequence_input if sequence_input else None,
                        design_objective=design_objective,
                        predictor=predictor_map.get(predictor),
                        designer=SequenceDesigner.MPNN if use_mpnn else None,
                        optimization=optimize_structure,
                        generate_molecules=generate_molecules
                    )
                    
                    # Process design
                    integration = ProteinDesignIntegration()
                    result = integration.process_design_prompt(design_prompt)
                    
                    # Store result in session state
                    if "design_results" not in st.session_state:
                        st.session_state.design_results = []
                    st.session_state.design_results.append({
                        "prompt": prompt_text,
                        "result": result,
                        "timestamp": str(datetime.now())
                    })
                    
                    # Display results
                    display_design_result(result, prompt_text)
                    
                except Exception as e:
                    st.error(f"Error in protein design: {str(e)}")
                    st.exception(e)


def render_manual_design_tab():
    """Render manual design tab"""
    
    st.subheader("Manual Protein Design")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Input")
        
        # Sequence input
        sequence = st.text_area(
            "Protein Sequence:",
            placeholder="MKTAYIAKQRQISFVKSHFSRQLEERLGLIEVQAPILSRVGDGTQDNLSGAEKAVQVKVKALPDAQFEVVHSLAKWKRQTLGQHKS",
            height=150
        )
        
        # Structure file upload
        structure_file = st.file_uploader(
            "Upload Structure File (PDB):",
            type=["pdb"],
            help="Optional: Upload existing structure for optimization or redesign"
        )
        
        if structure_file:
            st.success(f"Uploaded: {structure_file.name}")
    
    with col2:
        st.subheader("Design Parameters")
        
        design_objective = st.selectbox(
            "Design Objective:",
            ["stability", "binding", "catalysis", "folding"]
        )
        
        predictor = st.selectbox(
            "Structure Predictor:",
            ["AlphaFold", "OmegaFold", "RoseTTAFold"]
        )
        
        optimize = st.checkbox("Optimize structure", value=True)
        generate_mols = st.checkbox("Generate molecules", value=False)
    
    if st.button("🔬 Analyze & Design", type="primary"):
        if sequence:
            prompt = f"Design a {design_objective} protein with sequence: {sequence}"
            
            with st.spinner("Processing..."):
                try:
                    result = design_protein_from_prompt(
                        prompt,
                        sequence=sequence,
                        use_alphafold=(predictor == "AlphaFold"),
                        use_omegafold=(predictor == "OmegaFold"),
                        use_rosettafold=(predictor == "RoseTTAFold"),
                        optimize=optimize,
                        generate_molecules=generate_mols
                    )
                    
                    display_design_result(result, prompt)
                    
                except Exception as e:
                    st.error(f"Error: {str(e)}")
        else:
            st.warning("Please provide a protein sequence")


def render_results_tab():
    """Render results tab"""
    
    st.subheader("Design Results")
    
    if "design_results" not in st.session_state or not st.session_state.design_results:
        st.info("No design results yet. Start designing proteins in the Prompt Design tab.")
        return
    
    # List all results
    for i, design_data in enumerate(reversed(st.session_state.design_results)):
        with st.expander(f"Design {len(st.session_state.design_results) - i}: {design_data['prompt'][:50]}..."):
            result = design_data["result"]
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**Sequence:**")
                st.code(result.sequence, language=None)
                st.write(f"**Length:** {len(result.sequence)} amino acids")
            
            with col2:
                st.write("**Design Metrics:**")
                for key, value in result.design_metrics.items():
                    st.write(f"- {key}: {value:.2f}" if isinstance(value, float) else f"- {key}: {value}")
            
            # Structure files
            if result.predicted_structure:
                st.write("**Predicted Structure:**")
                st.code(result.predicted_structure)
                if os.path.exists(result.predicted_structure):
                    st.download_button(
                        "Download PDB",
                        open(result.predicted_structure, 'rb').read(),
                        file_name="predicted_structure.pdb",
                        key=f"download_pred_{i}"
                    )
            
            if result.optimized_structure:
                st.write("**Optimized Structure:**")
                st.code(result.optimized_structure)
                if os.path.exists(result.optimized_structure):
                    st.download_button(
                        "Download Optimized PDB",
                        open(result.optimized_structure, 'rb').read(),
                        file_name="optimized_structure.pdb",
                        key=f"download_opt_{i}"
                    )
            
            # Generated molecules
            if result.generated_molecules:
                st.write(f"**Generated Molecules ({len(result.generated_molecules)}):**")
                mol_df = pd.DataFrame(result.generated_molecules)
                st.dataframe(mol_df)
            
            # Workflow log
            with st.expander("Workflow Log"):
                for log_entry in result.workflow_log:
                    st.text(log_entry)


def render_settings_tab():
    """Render settings tab"""
    
    st.subheader("Tool Configuration")
    
    st.write("Configure paths to protein design tools:")
    
    col1, col2 = st.columns(2)
    
    with col1:
        alphafold_path = st.text_input(
            "AlphaFold Path:",
            value=st.session_state.get("alphafold_path", ""),
            help="Path to AlphaFold installation or 'api' for ColabFold API"
        )
        
        omegafold_path = st.text_input(
            "OmegaFold Path:",
            value=st.session_state.get("omegafold_path", ""),
            help="Path to OmegaFold installation"
        )
    
    with col2:
        rosettafold_path = st.text_input(
            "RoseTTAFold Path:",
            value=st.session_state.get("rosettafold_path", ""),
            help="Path to RoseTTAFold installation"
        )
        
        mpnn_path = st.text_input(
            "ProteinMPNN Path:",
            value=st.session_state.get("mpnn_path", ""),
            help="Path to ProteinMPNN installation"
        )
    
    if st.button("💾 Save Settings"):
        st.session_state.alphafold_path = alphafold_path
        st.session_state.omegafold_path = omegafold_path
        st.session_state.rosettafold_path = rosettafold_path
        st.session_state.mpnn_path = mpnn_path
        st.success("Settings saved!")
    
    # Check tool availability
    st.subheader("Tool Availability")
    integration = ProteinDesignIntegration(
        alphafold_path=alphafold_path or None,
        omegafold_path=omegafold_path or None,
        rosettafold_path=rosettafold_path or None,
        mpnn_path=mpnn_path or None
    )
    
    for tool, available in integration.available_tools.items():
        status = "✅ Available" if available else "❌ Not Available"
        st.write(f"- **{tool}**: {status}")


def display_design_result(result: DesignWorkflowResult, prompt: str):
    """Display design result in Streamlit"""
    
    st.success("✅ Protein design completed!")
    
    # Main results
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Sequence Length", f"{len(result.sequence)} aa")
    
    with col2:
        st.metric("Fitness Score", f"{result.design_metrics.get('fitness_score', 0):.2f}")
    
    with col3:
        mol_count = len(result.generated_molecules) if result.generated_molecules else 0
        st.metric("Generated Molecules", mol_count)
    
    # Sequence display
    st.subheader("Designed Sequence")
    st.code(result.sequence, language=None)
    
    # Copy button
    st.button("📋 Copy Sequence", on_click=lambda: st.write(result.sequence))
    
    # Design metrics
    st.subheader("Design Metrics")
    metrics_df = pd.DataFrame([result.design_metrics])
    st.dataframe(metrics_df, use_container_width=True)
    
    # Structure visualization
    if result.predicted_structure or result.optimized_structure:
        st.subheader("Structure Files")
        
        structure_file = result.optimized_structure or result.predicted_structure
        
        if structure_file and os.path.exists(structure_file):
            # Display structure info
            st.info(f"Structure file: {structure_file}")
            
            # Download button
            with open(structure_file, 'rb') as f:
                st.download_button(
                    "📥 Download PDB Structure",
                    f.read(),
                    file_name="designed_protein.pdb",
                    mime="chemical/x-pdb"
                )
            
            # 3D visualization (if py3Dmol available)
            try:
                import py3Dmol
                with open(structure_file, 'r') as f:
                    pdb_data = f.read()
                
                view = py3Dmol.view(width=800, height=600)
                view.addModel(pdb_data, 'pdb')
                view.setStyle({'cartoon': {'color': 'spectrum'}})
                view.zoomTo()
                
                st.components.v1.html(view._make_html(), height=600)
            except:
                st.info("3D visualization requires py3Dmol. Install with: pip install py3dmol")
    
    # Generated molecules
    if result.generated_molecules:
        st.subheader(f"Generated Molecules ({len(result.generated_molecules)})")
        
        mol_df = pd.DataFrame(result.generated_molecules)
        st.dataframe(mol_df, use_container_width=True)
        
        # Display molecules
        if RDKIT_AVAILABLE:
            from rdkit import Chem
            from rdkit.Chem import Draw
            
            mols = [Chem.MolFromSmiles(mol['smiles']) for mol in result.generated_molecules[:10]]
            mols = [m for m in mols if m is not None]
            
            if mols:
                img = Draw.MolsToGridImage(mols, molsPerRow=5, subImgSize=(200, 200))
                st.image(img)
    
    # Workflow log
    with st.expander("📋 Workflow Log"):
        for log_entry in result.workflow_log:
            st.text(log_entry)


# Integration with main app
def add_protein_design_to_sidebar():
    """Add protein design option to sidebar"""
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 🧬 Protein Design")
    
    if st.sidebar.button("Open Protein Design Studio"):
        st.session_state.page = "protein_design"
        st.rerun()


# Import required modules
import os
import pandas as pd
from datetime import datetime

try:
    from rdkit import Chem
    RDKIT_AVAILABLE = True
except ImportError:
    RDKIT_AVAILABLE = False

# Fix missing import
try:
    import py3Dmol
    PY3DMOL_AVAILABLE = True
except ImportError:
    PY3DMOL_AVAILABLE = False
