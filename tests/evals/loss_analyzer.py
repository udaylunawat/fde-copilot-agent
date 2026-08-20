"""
tests/evals/loss_analyzer.py
Automatic Loss Analysis & Failure Clustering Engine for GEAP L300 Quality Flywheel.
Clusters eval failures by root-cause category and provides actionable engineering remediations.
"""
from typing import List, Dict, Any
from collections import defaultdict


class LossAnalyzer:
    """
    Analyzes evaluation grade reports and clusters failed instances into actionable root-cause categories.
    """
    
    CATEGORIES = {
        "SPEC_DISCREPANCY": {
            "description": "Hardware specification or retail price mismatch against verified catalog ground truth.",
            "remediation": "Audit BigQuery catalog tool parameters and enforce zero-hallucination constraint in system instructions."
        },
        "FORMAT_NON_COMPLIANT": {
            "description": "Output missing valid Markdown table formatting, Key Differences, or Value Verdict sections.",
            "remediation": "Update system prompt template to strictly enforce Markdown tabular format and section headers."
        },
        "TOOL_TRAJECTORY_INEFFICIENCY": {
            "description": "Multiple redundant tool invocations or unneeded repetitive catalog lookups detected in trace.",
            "remediation": "Refine agent planning prompt and enhance before_tool_callback caching."
        },
        "COVERAGE_DEFICIT": {
            "description": "Comparison matrix missed essential product dimensions (Display, CPU, RAM, Storage, Battery).",
            "remediation": "Add explicit attribute coverage checklist in agent prompt instructions."
        },
        "LATENCY_SLA_BREACH": {
            "description": "Response latency exceeded the target 3000ms p95 SLA limit.",
            "remediation": "Enable token pruning (--prune-tokens) in catalog query and optimize multi-product SQL query execution."
        }
    }

    def analyze_results(self, eval_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Processes a list of evaluation case results, categorizing failures and generating cluster aggregates.
        """
        clusters = defaultdict(list)
        total_cases = len(eval_cases)
        passed_cases = 0

        for case in eval_cases:
            scores = case.get("scores", {})
            metrics = case.get("metrics", {})
            latency_ms = case.get("latency_ms", 0)
            case_id = case.get("eval_id") or case.get("eval_case_id") or "unknown_case"

            # Check for specific failure signals
            failed = False

            # Check Spec Faithfulness / Exact Match
            if scores.get("spec_faithfulness", 1.0) < 1.0 or scores.get("exact_match", 1.0) < 1.0 or metrics.get("exact_match_metric", 1.0) < 1.0:
                clusters["SPEC_DISCREPANCY"].append(case_id)
                failed = True

            # Check Schema / Format Compliance
            if scores.get("schema_compliance", 1.0) < 1.0 or metrics.get("schema_compliance_metric", 1.0) < 1.0:
                clusters["FORMAT_NON_COMPLIANT"].append(case_id)
                failed = True

            # Check Attribute Coverage
            if scores.get("attribute_coverage", 1.0) < 0.8 or metrics.get("attribute_coverage_metric", 1.0) < 0.8:
                clusters["COVERAGE_DEFICIT"].append(case_id)
                failed = True

            # Check Trajectory Efficiency
            if scores.get("trajectory_efficiency", 1.0) < 1.0 or metrics.get("trajectory_efficiency_metric", 1.0) < 1.0:
                clusters["TOOL_TRAJECTORY_INEFFICIENCY"].append(case_id)
                failed = True

            # Check Latency SLA
            if latency_ms > 3000:
                clusters["LATENCY_SLA_BREACH"].append(case_id)
                failed = True

            if not failed:
                passed_cases += 1

        pass_rate = (passed_cases / total_cases * 100.0) if total_cases > 0 else 100.0

        cluster_summary = []
        for cat_name, case_ids in clusters.items():
            if case_ids:
                meta = self.CATEGORIES.get(cat_name, {"description": "General failure", "remediation": "Investigate trace"})
                cluster_summary.append({
                    "category": cat_name,
                    "count": len(case_ids),
                    "impact_percentage": round((len(case_ids) / total_cases * 100.0), 1) if total_cases > 0 else 0.0,
                    "case_ids": case_ids,
                    "description": meta["description"],
                    "remediation": meta["remediation"]
                })

        # Sort clusters by impact descending
        cluster_summary.sort(key=lambda x: x["count"], reverse=True)

        return {
            "total_cases_evaluated": total_cases,
            "passed_cases": passed_cases,
            "pass_rate_percentage": round(pass_rate, 2),
            "loss_clusters": cluster_summary
        }


# Global loss analyzer instance
loss_analyzer = LossAnalyzer()
