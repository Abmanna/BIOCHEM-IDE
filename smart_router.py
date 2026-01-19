# smart_router.py - Intelligent Prompt Router for Hybrid System
"""
Smart Router for AdvanceCADD Platform
Routes prompts between rule-based and LangChain systems based on complexity.
"""

import re
import logging
from typing import Dict, Any, Tuple, Optional, Callable
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class RouterDecision(Enum):
    """Routing decisions"""
    RULE_BASED = "rule_based"       # Fast, deterministic processing
    LANGCHAIN = "langchain"         # AI-powered processing
    CLARIFICATION = "clarification"  # Needs user input
    CACHED = "cached"               # Use cached result


@dataclass
class RoutingResult:
    """Result of routing decision"""
    decision: RouterDecision
    confidence: float
    reason: str
    estimated_latency_ms: int
    fallback: Optional[RouterDecision] = None


class SmartPromptRouter:
    """
    Routes prompts to appropriate handler based on complexity analysis.
    
    The hybrid approach ensures:
    - Simple prompts (80%): Fast rule-based processing (~10ms)
    - Complex prompts (15%): LangChain agent reasoning (~500ms-3s)
    - Ambiguous prompts (5%): Clarification requests
    """
    
    # Patterns for immediate rule-based routing
    RULE_BASED_PATTERNS = [
        # Single-word actions with targets
        (r"^(load|show|display|get)\s+(\w+)$", "single_action"),
        # Simple visualizations
        (r"^visualize\s+(\w+)\s*(2d|3d)?$", "visualization"),
        # Basic calculations
        (r"^calculate\s+(descriptors?|properties?|weight|logp)(\s+for\s+\w+)?$", "calculation"),
        # Simple lookups
        (r"^(find|search)\s+(\w+)$", "search"),
        # Clear commands
        (r"^(help|clear|reset|exit|quit)$", "command"),
    ]
    
    # Patterns requiring LangChain
    LANGCHAIN_PATTERNS = [
        # Multi-step workflows
        (r"\b(and\s+then|then\s+and|first.*then|after.*do)\b", "multi_step"),
        # Complex design tasks
        (r"design\s+(\w+\s+)+for\s+\w+", "design_task"),
        # Optimization requests
        (r"optimize\s+(\w+\s+)+for\s+(stability|binding|activity)", "optimization"),
        # Comparative analysis
        (r"compare\s+(\w+)\s+(with|to|and|versus)\s+(\w+)", "comparison"),
        # Complex simulations
        (r"run\s+(\d+\s*ns|\d+\s*ps)?\s*simulation", "simulation"),
        # Cross-domain requests
        (r"(protein|molecule).*and.*(simulation|dock|bind)", "cross_domain"),
        # Specific quantities with context
        (r"\d{2,}\s*(residues?|amino\s*acids?|analogs?|compounds?)", "quantity_task"),
    ]
    
    # Patterns needing clarification
    CLARIFICATION_PATTERNS = [
        (r"^(help|what\s+can|how\s+do|can\s+you)\b", "help_request"),
        (r"^i\s+(want|need|would\s+like)\b", "vague_request"),
        (r"\bsomething\s+(for|like|similar)\b", "undefined_target"),
        (r"\?$", "question"),
        (r"^(please|could\s+you)\s+help", "assistance_request"),
    ]
    
    def __init__(self, 
                 langchain_available: bool = True,
                 prefer_speed: bool = True,
                 cache_enabled: bool = True):
        """
        Initialize router.
        
        Args:
            langchain_available: Whether LangChain is available
            prefer_speed: Prefer faster rule-based when ambiguous
            cache_enabled: Use result caching
        """
        self.langchain_available = langchain_available
        self.prefer_speed = prefer_speed
        self.cache_enabled = cache_enabled
        self._cache: Dict[str, Any] = {}
        
    def route(self, prompt: str, context: Dict = None) -> RoutingResult:
        """
        Determine routing for a prompt.
        
        Args:
            prompt: User prompt
            context: Optional context from previous interactions
            
        Returns:
            RoutingResult with decision and metadata
        """
        context = context or {}
        prompt_lower = prompt.lower().strip()
        prompt_hash = hash(prompt_lower)
        
        # Check cache first
        if self.cache_enabled and prompt_hash in self._cache:
            cached_result = self._cache[prompt_hash]
            return RoutingResult(
                decision=RouterDecision.CACHED,
                confidence=1.0,
                reason="Cached result available",
                estimated_latency_ms=5,
                fallback=cached_result.decision
            )
        
        # Check for clarification patterns first
        for pattern, reason in self.CLARIFICATION_PATTERNS:
            if re.search(pattern, prompt_lower):
                return RoutingResult(
                    decision=RouterDecision.CLARIFICATION,
                    confidence=0.85,
                    reason=f"Needs clarification: {reason}",
                    estimated_latency_ms=10,
                    fallback=RouterDecision.RULE_BASED
                )
        
        # Check for explicit rule-based patterns
        for pattern, reason in self.RULE_BASED_PATTERNS:
            if re.match(pattern, prompt_lower):
                return RoutingResult(
                    decision=RouterDecision.RULE_BASED,
                    confidence=0.95,
                    reason=f"Simple pattern: {reason}",
                    estimated_latency_ms=10
                )
        
        # Check for LangChain patterns
        if self.langchain_available:
            for pattern, reason in self.LANGCHAIN_PATTERNS:
                if re.search(pattern, prompt_lower):
                    return RoutingResult(
                        decision=RouterDecision.LANGCHAIN,
                        confidence=0.85,
                        reason=f"Complex pattern: {reason}",
                        estimated_latency_ms=1500,
                        fallback=RouterDecision.RULE_BASED
                    )
        
        # Heuristic-based routing
        return self._heuristic_route(prompt, context)
    
    def _heuristic_route(self, prompt: str, context: Dict) -> RoutingResult:
        """Apply heuristic routing for unmatched prompts"""
        word_count = len(prompt.split())
        
        # Very short prompts -> rule-based
        if word_count <= 4:
            return RoutingResult(
                decision=RouterDecision.RULE_BASED,
                confidence=0.7,
                reason="Short prompt, likely simple",
                estimated_latency_ms=15
            )
        
        # Count action keywords
        action_keywords = [
            "load", "generate", "calculate", "filter", "visualize",
            "run", "analyze", "design", "optimize", "compare",
            "predict", "search", "find", "show", "display"
        ]
        prompt_lower = prompt.lower()
        action_count = sum(1 for kw in action_keywords if kw in prompt_lower)
        
        # Multiple actions -> LangChain if available
        if action_count >= 2 and self.langchain_available:
            return RoutingResult(
                decision=RouterDecision.LANGCHAIN,
                confidence=0.75,
                reason=f"Multiple actions detected ({action_count})",
                estimated_latency_ms=2000,
                fallback=RouterDecision.RULE_BASED
            )
        
        # Long prompts with single action -> LangChain for better understanding
        if word_count > 15 and self.langchain_available and not self.prefer_speed:
            return RoutingResult(
                decision=RouterDecision.LANGCHAIN,
                confidence=0.65,
                reason="Long prompt, may need semantic understanding",
                estimated_latency_ms=1500,
                fallback=RouterDecision.RULE_BASED
            )
        
        # Default: rule-based (fast)
        return RoutingResult(
            decision=RouterDecision.RULE_BASED,
            confidence=0.6,
            reason="Default to fast processing",
            estimated_latency_ms=20
        )
    
    def cache_result(self, prompt: str, result: RoutingResult):
        """Cache routing result for prompt"""
        if self.cache_enabled:
            prompt_hash = hash(prompt.lower().strip())
            self._cache[prompt_hash] = result
    
    def clear_cache(self):
        """Clear routing cache"""
        self._cache.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get routing statistics"""
        return {
            "cache_size": len(self._cache),
            "langchain_available": self.langchain_available,
            "prefer_speed": self.prefer_speed,
        }


class HybridPromptProcessor:
    """
    Hybrid processor that combines rule-based and LangChain processing.
    """
    
    def __init__(self, 
                 rule_based_handler: Callable = None,
                 langchain_handler: Callable = None):
        """
        Initialize hybrid processor.
        
        Args:
            rule_based_handler: Function for rule-based processing
            langchain_handler: Function for LangChain processing
        """
        # Try to import handlers
        self._import_handlers()
        
        self.rule_based_handler = rule_based_handler or self._default_rule_handler
        self.langchain_handler = langchain_handler or self._default_langchain_handler
        
        # Check LangChain availability
        try:
            from langchain_integration import LANGCHAIN_AVAILABLE, OLLAMA_AVAILABLE
            langchain_available = LANGCHAIN_AVAILABLE and OLLAMA_AVAILABLE
        except ImportError:
            langchain_available = False
        
        self.router = SmartPromptRouter(langchain_available=langchain_available)
        
    def _import_handlers(self):
        """Import handler modules"""
        try:
            # Import the unified prompt system for rule-based
            from unified_prompt_system import process_drug_design_prompt
            self._unified_process = process_drug_design_prompt
        except ImportError:
            self._unified_process = None
        
        try:
            # Import LangChain integration
            from langchain_integration import LangChainIntegration
            self._langchain = LangChainIntegration()
        except ImportError:
            self._langchain = None
    
    def process(self, prompt: str, context: Dict = None) -> Dict[str, Any]:
        """
        Process prompt with hybrid routing.
        
        Args:
            prompt: User prompt
            context: Optional context
            
        Returns:
            Dictionary with response, code, routing info
        """
        context = context or {}
        
        # Get routing decision
        routing = self.router.route(prompt, context)
        
        result = {
            "prompt": prompt,
            "routing": {
                "decision": routing.decision.value,
                "confidence": routing.confidence,
                "reason": routing.reason,
                "estimated_latency": routing.estimated_latency_ms,
            },
            "response": None,
            "code": None,
            "error": None,
        }
        
        try:
            if routing.decision == RouterDecision.CLARIFICATION:
                result["response"] = self._generate_clarification(prompt)
                result["needs_clarification"] = True
                
            elif routing.decision == RouterDecision.CACHED:
                # Use fallback for cached decision type
                if routing.fallback == RouterDecision.LANGCHAIN:
                    result = self._process_langchain(prompt, context, result)
                else:
                    result = self._process_rule_based(prompt, context, result)
                    
            elif routing.decision == RouterDecision.LANGCHAIN:
                result = self._process_langchain(prompt, context, result)
                
            else:  # RULE_BASED
                result = self._process_rule_based(prompt, context, result)
                
        except Exception as e:
            logger.error(f"Processing error: {e}")
            result["error"] = str(e)
            
            # Try fallback
            if routing.fallback and routing.fallback != routing.decision:
                result["used_fallback"] = True
                if routing.fallback == RouterDecision.RULE_BASED:
                    result = self._process_rule_based(prompt, context, result)
        
        return result
    
    def _process_rule_based(self, prompt: str, context: Dict, 
                           result: Dict) -> Dict[str, Any]:
        """Process with rule-based system"""
        result["method"] = "rule_based"
        
        if self._unified_process:
            code, metadata = self._unified_process(prompt, context)
            result["response"] = f"Generated code for: {prompt}"
            result["code"] = code
            result["metadata"] = metadata
        else:
            result["response"], result["code"] = self.rule_based_handler(prompt)
        
        return result
    
    def _process_langchain(self, prompt: str, context: Dict,
                          result: Dict) -> Dict[str, Any]:
        """Process with LangChain"""
        result["method"] = "langchain"
        
        if self._langchain and self._langchain.is_available():
            lc_result = self._langchain.process(prompt, context)
            result["response"] = lc_result.get("response")
            result["code"] = lc_result.get("code")
            result["langchain_metadata"] = {
                "complexity": lc_result.get("complexity"),
                "confidence": lc_result.get("confidence"),
            }
        else:
            # Fallback to rule-based
            result["used_fallback"] = True
            result = self._process_rule_based(prompt, context, result)
        
        return result
    
    def _generate_clarification(self, prompt: str) -> str:
        """Generate clarification message"""
        prompt_lower = prompt.lower()
        
        if "help" in prompt_lower:
            return """I can help you with various drug design tasks:

