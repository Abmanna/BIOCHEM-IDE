# evaluation_framework.py - Evaluation Framework for Drug Design Platform

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any, Callable
from abc import ABC, abstractmethod
import statistics
import logging
import trace_setup

# Initialize logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize tracer
tracer = trace_setup.init_tracing('EvaluationFramework')
import contextlib


class MetricType(Enum):
    """Types of metrics for evaluation"""
    ACCURACY = "accuracy"
    PRECISION = "precision"
    RECALL = "recall"
    F1_SCORE = "f1_score"
    RMSE = "rmse"
    MAE = "mae"
    AUC_ROC = "auc_roc"
    SIMILARITY = "similarity"
    DIVERSITY = "diversity"
    NOVELTY = "novelty"
    EFFICIENCY = "efficiency"
    CUSTOM = "custom"


class EvaluationStatus(Enum):
    """Status of evaluation"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class MetricResult:
    """Result of a single metric evaluation"""
    metric_name: str
    metric_type: MetricType
    value: float
    threshold: Optional[float] = None
    passed: bool = False
    timestamp: datetime = field(default_factory=datetime.now)
    details: Dict = field(default_factory=dict)
    
    def __post_init__(self):
        """Determine if metric passed threshold"""
        if self.threshold is not None:
            self.passed = self.value >= self.threshold


@dataclass
class EvaluationReport:
    """Complete evaluation report"""
    id: str
    workflow_id: str
    evaluation_name: str
    status: EvaluationStatus = EvaluationStatus.PENDING
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    metrics: List[MetricResult] = field(default_factory=list)
    summary: Dict = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    input_data: Dict = field(default_factory=dict)
    output_data: Dict = field(default_factory=dict)
    
    def calculate_summary(self):
        """Calculate summary statistics"""
        if not self.metrics:
            return
        
        passed = sum(1 for m in self.metrics if m.passed)
        total = len(self.metrics)
        avg_score = statistics.mean([m.value for m in self.metrics]) if self.metrics else 0
        
        self.summary = {
            "total_metrics": total,
            "passed_metrics": passed,
            "pass_rate": passed / total if total > 0 else 0,
            "average_score": avg_score,
            "min_score": min([m.value for m in self.metrics]) if self.metrics else 0,
            "max_score": max([m.value for m in self.metrics]) if self.metrics else 0,
            "completion_time": (self.completed_at - self.started_at).total_seconds() if self.completed_at else None
        }


class Metric(ABC):
    """Base class for custom metrics"""
    
    def __init__(self, name: str, metric_type: MetricType = MetricType.CUSTOM, threshold: Optional[float] = None):
        self.name = name
        self.metric_type = metric_type
        self.threshold = threshold
    
    @abstractmethod
    def evaluate(self, data: Dict) -> float:
        """Evaluate metric on given data. Returns metric value (0-1 typically)."""
        pass


class AccuracyMetric(Metric):
    """Standard accuracy metric"""
    
    def __init__(self, name: str = "Accuracy", threshold: float = 0.8):
        super().__init__(name, MetricType.ACCURACY, threshold)
    
    def evaluate(self, data: Dict) -> float:
        """Calculate accuracy"""
        predicted = data.get("predicted", [])
        actual = data.get("actual", [])
        
        if not actual:
            return 0.0
        
        correct = sum(1 for p, a in zip(predicted, actual) if p == a)
        return correct / len(actual)


class SimilarityMetric(Metric):
    """Molecular similarity metric"""
    
    def __init__(self, name: str = "Similarity", threshold: float = 0.7):
        super().__init__(name, MetricType.SIMILARITY, threshold)
    
    def evaluate(self, data: Dict) -> float:
        """Calculate similarity between molecules"""
        try:
            from rdkit import Chem
            from rdkit.Chem import AllChem
            from rdkit.DataStructs import TanimotoSimilarity
            
            smiles1 = data.get("smiles1")
            smiles2 = data.get("smiles2")
            
            if not smiles1 or not smiles2:
                return 0.0
            
            mol1 = Chem.MolFromSmiles(smiles1)
            mol2 = Chem.MolFromSmiles(smiles2)
            
            if not mol1 or not mol2:
                return 0.0
            
            fp1 = AllChem.GetMorganFingerprintAsBitVect(mol1, 2, nBits=2048)
            fp2 = AllChem.GetMorganFingerprintAsBitVect(mol2, 2, nBits=2048)
            
            return float(TanimotoSimilarity(fp1, fp2))
        
        except Exception as e:
            logger.error(f"Similarity metric error: {e}")
            return 0.0


class DiversityMetric(Metric):
    """Molecular diversity metric"""
    
    def __init__(self, name: str = "Diversity", threshold: float = 0.5):
        super().__init__(name, MetricType.DIVERSITY, threshold)
    
    def evaluate(self, data: Dict) -> float:
        """Calculate average pairwise diversity"""
        try:
            from rdkit import Chem
            from rdkit.Chem import AllChem
            from rdkit.DataStructs import TanimotoSimilarity
            
            smiles_list = data.get("smiles_list", [])
            
            if len(smiles_list) < 2:
                return 0.0
            
            molecules = []
            for smiles in smiles_list:
                mol = Chem.MolFromSmiles(smiles)
                if mol:
                    molecules.append(mol)
            
            if len(molecules) < 2:
                return 0.0
            
            # Calculate average pairwise distance (1 - similarity)
            fps = [AllChem.GetMorganFingerprintAsBitVect(mol, 2, nBits=2048) for mol in molecules]
            
            total_distance = 0
            count = 0
            for i in range(len(fps)):
                for j in range(i + 1, len(fps)):
                    similarity = TanimotoSimilarity(fps[i], fps[j])
                    total_distance += (1 - similarity)
                    count += 1
            
            if count == 0:
                return 0.0
            
            return total_distance / count
        
        except Exception as e:
            logger.error(f"Diversity metric error: {e}")
            return 0.0


class EfficiencyMetric(Metric):
    """Efficiency metric (execution time)"""
    
    def __init__(self, name: str = "Efficiency", threshold: float = 0.8):
        super().__init__(name, MetricType.EFFICIENCY, threshold)
    
    def evaluate(self, data: Dict) -> float:
        """Calculate efficiency based on execution time"""
        execution_time = data.get("execution_time", 0)
        max_time = data.get("max_time", 60)  # 60 seconds default max
        
        if execution_time == 0:
            return 1.0
        
        efficiency = 1 - min(execution_time / max_time, 1.0)
        return max(0.0, efficiency)


class EvaluationEngine:
    """Main evaluation engine for workflows"""
    
    def __init__(self):
        self.metrics: Dict[str, Metric] = {}
        self.reports: Dict[str, EvaluationReport] = {}
        self._register_default_metrics()
    
    def _register_default_metrics(self):
        """Register default metrics"""
        with tracer.start_as_current_span("EvaluationEngine._register_default_metrics") if tracer else contextlib.nullcontext():
            self.register_metric(AccuracyMetric())
            self.register_metric(SimilarityMetric())
            self.register_metric(DiversityMetric())
            self.register_metric(EfficiencyMetric())
    
    def register_metric(self, metric: Metric):
        """Register a custom metric"""
        self.metrics[metric.name] = metric
        logger.info(f"Registered metric: {metric.name}")
    
    def create_evaluation(self, workflow_id: str, evaluation_name: str, 
                         metric_names: List[str] = None) -> EvaluationReport:
        """Create a new evaluation report"""
        import uuid
        
        report_id = str(uuid.uuid4())
        
        report = EvaluationReport(
            id=report_id,
            workflow_id=workflow_id,
            evaluation_name=evaluation_name
        )
        
        self.reports[report_id] = report
        logger.info(f"Created evaluation report: {report_id}")
        
        return report
    
    def evaluate_workflow(self, report: EvaluationReport, 
                         data: Dict, metric_names: List[str] = None) -> EvaluationReport:
        """Evaluate a workflow with given metrics"""
        with tracer.start_as_current_span("EvaluationEngine.evaluate_workflow") if tracer else contextlib.nullcontext():
            try:
                report.status = EvaluationStatus.RUNNING
                report.input_data = data
                
                # Use specified metrics or all registered metrics
                metrics_to_use = metric_names or list(self.metrics.keys())
                
                for metric_name in metrics_to_use:
                    if metric_name not in self.metrics:
                        error_msg = f"Metric not found: {metric_name}"
                        report.errors.append(error_msg)
                        logger.warning(error_msg)
                        continue
                    
                    try:
                        metric = self.metrics[metric_name]
                        value = metric.evaluate(data)
                        
                        result = MetricResult(
                            metric_name=metric.name,
                            metric_type=metric.metric_type,
                            value=value,
                            threshold=metric.threshold
                        )
                        
                        report.metrics.append(result)
                        logger.info(f"Evaluated {metric_name}: {value:.3f}")
                    
                    except Exception as e:
                        error_msg = f"Error evaluating {metric_name}: {str(e)}"
                        report.errors.append(error_msg)
                        logger.error(error_msg)
                
                # Calculate summary
                report.calculate_summary()
                report.completed_at = datetime.now()
                report.status = EvaluationStatus.COMPLETED
                
                logger.info(f"Evaluation completed for report {report.id}")
                
            except Exception as e:
                report.status = EvaluationStatus.FAILED
                report.errors.append(str(e))
                report.completed_at = datetime.now()
                logger.error(f"Evaluation failed: {e}")
        
        return report
    
    def get_report(self, report_id: str) -> Optional[EvaluationReport]:
        """Get evaluation report by ID"""
        return self.reports.get(report_id)
    
    def list_reports(self, workflow_id: str = None) -> List[EvaluationReport]:
        """List all evaluation reports, optionally filtered by workflow"""
        if workflow_id:
            return [r for r in self.reports.values() if r.workflow_id == workflow_id]
        return list(self.reports.values())
    
    def export_report(self, report_id: str, format: str = "json") -> Optional[str]:
        """Export evaluation report"""
        report = self.get_report(report_id)
        if not report:
            return None
        
        report_dict = asdict(report)
        # Convert datetime objects to strings
        report_dict["started_at"] = report.started_at.isoformat()
        if report.completed_at:
            report_dict["completed_at"] = report.completed_at.isoformat()
        
        report_dict["metrics"] = [asdict(m) for m in report.metrics]
        for m in report_dict["metrics"]:
            m["timestamp"] = report.metrics[0].timestamp.isoformat()
        
        if format == "json":
            return json.dumps(report_dict, indent=2, default=str)
        else:
            return json.dumps(report_dict, indent=2, default=str)
    
    def compare_reports(self, report_ids: List[str]) -> Dict:
        """Compare multiple evaluation reports"""
        reports = [self.get_report(rid) for rid in report_ids if self.get_report(rid)]
        
        if not reports:
            return {}
        
        comparison = {
            "report_count": len(reports),
            "total_metrics": len(reports[0].metrics) if reports else 0,
            "metric_summaries": {},
            "best_report": None,
            "worst_report": None,
            "average_scores": {}
        }
        
        # Compare metric values
        metric_names = set()
        for report in reports:
            for metric in report.metrics:
                metric_names.add(metric.metric_name)
        
        for metric_name in metric_names:
            values = []
            for report in reports:
                for metric in report.metrics:
                    if metric.metric_name == metric_name:
                        values.append(metric.value)
                        break
            
            if values:
                comparison["metric_summaries"][metric_name] = {
                    "min": min(values),
                    "max": max(values),
                    "avg": statistics.mean(values),
                    "std": statistics.stdev(values) if len(values) > 1 else 0
                }
        
        # Find best and worst reports
        if reports:
            best_report = max(reports, key=lambda r: r.summary.get("pass_rate", 0))
            worst_report = min(reports, key=lambda r: r.summary.get("pass_rate", 0))
            
            comparison["best_report"] = {
                "id": best_report.id,
                "pass_rate": best_report.summary.get("pass_rate"),
                "average_score": best_report.summary.get("average_score")
            }
            
            comparison["worst_report"] = {
                "id": worst_report.id,
                "pass_rate": worst_report.summary.get("pass_rate"),
                "average_score": worst_report.summary.get("average_score")
            }
        
        return comparison


# Utility functions for integration with DrugDesignPlatform

def create_default_evaluation_engine() -> EvaluationEngine:
    """Create a default evaluation engine with standard metrics"""
    return EvaluationEngine()


def evaluate_molecule_set(molecules: List[str], max_time: float = 60) -> Dict:
    """Quick evaluation of a set of molecules"""
    engine = EvaluationEngine()
    report = engine.create_evaluation("default", "Molecule Set Evaluation")
    
    data = {
        "smiles_list": molecules,
        "max_time": max_time,
        "execution_time": 0
    }
    
    engine.evaluate_workflow(report, data, ["Diversity", "Efficiency"])
    
    return asdict(report)


def evaluate_workflow_performance(workflow_id: str, execution_time: float, 
                                 execution_stats: Dict = None) -> EvaluationReport:
    """Evaluate workflow performance"""
    engine = EvaluationEngine()
    report = engine.create_evaluation(workflow_id, "Workflow Performance")
    
    data = {
        "execution_time": execution_time,
        "max_time": execution_stats.get("max_time", 120) if execution_stats else 120,
        **(execution_stats or {})
    }
    
    engine.evaluate_workflow(report, data, ["Efficiency"])
    
    return report
