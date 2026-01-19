# enhanced_prompt_optimization.py - Advanced Prompt Processing and Workflow Generation

"""
Enhanced Prompt Optimization System
- Context-aware natural language processing
- Intelligent workflow generation
- Template-based code generation
- Workflow optimization and validation
"""

import json
import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger(__name__)

try:
    import ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    logger.warning("Ollama not available")


class PromptDomain(Enum):
    """Prompt domain types"""
    CHEMINFORMATICS = "cheminformatics"
    BIOINFORMATICS = "bioinformatics"
    GROMACS = "gromacs"
    PROTEIN_DESIGN = "protein_design"
    ANALYSIS = "analysis"
    VISUALIZATION = "visualization"


class WorkflowComplexity(Enum):
    """Workflow complexity levels"""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    ADVANCED = "advanced"


@dataclass
class PromptIntent:
    """Structured prompt intent"""
    domain: PromptDomain
    primary_action: str
    secondary_actions: List[str] = field(default_factory=list)
    parameters: Dict[str, Any] = field(default_factory=dict)
    context: Dict[str, Any] = field(default_factory=dict)
    complexity: WorkflowComplexity = WorkflowComplexity.SIMPLE


@dataclass
class WorkflowTemplate:
    """Workflow template definition"""
    name: str
    description: str
    domain: PromptDomain
    complexity: WorkflowComplexity
    steps: List[Dict[str, Any]]
    parameters: Dict[str, Any] = field(default_factory=dict)
    validation_rules: List[Dict] = field(default_factory=list)