**Molecule Operations:**
- Load molecules: `load aspirin`
- Generate analogs: `generate 10 analogs of caffeine`
- Calculate properties: `calculate descriptors for ibuprofen`

**Protein Design:**
- Design proteins: `design a stable 100-residue protein`
- Predict structures: `predict structure for sequence MKFL...`

**Simulations:**
- Setup MD: `setup MD simulation for protein.pdb`
- Run analysis: `analyze trajectory from simulation.xtc`

What would you like to do?"""
        
        elif "?" in prompt:
            return """I'd be happy to help! Could you rephrase as a command?

Instead of asking questions, try direct commands like:
- "load aspirin" instead of "how do I load aspirin?"
- "generate 10 analogs" instead of "can you generate analogs?"

What task would you like me to perform?"""
        
        else:
            return """I'm not sure I understand. Could you be more specific?

Examples of clear commands:
- "load aspirin molecule"
- "generate 20 analogs of caffeine"  
- "design a stable 150-residue protein binder"
- "run 100ns MD simulation with AMBER force field"

Please try again with a specific task."""
    
    def _default_rule_handler(self, prompt: str) -> Tuple[str, str]:
        """Default rule-based handler"""
        return f"Processing: {prompt}", f"# Process: {prompt}\n# Code placeholder"
    
    def _default_langchain_handler(self, prompt: str) -> Tuple[str, str]:
        """Default LangChain handler"""
        return f"AI Processing: {prompt}", f"# AI Generated for: {prompt}"


# ============================================================================
# Convenience Functions
# ============================================================================

def create_hybrid_processor() -> HybridPromptProcessor:
    """Create hybrid processor instance"""
    return HybridPromptProcessor()


def route_prompt(prompt: str) -> RoutingResult:
    """Quick routing check for a prompt"""
    router = SmartPromptRouter()
    return router.route(prompt)


def process_prompt(prompt: str, context: Dict = None) -> Dict[str, Any]:
    """Process prompt with hybrid system"""
    processor = HybridPromptProcessor()
    return processor.process(prompt, context)


# ============================================================================
# Exports
# ============================================================================

__all__ = [
    "SmartPromptRouter",
    "HybridPromptProcessor",
    "RouterDecision",
    "RoutingResult",
    "create_hybrid_processor",
    "route_prompt",
    "process_prompt",
]
