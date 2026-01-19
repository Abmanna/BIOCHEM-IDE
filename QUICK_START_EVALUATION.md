# Quick Start: Evaluation Framework

## Installation

No new dependencies needed - all required packages are in `requirements.txt`:

```bash
pip install -r requirements.txt
```

## Running the Application

```bash
streamlit run BioParserA.py
```

## Using the Evaluation Framework

### Step 1: Create a Workflow
1. Go to **Workflow Editor**
2. Click **Create New**
3. Choose a template or create empty workflow
4. Add some steps (e.g., "load_molecule")
5. Click **Save Workflow**

### Step 2: Run an Evaluation
1. Go to **Evaluation** module in sidebar
2. Click on **Create Evaluation** tab
3. Select your workflow
4. Choose metrics (e.g., "Diversity", "Efficiency")
5. Input evaluation data:
   - **Diversity**: Enter SMILES strings (one per line)
   - **Efficiency**: Set execution time vs. max time
6. Click **Run Evaluation**

### Step 3: View Results
Results show:
- ✅ Metrics that passed threshold
- ❌ Metrics that failed
- **Pass Rate**: Percentage of metrics passing
- **Average Score**: Mean value across all metrics

### Step 4: Compare Reports
1. Go to **Compare Reports** tab
2. Select 2-5 evaluation reports
3. Click **Compare**
4. View statistical summary for each metric

## Example Evaluation

**Scenario**: Evaluate diversity of generated molecules

### Data Input
```
SMILES (one per line):
CC(=O)OC1=CC=CC=C1C(=O)O
CC(=O)OC1=CC=CC=C1
CC(=O)OC1=CC=CC=C1N
```

### Metrics to Evaluate
- **Diversity** (threshold: 0.5)
- **Efficiency** (threshold: 0.8)

### Expected Output
```
Total Metrics: 2
Passed Metrics: 1-2
Pass Rate: 50-100%
Average Score: 0.5-0.8

Diversity Metric: 0.45 ❌ (below 0.5 threshold)
Efficiency Metric: 0.95 ✅ (above 0.8 threshold)
```

## Available Metrics

| Metric | Purpose | Threshold | Input |
|--------|---------|-----------|-------|
| **Accuracy** | Classification accuracy | 0.8 | predicted[], actual[] |
| **Similarity** | Molecular similarity | 0.7 | smiles1, smiles2 |
| **Diversity** | Molecular diversity | 0.5 | smiles_list[] |
| **Efficiency** | Execution efficiency | 0.8 | execution_time, max_time |

## Keyboard Shortcuts

- **Tab navigation**: Use arrow keys to navigate between tabs
- **Expand/Collapse**: Click on expanders to view metric details
- **Export**: Download evaluation reports as JSON

## Troubleshooting

### Issue: RDKit not available
**Solution**: Install RDKit:
```bash
pip install rdkit-pypi
```

### Issue: Metrics not calculating
**Solution**: Ensure input data matches required format (see metric requirements)

### Issue: Evaluation takes too long
**Solution**: Reduce number of molecules in similarity/diversity calculations

## Advanced Usage

### Programmatic Access
```python
import evaluation_framework

# Create engine
engine = evaluation_framework.EvaluationEngine()

# Create evaluation
report = engine.create_evaluation("workflow_id", "My Evaluation")

# Run evaluation
data = {"smiles_list": ["CCO", "CCN", "CCC"]}
report = engine.evaluate_workflow(report, data, ["Diversity"])

# Export
json_data = engine.export_report(report.id)
```

### Custom Metrics
```python
from evaluation_framework import Metric, MetricType

class MyMetric(Metric):
    def __init__(self):
        super().__init__("MyMetric", MetricType.CUSTOM, threshold=0.7)
    
    def evaluate(self, data: Dict) -> float:
        # Your evaluation logic
        return 0.85  # Return score 0-1

# Register it
engine = evaluation_framework.EvaluationEngine()
engine.register_metric(MyMetric())
```

## Next Steps

1. **Explore Metrics**: Try different metrics on your data
2. **Create Workflows**: Build workflows to evaluate
3. **Compare Results**: Compare multiple evaluation runs
4. **Integrate**: Use evaluation results to optimize workflows
5. **Customize**: Create domain-specific metrics

## Support

For issues or questions:
1. Check IMPLEMENTATION_SUMMARY.md for detailed documentation
2. Review the evaluation_framework.py source code
3. Check the Streamlit app's Metrics tab for examples

---

**Happy Evaluating!** 🚀📊