class AdvancedPromptProcessor:
    """Enhanced prompt processing with context awareness"""
    
    def __init__(self):
        self.context_memory = {}
        self.templates = {}
        self.workflow_history = []
        self._load_templates()
    
    def _load_templates(self):
        """Load workflow templates"""
        self.templates = {
            "drug_discovery": WorkflowTemplate(
                name="drug_discovery",
                description="Complete drug discovery pipeline",
                domain=PromptDomain.CHEMINFORMATICS,
                complexity=WorkflowComplexity.COMPLEX,
                steps=[
                    {"action": "load_molecule", "parameters": {}},
                    {"action": "generate_analogs", "parameters": {"count": 20}},
                    {"action": "calculate_descriptors", "parameters": {}},
                    {"action": "filter_molecules", "parameters": {}},
                    {"action": "visualize", "parameters": {"mode": ["2D", "3D"]}}
                ]
            ),
            "protein_analysis": WorkflowTemplate(
                name="protein_analysis",
                description="Protein structure analysis",
                domain=PromptDomain.BIOINFORMATICS,
                complexity=WorkflowComplexity.MODERATE,
                steps=[
                    {"action": "load_protein", "parameters": {}},
                    {"action": "analyze_structure", "parameters": {}},
                    {"action": "visualize_protein", "parameters": {}}
                ]
            ),
            "md_simulation": WorkflowTemplate(
                name="md_simulation",
                description="Molecular dynamics simulation",
                domain=PromptDomain.GROMACS,
                complexity=WorkflowComplexity.ADVANCED,
                steps=[
                    {"action": "setup_system", "parameters": {}},
                    {"action": "minimization", "parameters": {}},
                    {"action": "equilibration", "parameters": {}},
                    {"action": "production_md", "parameters": {}},
                    {"action": "analyze_results", "parameters": {}}
                ]
            )
        }
    
    def process_prompt(self, prompt: str, context: Dict = {}) -> PromptIntent:
        """Process natural language prompt with context awareness"""
        try:
            # Extract domain
            domain = self._extract_domain(prompt, context)
            
            # Extract primary action
            primary_action = self._extract_primary_action(prompt, domain)
            
            # Extract secondary actions
            secondary_actions = self._extract_secondary_actions(prompt, domain)
            
            # Extract parameters
            parameters = self._extract_parameters(prompt, domain, primary_action)
            
            # Determine complexity
            complexity = self._determine_complexity(prompt, secondary_actions)
            
            intent = PromptIntent(
                domain=domain,
                primary_action=primary_action,
                secondary_actions=secondary_actions,
                parameters=parameters,
                context=context,
                complexity=complexity
            )
            
            # Store in history
            self.workflow_history.append({
                "timestamp": datetime.now().isoformat(),
                "prompt": prompt,
                "intent": intent
            })
            
            return intent
        
        except Exception as e:
            logger.error(f"Error processing prompt: {e}")
            # Return default intent
            return PromptIntent(
                domain=PromptDomain.CHEMINFORMATICS,
                primary_action="load_molecule",
                parameters={"molecule_name": "aspirin"}
            )
    
    def _extract_domain(self, prompt: str, context: Dict) -> PromptDomain:
        """Extract domain from prompt"""
        prompt_lower = prompt.lower()
        
        # Check context first
        if "domain" in context:
            try:
                return PromptDomain(context["domain"])
            except:
                pass
        
        # Keyword-based detection
        if any(kw in prompt_lower for kw in ["protein", "pdb", "structure", "amino", "sequence"]):
            return PromptDomain.BIOINFORMATICS
        elif any(kw in prompt_lower for kw in ["gromacs", "md", "simulation", "trajectory", "force field"]):
            return PromptDomain.GROMACS
        elif any(kw in prompt_lower for kw in ["design", "engineer", "mutate", "optimize"]):
            return PromptDomain.PROTEIN_DESIGN
        elif any(kw in prompt_lower for kw in ["analyze", "calculate", "compute"]):
            return PromptDomain.ANALYSIS
        elif any(kw in prompt_lower for kw in ["visualize", "display", "show", "plot"]):
            return PromptDomain.VISUALIZATION
        else:
            return PromptDomain.CHEMINFORMATICS
    
    def _extract_primary_action(self, prompt: str, domain: PromptDomain) -> str:
        """Extract primary action from prompt"""
        prompt_lower = prompt.lower()
        
        # Domain-specific action mapping
        action_keywords = {
            PromptDomain.CHEMINFORMATICS: {
                "load": "load_molecule",
                "generate": "generate_analogs",
                "calculate": "calculate_descriptors",
                "filter": "filter_molecules",
                "visualize": "visualize",
                "search": "similarity_search"
            },
            PromptDomain.BIOINFORMATICS: {
                "load": "load_protein",
                "analyze": "analyze_protein",
                "visualize": "visualize_protein",
                "find": "find_active_site"
            },
            PromptDomain.GROMACS: {
                "setup": "setup_system",
                "minimize": "minimization",
                "equilibrate": "equilibration",
                "run": "production_md",
                "analyze": "analyze_results"
            }
        }
        
        actions = action_keywords.get(domain, {})
        for keyword, action in actions.items():
            if keyword in prompt_lower:
                return action
        
        # Default actions
        defaults = {
            PromptDomain.CHEMINFORMATICS: "load_molecule",
            PromptDomain.BIOINFORMATICS: "load_protein",
            PromptDomain.GROMACS: "setup_system"
        }
        
        return defaults.get(domain, "load_molecule")
    
    def _extract_secondary_actions(self, prompt: str, domain: PromptDomain) -> List[str]:
        """Extract secondary actions from prompt"""
        actions = []
        prompt_lower = prompt.lower()
        
        # Common secondary actions
        if "and" in prompt_lower or "then" in prompt_lower:
            # Split on conjunctions
            parts = re.split(r'\s+(and|then)\s+', prompt_lower)
            for part in parts[1:]:  # Skip first part (primary action)
                if part not in ["and", "then"]:
                    action = self._extract_primary_action(part, domain)
                    if action:
                        actions.append(action)
        
        return actions
    
    def _extract_parameters(self, prompt: str, domain: PromptDomain, action: str) -> Dict[str, Any]:
        """Extract parameters from prompt"""
        parameters = {}
        prompt_lower = prompt.lower()
        
        # Extract molecule/protein names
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
        
        # Extract visualization modes
        if "2d" in prompt_lower:
            parameters["visualization_mode"] = "2D"
        elif "3d" in prompt_lower:
            parameters["visualization_mode"] = "3D"
        elif "both" in prompt_lower or "2d" in prompt_lower and "3d" in prompt_lower:
            parameters["visualization_mode"] = ["2D", "3D"]
        
        return parameters
    
    def _determine_complexity(self, prompt: str, secondary_actions: List[str]) -> WorkflowComplexity:
        """Determine workflow complexity"""
        if len(secondary_actions) >= 3:
            return WorkflowComplexity.ADVANCED
        elif len(secondary_actions) >= 2:
            return WorkflowComplexity.COMPLEX
        elif len(secondary_actions) >= 1:
            return WorkflowComplexity.MODERATE
        else:
            return WorkflowComplexity.SIMPLE
    
    def generate_workflow(self, intent: PromptIntent) -> Dict[str, Any]:
        """Generate optimized workflow from intent"""
        try:
            # Check for matching template
            template = self._find_matching_template(intent)
            
            if template:
                workflow = self._customize_template(template, intent)
            else:
                workflow = self._generate_from_scratch(intent)
            
            # Optimize workflow
            workflow = self._optimize_workflow(workflow, intent)
            
            # Validate workflow
            validation_result = self._validate_workflow(workflow)
            
            if not validation_result["valid"]:
                logger.warning(f"Workflow validation issues: {validation_result['errors']}")
            
            return {
                "workflow": workflow,
                "validation": validation_result,
                "complexity": intent.complexity.value
            }
        
        except Exception as e:
            logger.error(f"Error generating workflow: {e}")
            return {"error": str(e)}
    
    def _find_matching_template(self, intent: PromptIntent) -> Optional[WorkflowTemplate]:
        """Find matching workflow template"""
        for template in self.templates.values():
            if template.domain == intent.domain:
                if template.complexity == intent.complexity or \
                   (intent.complexity == WorkflowComplexity.SIMPLE and template.complexity == WorkflowComplexity.MODERATE):
                    return template
        return None
    
    def _customize_template(self, template: WorkflowTemplate, intent: PromptIntent) -> Dict[str, Any]:
        """Customize template with intent parameters"""
        workflow = {
            "name": template.name,
            "description": template.description,
            "steps": []
        }
        
        # Customize steps
        for step in template.steps:
            customized_step = step.copy()
            
            # Merge parameters
            if "parameters" in customized_step:
                customized_step["parameters"].update(intent.parameters)
            else:
                customized_step["parameters"] = intent.parameters.copy()
            
            workflow["steps"].append(customized_step)
        
        return workflow
    
    def _generate_from_scratch(self, intent: PromptIntent) -> Dict[str, Any]:
        """Generate workflow from scratch"""
        workflow = {
            "name": f"workflow_{datetime.now().timestamp()}",
            "description": f"Generated workflow for {intent.primary_action}",
            "steps": []
        }
        
        # Add primary action
        workflow["steps"].append({
            "action": intent.primary_action,
            "parameters": intent.parameters
        })
        
        # Add secondary actions
        for action in intent.secondary_actions:
            workflow["steps"].append({
                "action": action,
                "parameters": {}
            })
        
        return workflow
    
    def _optimize_workflow(self, workflow: Dict[str, Any], intent: PromptIntent) -> Dict[str, Any]:
        """Optimize workflow parameters"""
        # Add optimization logic here
        # For now, just return workflow as-is
        return workflow
    
    def _validate_workflow(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """Validate generated workflow"""
        errors = []
        warnings = []
        
        # Check for required steps
        if not workflow.get("steps"):
            errors.append("Workflow has no steps")
        
        # Validate each step
        for i, step in enumerate(workflow.get("steps", [])):
            if "action" not in step:
                errors.append(f"Step {i+1} missing action")
            
            # Check for required parameters
            action = step.get("action", "")
            if action == "generate_analogs" and "count" not in step.get("parameters", {}):
                warnings.append(f"Step {i+1}: generate_analogs should specify count")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    def learn_from_feedback(self, workflow: Dict, success: bool, feedback: str) -> None:
        """Learn from user feedback"""
        # Store feedback for future improvements
        self.context_memory["feedback"] = {
            "timestamp": datetime.now().isoformat(),
            "workflow": workflow,
            "success": success,
            "feedback": feedback
        }
        logger.info(f"Stored feedback: success={success}")


class WorkflowTemplateManager:
    """Manager for workflow templates"""
    
    def __init__(self):
        self.templates: Dict[str, WorkflowTemplate] = {}
        self._load_default_templates()
    
    def _load_default_templates(self):
        """Load default workflow templates"""
        # Templates are loaded in AdvancedPromptProcessor
        pass
    
    def get_relevant_templates(self, task_description: str) -> List[WorkflowTemplate]:
        """Find relevant templates for task"""
        relevant = []
        task_lower = task_description.lower()
        
        for template in self.templates.values():
            if template.name in task_lower or template.description.lower() in task_lower:
                relevant.append(template)
        
        return relevant
    
    def customize_template(self, template_name: str, parameters: Dict) -> Dict[str, Any]:
        """Customize template with parameters"""
        template = self.templates.get(template_name)
        if not template:
            return {"error": f"Template not found: {template_name}"}
        
        workflow = {
            "name": template.name,
            "description": template.description,
            "steps": []
        }
        
        for step in template.steps:
            customized_step = step.copy()
            customized_step["parameters"].update(parameters)
            workflow["steps"].append(customized_step)
        
        return workflow


# Utility functions
def create_prompt_processor() -> AdvancedPromptProcessor:
    """Create prompt processor instance"""
    return AdvancedPromptProcessor()


def process_user_prompt(prompt: str, context: Dict = {}) -> Dict[str, Any]:
    """Process user prompt and generate workflow"""
    processor = AdvancedPromptProcessor()
    intent = processor.process_prompt(prompt, context)
    workflow = processor.generate_workflow(intent)
    
    return {
        "intent": {
            "domain": intent.domain.value,
            "primary_action": intent.primary_action,
            "complexity": intent.complexity.value
        },
        "workflow": workflow
    }
