# enhanced_visualization.py - Advanced 2D/3D Molecular Visualization

"""
Enhanced Visualization System for Molecular 2D/3D Display
- Interactive 2D molecular editors
- Advanced 3D trajectory visualization
- Real-time analysis dashboards
- High-quality export capabilities
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import base64
import io
import json
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

try:
    from rdkit import Chem
    from rdkit.Chem import Draw, AllChem, Descriptors, rdMolDescriptors
    from rdkit.Chem.Draw import rdMolDraw2D, rdDepictor
    from rdkit.Chem import PandasTools
    RDKIT_AVAILABLE = True
except ImportError:
    RDKIT_AVAILABLE = False
    logger.warning("RDKit not available")

try:
    import py3Dmol
    PY3DMOL_AVAILABLE = True
except ImportError:
    PY3DMOL_AVAILABLE = False
    logger.warning("py3Dmol not available")

try:
    import plotly.graph_objects as go
    import plotly.express as px
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    logger.warning("Plotly not available")


class Advanced2DVisualizer:
    """Enhanced 2D molecular visualization with interactive features"""
    
    def __init__(self):
        self.drawer_options = {
            "width": 400,
            "height": 400,
            "bondLineWidth": 2,
            "highlightAtomColors": {},
            "highlightBondColors": {}
        }
    
    def create_interactive_display(self, mol, options: Dict = {}) -> Tuple[Optional[bytes], str]:
        """Create interactive 2D molecular display with highlighting"""
        if not RDKIT_AVAILABLE or mol is None:
            return None, "RDKit not available or molecule is None"
        
        try:
            # Update drawer options
            width = options.get("width", 400)
            height = options.get("height", 400)
            
            # Generate 2D coordinates
            rdDepictor.Compute2DCoords(mol)
            
            # Create drawer
            drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
            drawer.SetDrawOptions(self._get_draw_options(options))
            
            # Highlight substructures if specified
            highlight_atoms = options.get("highlight_atoms", [])
            highlight_bonds = options.get("highlight_bonds", [])
            
            if highlight_atoms or highlight_bonds:
                drawer.DrawMolecule(mol, highlightAtoms=highlight_atoms, highlightBonds=highlight_bonds)
            else:
                drawer.DrawMolecule(mol)
            
            drawer.FinishDrawing()
            
            # Get image
            img_bytes = drawer.GetDrawingText()
            return img_bytes, "Generated interactive 2D visualization"
        
        except Exception as e:
            logger.error(f"Error creating 2D display: {e}")
            return None, f"Error: {str(e)}"
    
    def highlight_substructures(self, mol, patterns: List[str], colors: List[str] = None) -> Tuple[Optional[bytes], str]:
        """Highlight substructures with colors"""
        if not RDKIT_AVAILABLE or mol is None:
            return None, "RDKit not available or molecule is None"
        
        try:
            if colors is None:
                colors = ["red", "blue", "green", "yellow", "orange", "purple"]
            
            highlight_atoms = set()
            highlight_bonds = set()
            atom_colors = {}
            bond_colors = {}
            
            for i, pattern in enumerate(patterns):
                pattern_mol = Chem.MolFromSmarts(pattern)
                if pattern_mol:
                    matches = mol.GetSubstructMatches(pattern_mol)
                    color = colors[i % len(colors)]
                    
                    for match in matches:
                        for atom_idx in match:
                            highlight_atoms.add(atom_idx)
                            atom_colors[atom_idx] = color
                        
                        # Highlight bonds
                        for bond in mol.GetBonds():
                            if bond.GetBeginAtomIdx() in match and bond.GetEndAtomIdx() in match:
                                highlight_bonds.add(bond.GetIdx())
                                bond_colors[bond.GetIdx()] = color
            
            options = {
                "highlight_atoms": list(highlight_atoms),
                "highlight_bonds": list(highlight_bonds),
                "atom_colors": atom_colors,
                "bond_colors": bond_colors
            }
            
            return self.create_interactive_display(mol, options)
        
        except Exception as e:
            logger.error(f"Error highlighting substructures: {e}")
            return None, f"Error: {str(e)}"
    
    def map_properties(self, mol, properties: Dict[str, float], property_type: str = "atoms") -> Tuple[Optional[bytes], str]:
        """Map molecular properties to visual elements"""
        if not RDKIT_AVAILABLE or mol is None:
            return None, "RDKit not available or molecule is None"
        
        try:
            # Normalize properties to 0-1 range
            prop_values = list(properties.values())
            min_val = min(prop_values)
            max_val = max(prop_values)
            range_val = max_val - min_val if max_val != min_val else 1.0
            
            # Color mapping (blue to red)
            colors = {}
            for key, value in properties.items():
                normalized = (value - min_val) / range_val
                # Blue (low) to Red (high)
                r = int(255 * normalized)
                b = int(255 * (1 - normalized))
                colors[key] = f"#{r:02x}00{b:02x}"
            
            if property_type == "atoms":
                highlight_atoms = list(properties.keys())
                options = {
                    "highlight_atoms": highlight_atoms,
                    "atom_colors": colors
                }
            else:
                highlight_bonds = list(properties.keys())
                options = {
                    "highlight_bonds": highlight_bonds,
                    "bond_colors": colors
                }
            
            return self.create_interactive_display(mol, options)
        
        except Exception as e:
            logger.error(f"Error mapping properties: {e}")
            return None, f"Error: {str(e)}"
    
    def create_multi_conformer_display(self, conformers: List, labels: List[str] = None) -> Tuple[Optional[bytes], str]:
        """Display multiple conformers in a grid"""
        if not RDKIT_AVAILABLE or not conformers:
            return None, "RDKit not available or no conformers"
        
        try:
            if labels is None:
                labels = [f"Conf {i+1}" for i in range(len(conformers))]
            
            # Create grid of images
            n_cols = min(4, len(conformers))
            n_rows = (len(conformers) + n_cols - 1) // n_cols
            
            img = Draw.MolsToGridImage(
                conformers,
                molsPerRow=n_cols,
                subImgSize=(200, 200),
                legends=labels
            )
            
            # Convert to bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            
            return img_bytes.read(), f"Generated multi-conformer display ({len(conformers)} conformers)"
        
        except Exception as e:
            logger.error(f"Error creating multi-conformer display: {e}")
            return None, f"Error: {str(e)}"
    
    def export_high_quality(self, mol, format: str = "PNG", options: Dict = {}) -> Tuple[Optional[bytes], str]:
        """Export high-quality images (SVG, PDF, PNG)"""
        if not RDKIT_AVAILABLE or mol is None:
            return None, "RDKit not available or molecule is None"
        
        try:
            width = options.get("width", 800)
            height = options.get("height", 800)
            dpi = options.get("dpi", 300)
            
            rdDepictor.Compute2DCoords(mol)
            
            if format.upper() == "SVG":
                drawer = rdMolDraw2D.MolDraw2DSVG(width, height)
            elif format.upper() == "PNG":
                drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
            else:
                drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
            
            drawer.SetDrawOptions(self._get_draw_options(options))
            drawer.DrawMolecule(mol)
            drawer.FinishDrawing()
            
            img_bytes = drawer.GetDrawingText()
            return img_bytes, f"Exported {format} image"
        
        except Exception as e:
            logger.error(f"Error exporting image: {e}")
            return None, f"Error: {str(e)}"
    
    def _get_draw_options(self, options: Dict) -> rdMolDraw2D.MolDrawOptions:
        """Get drawer options"""
        draw_options = rdMolDraw2D.MolDrawOptions()
        draw_options.bondLineWidth = options.get("bond_line_width", 2)
        draw_options.highlightAtomColors = options.get("atom_colors", {})
        draw_options.highlightBondColors = options.get("bond_colors", {})
        return draw_options


class Advanced3DVisualizer:
    """Professional 3D molecular visualization with trajectory support"""
    
    def __init__(self):
        self.viewer = None
        self.trajectory_data = None
    
    def load_trajectory(self, trajectory_file: str, topology_file: str) -> bool:
        """Load MD trajectory for visualization"""
        # This would integrate with MDTraj or similar
        # For now, placeholder
        try:
            logger.info(f"Loading trajectory: {trajectory_file}")
            # Implementation would use MDTraj or similar
            return True
        except Exception as e:
            logger.error(f"Error loading trajectory: {e}")
            return False
    
    def create_trajectory_player(self, options: Dict = {}) -> str:
        """Create interactive trajectory player"""
        if not PY3DMOL_AVAILABLE:
            return "<p>py3Dmol not available</p>"
        
        try:
            width = options.get("width", 800)
            height = options.get("height", 600)
            
            view = py3Dmol.view(width=width, height=height)
            
            # Add trajectory frames
            if self.trajectory_data:
                for i, frame in enumerate(self.trajectory_data):
                    view.addModel(frame, 'pdb')
            
            # Set style
            style = options.get("style", "stick")
            view.setStyle({style: {}})
            
            # Add controls
            view.addControls()
            
            html = view._make_html()
            return html
        
        except Exception as e:
            logger.error(f"Error creating trajectory player: {e}")
            return f"<p>Error: {str(e)}</p>"
    
    def create_3d_visualization(self, mol, options: Dict = {}) -> str:
        """Create enhanced 3D visualization"""
        if not PY3DMOL_AVAILABLE or mol is None:
            return "<p>py3Dmol not available or molecule is None</p>"
        
        try:
            # Generate 3D coordinates
            if RDKIT_AVAILABLE:
                mol = Chem.AddHs(mol)
                AllChem.EmbedMolecule(mol, AllChem.ETKDG())
                AllChem.UFFOptimizeMolecule(mol)
                pdb_block = Chem.MolToPDBBlock(mol)
            else:
                return "<p>RDKit not available</p>"
            
            width = options.get("width", 600)
            height = options.get("height", 600)
            style = options.get("style", "stick")
            background = options.get("background", "white")
            
            view = py3Dmol.view(width=width, height=height)
            view.addModel(pdb_block, 'pdb')
            
            # Set style
            style_map = {
                "stick": {'stick': {}},
                "sphere": {'sphere': {'radius': 0.3}},
                "line": {'line': {}},
                "cartoon": {'cartoon': {}},
                "ball_and_stick": {'stick': {}, 'sphere': {'radius': 0.2}},
                "surface": {'cartoon': {}}
            }
            
            if style in style_map:
                view.setStyle(style_map[style])
            
            if style == "surface":
                view.addSurface(py3Dmol.VDW, {'opacity': 0.7})
            
            view.setBackgroundColor(background)
            view.zoomTo()
            
            return view._make_html()
        
        except Exception as e:
            logger.error(f"Error creating 3D visualization: {e}")
            return f"<p>Error: {str(e)}</p>"
    
    def add_analysis_visualizations(self, analysis_data: Dict) -> str:
        """Add analysis overlays (RMSD, RMSF, etc.)"""
        if not PLOTLY_AVAILABLE:
            return "<p>Plotly not available</p>"
        
        try:
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=("RMSD", "RMSF", "Energy", "Temperature"),
                specs=[[{"secondary_y": False}, {"secondary_y": False}],
                [[{"secondary_y": False}, {"secondary_y": False}]]
            )
            
            # RMSD plot
            if "rmsd" in analysis_data:
                rmsd_data = analysis_data["rmsd"]
                fig.add_trace(
                    go.Scatter(x=rmsd_data["time"], y=rmsd_data["values"], name="RMSD"),
                    row=1, col=1
                )
            
            # RMSF plot
            if "rmsf" in analysis_data:
                rmsf_data = analysis_data["rmsf"]
                fig.add_trace(
                    go.Scatter(x=rmsf_data["residue"], y=rmsf_data["values"], name="RMSF"),
                    row=1, col=2
                )
            
            # Energy plot
            if "energy" in analysis_data:
                energy_data = analysis_data["energy"]
                fig.add_trace(
                    go.Scatter(x=energy_data["time"], y=energy_data["potential"], name="Potential"),
                    row=2, col=1
                )
                fig.add_trace(
                    go.Scatter(x=energy_data["time"], y=energy_data["kinetic"], name="Kinetic"),
                    row=2, col=1
                )
            
            fig.update_layout(height=800, title_text="Simulation Analysis")
            return fig.to_html()
        
        except Exception as e:
            logger.error(f"Error creating analysis visualizations: {e}")
            return f"<p>Error: {str(e)}</p>"
    
    def add_measurement_tools(self, mol) -> str:
        """Add distance/angle measurement tools"""
        if not PY3DMOL_AVAILABLE:
            return "<p>py3Dmol not available</p>"
        
        # This would require custom JavaScript integration
        # Placeholder for now
        return "<p>Measurement tools (to be implemented with custom JS)</p>"


class AnalysisDashboard:
    """Real-time analysis dashboard with live plotting"""
    
    def __init__(self, simulation_id: str):
        self.simulation_id = simulation_id
        self.metrics = {}
        self.data_history = {}
    
    def create_energy_plot(self, energy_data: Dict) -> Optional[go.Figure]:
        """Create interactive energy time series"""
        if not PLOTLY_AVAILABLE:
            return None
        
        try:
            fig = go.Figure()
            
            time = energy_data.get("time", [])
            
            if "potential" in energy_data:
                fig.add_trace(go.Scatter(
                    x=time,
                    y=energy_data["potential"],
                    name="Potential Energy",
                    line=dict(color="blue")
                ))
            
            if "kinetic" in energy_data:
                fig.add_trace(go.Scatter(
                    x=time,
                    y=energy_data["kinetic"],
                    name="Kinetic Energy",
                    line=dict(color="red")
                ))
            
            if "total" in energy_data:
                fig.add_trace(go.Scatter(
                    x=time,
                    y=energy_data["total"],
                    name="Total Energy",
                    line=dict(color="green")
                ))
            
            fig.update_layout(
                title="Energy Analysis",
                xaxis_title="Time (ps)",
                yaxis_title="Energy (kJ/mol)",
                hovermode='x unified'
            )
            
            return fig
        
        except Exception as e:
            logger.error(f"Error creating energy plot: {e}")
            return None
    
    def create_rmsd_plot(self, rmsd_data: Dict) -> Optional[go.Figure]:
        """Create RMSD analysis plot"""
        if not PLOTLY_AVAILABLE:
            return None
        
        try:
            fig = go.Figure()
            
            time = rmsd_data.get("time", [])
            values = rmsd_data.get("values", [])
            
            fig.add_trace(go.Scatter(
                x=time,
                y=values,
                name="RMSD",
                line=dict(color="purple"),
                fill='tozeroy'
            ))
            
            fig.update_layout(
                title="RMSD Analysis",
                xaxis_title="Time (ps)",
                yaxis_title="RMSD (nm)",
                hovermode='x unified'
            )
            
            return fig
        
        except Exception as e:
            logger.error(f"Error creating RMSD plot: {e}")
            return None
    
    def create_thermodynamic_plot(self, thermo_data: Dict) -> Optional[go.Figure]:
        """Create temperature/pressure/density plots"""
        if not PLOTLY_AVAILABLE:
            return None
        
        try:
            fig = make_subplots(
                rows=3, cols=1,
                subplot_titles=("Temperature", "Pressure", "Density"),
                vertical_spacing=0.1
            )
            
            time = thermo_data.get("time", [])
            
            # Temperature
            if "temperature" in thermo_data:
                fig.add_trace(
                    go.Scatter(x=time, y=thermo_data["temperature"], name="Temperature"),
                    row=1, col=1
                )
            
            # Pressure
            if "pressure" in thermo_data:
                fig.add_trace(
                    go.Scatter(x=time, y=thermo_data["pressure"], name="Pressure"),
                    row=2, col=1
                )
            
            # Density
            if "density" in thermo_data:
                fig.add_trace(
                    go.Scatter(x=time, y=thermo_data["density"], name="Density"),
                    row=3, col=1
                )
            
            fig.update_layout(height=900, title_text="Thermodynamic Properties")
            fig.update_xaxes(title_text="Time (ps)", row=3, col=1)
            fig.update_yaxes(title_text="Temperature (K)", row=1, col=1)
            fig.update_yaxes(title_text="Pressure (bar)", row=2, col=1)
            fig.update_yaxes(title_text="Density (kg/m³)", row=3, col=1)
            
            return fig
        
        except Exception as e:
            logger.error(f"Error creating thermodynamic plot: {e}")
            return None
    
    def create_convergence_analysis(self, data: Dict) -> Dict:
        """Analyze simulation convergence"""
        try:
            analysis = {
                "converged": False,
                "convergence_time": None,
                "final_value": None,
                "mean": None,
                "std": None
            }
            
            values = data.get("values", [])
            if not values:
                return analysis
            
            # Calculate statistics
            analysis["mean"] = np.mean(values[-100:])  # Last 100 points
            analysis["std"] = np.std(values[-100:])
            analysis["final_value"] = values[-1]
            
            # Simple convergence check (std < threshold)
            threshold = data.get("threshold", 0.1)
            if analysis["std"] < threshold:
                analysis["converged"] = True
                # Find convergence point
                for i in range(len(values) - 100, len(values)):
                    window = values[i-50:i] if i >= 50 else values[:i]
                    if np.std(window) < threshold:
                        analysis["convergence_time"] = data.get("time", [])[i] if "time" in data else i
                        break
            
            return analysis
        
        except Exception as e:
            logger.error(f"Error in convergence analysis: {e}")
            return {"error": str(e)}


# Utility functions
def create_2d_visualizer() -> Advanced2DVisualizer:
    """Create 2D visualizer instance"""
    return Advanced2DVisualizer()


def create_3d_visualizer() -> Advanced3DVisualizer:
    """Create 3D visualizer instance"""
    return Advanced3DVisualizer()


def create_analysis_dashboard(simulation_id: str) -> AnalysisDashboard:
    """Create analysis dashboard instance"""
    return AnalysisDashboard(simulation_id)
