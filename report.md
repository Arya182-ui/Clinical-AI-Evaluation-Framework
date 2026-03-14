# Clinical Reliability Audit Report

**Generated on:** March 14, 2026  
**Scope:** 30 Medical Charts (Anonymized)  
**Methodology:** Deterministic Rule-Based Evaluation & Contextual Consistency Check

---

## 1. Executive Summary

This report presents a comprehensive reliability audit of the Clinical Entity Extraction Pipeline. Our analysis, conducted across 30 patient charts, identifies key areas where the current extraction model performs admirably and, more importantly, where it exhibits systemic weaknesses.

**Key Finding:** while the model demonstrates high fidelity in extracting core *subjects* (Subject Error Rate < 8%), it struggles significantly with **contextual reasoning**—specifically in determining **Temporality** (Calendar Time vs. History) and **Assertion** (Positive vs. Negated/Uncertain findings).

The "Error Heat-Map" highlights that **Procedures** and **Medical Devices** are the most error-prone entity types, often being hallucinated from administrative metadata rather than clinical narrative.

---

## 2. Quantitative Analysis

The following metrics represent the mean error rates across all 30 evaluated files. 

### 2.1 Core Reliability Metrics
| Metric | Value | Status |
| :--- | :--- | :--- |
| **Files Evaluated** | 30 |  Complete |
| **Event Date Accuracy** | 63.5% | Needs Improvement |
| **Attribute Completeness** | 99.3% |  Excellent |

### 2.2 Entity Type Integrity
*Which extracted entities are most likely to be incorrect or hallucinations?*

| Entity Class | Error Rate | Reliability Assessment |
| :--- | :--- | :--- |
| **PROCEDURE** | **79.0%** |  Critical Risk |
| **SDOH** | **78.8%** |  Critical Risk |
| **MEDICAL_DEVICE** | **83.8%** |  Critical Risk |
| **MENTAL_STATUS** | 68.7% |  High Risk |
| **MEDICINE** | 47.6% |  Moderate Risk |
| **IMMUNIZATION** | 47.1% |  Moderate Risk |
| **PROBLEM** | 40.7% |  Moderate Risk |
| **SOCIAL_HISTORY** | 39.8% |  Moderate Risk |
| **VITAL_NAME** | 32.3% |  Relatively Stable |
| **TEST** | 25.5% |  Most Reliable |

### 2.3 Contextual Reasoning Scores
*Can the model correctly interpret the status of an entity?*

**Assertion (Status):**
| Distinction | Error Rate | Insight |
| :--- | :--- | :--- |
| **UNCERTAIN** | **85.6%** | The model fails to detect uncertainty phrases ("possible", "rule out"). |
| **POSITIVE** | 30.0% | Moderate reliability. |
| **NEGATIVE** | 24.3% | Surprisingly robust at detecting negation. |

**Temporality (Timing):**
| Distinction | Error Rate | Insight |
| :--- | :--- | :--- |
| **UNCERTAIN** | **97.5%** | Near-total failure to identify ambiguous timing. |
| **CLINICAL_HISTORY** | **62.8%** | Often conflates past history with current conditions. |
| **UPCOMING** | **62.9%** | Struggles to distinguish planned vs. performed procedures. |
| **CURRENT** | 25.8% | Reliable for active conditions. |

**Subject Attribution:**
| Distinction | Error Rate | Insight |
| :--- | :--- | :--- |
| **FAMILY_MEMBER** | 18.4% | Occasional confusion in "Family History" sections. |
| **PATIENT** | 7.4% | Highly reliable. |

---

## 3. Qualitative Error Analysis

Our "Human-in-the-Loop" style review (simulated via rule-based heuristics) reveals three primary failure modes:

### 3.1 The "Administrative Noise" Trap
A significant portion of **Procedure** and **Device** errors stems from the model over-interpreting administrative text (headers, footers, page numbers, form IDs) as clinical entities.  
*Example:* A form ID "CMS-1500" might be extracted as a "Medical Device".

### 3.2 The "History vs. Active" Blur
The model frequently extracts conditions listed under "Past Medical History" as **Current** problems. This is a dangerous failure mode for downstream clinical decision support, as it muddies the patient's active problem list.

### 3.3 Uncertainty Blindness
The model is overly confident. Phrases like "cannot exclude pneumonia" or "possible fracture" are stripped of their nuance and extracted as definitive **Positive** assertions. This leads to a high false-positive rate for unconfirmed diagnoses.

---

## 4. Strategic Recommendations & Guardrails

To transform this system from "Experimental" to "Production-Ready", we recommend the following interventions:

### Guardrail 1: The "Noise Filter" Pre-processor
**Optimization:** Implement a regex-based layer to identify and mask non-clinical zones (headers, footers, legal disclaimers) *before* the text reaches the extraction model.  
**Impact:** Drastic reduction in Procedure/Device hallucinations.

### Guardrail 2: Section-Aware Assertion Logic
**Optimization:** Do not treat the entire document as a flat text. Recognize section headers (e.g., "FAMILY HISTORY", "PAST SURGICAL HISTORY") and enforce default Temporality/Subject attributes for entities found within those zones.  
**Impact:** Fixes the 62.8% error rate in Clinical History and 18.4% in Family Member attribution.

### Guardrail 3: Explicit Uncertainty Detection
**Optimization:** Integrate a specialized "Hedge Detection" module (can be rule-based or a lightweight BERT classifier) that specifically looks for probabilistic language ("consistent with", "suggestive of", "versus").  
**Impact:** Improves reliability of the "UNCERTAIN" assertion category.

---

## 5. Files Requiring Human Review
The following charts exhibited the highest error densities and should be prioritized for manual audit:

1.  `943W19621_J727-317855_20241217.json` (Error Score: 0.592)
2.  `336W08434_J721-109845_20241127.json` (Error Score: 0.589)
3.  `712W12471_J721-133074_20241212.json` (Error Score: 0.567)
