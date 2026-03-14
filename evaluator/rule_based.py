from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterable, Optional

from .schema import Entity, EvaluationResult, FileReport

ENTITY_TYPES = [
    "MEDICINE",
    "PROBLEM",
    "PROCEDURE",
    "TEST",
    "VITAL_NAME",
    "IMMUNIZATION",
    "MEDICAL_DEVICE",
    "MENTAL_STATUS",
    "SDOH",
    "SOCIAL_HISTORY",
]

ASSERTION_TYPES = ["POSITIVE", "NEGATIVE", "UNCERTAIN"]
TEMPORALITY_TYPES = ["CURRENT", "CLINICAL_HISTORY", "UPCOMING", "UNCERTAIN"]
SUBJECT_TYPES = ["PATIENT", "FAMILY_MEMBER"]

STOPWORDS = {
    "a",
    "an",
    "and",
    "at",
    "by",
    "for",
    "in",
    "is",
    "of",
    "on",
    "or",
    "the",
    "to",
    "vs",
    "with",
}

ADMIN_PATTERNS = [
    r"\bencounter(?:_date|\s+\d+)\b",
    r"\bservice date(?:/time)?\b",
    r"\bpatient name\b",
    r"\bprovider name\b",
    r"\bchart number\b",
    r"\baccount number\b",
    r"\bmrn\b",
    r"\bdob\b",
    r"\baddress\b",
    r"\bphone\b",
    r"\bfax\b",
    r"\brequisition\b",
    r"\bpatient lab id\b",
    r"\bcontrol number\b",
    r"\bdate (?:entered|collected|reported)\b",
    r"\belectronically signed by\b",
    r"\bsigned by\b",
    r"\bvisit us on the web\b",
    r"\bexternal\b",
    r"\badmission h&p\b",
    r"\bemr no cosign\b",
    r"\bcm/sw plan of care notes\b",
    r"\bmedication reviewed\b",
    r"\bcurrent medications\b",
    r"\bcurrent outpatient medications\b",
    r"\bhome medications\b",
    r"\bdischarge medications\b",
    r"\bpatient rx list\b",
    r"\bmedication list\b",
    r"\bmedication reconciliation\b",
    r"\bdiet\b",
    r"\bdictation date/time\b",
    r"\bstatus order in-?process\b",
    r"\bdigestive health outcomes registry code\b",
    r"\bincoming icd code",
    r"\bmicroscopic description\b",
    r"\bdiagnostic \(reprint\)\b",
    r"\breport title\b",
]

NEGATION_PATTERNS = [
    r"\bdenies?\b",
    r"\bnegative for\b",
    r"\bwithout\b",
    r"\bno\b",
    r"\bnot\b",
    r"\bnone\b",
    r"\bnormal\b",
    r"\bresolved\b",
    r"\bcleared\b",
    r"\babsence of\b",
]

UNCERTAINTY_PATTERNS = [
    r"\bpossible\b",
    r"\bpossibly\b",
    r"\bprobable\b",
    r"\blikely\b",
    r"\bsuspected\b",
    r"\bsuggestive of\b",
    r"\bconcern for\b",
    r"\bmay\b",
    r"\bmight\b",
    r"\bcould\b",
    r"\bpending\b",
    r"\bawait\b",
    r"\bto be determined\b",
]

HISTORY_PATTERNS = [
    r"\bhistory of\b",
    r"\bh/o\b",
    r"\bhx of\b",
    r"\bpast medical history\b",
    r"\bprevious\b",
    r"\bprior\b",
    r"\bstatus post\b",
    r"\blast had\b",
    r"\bin 20\d{2}\b",
    r"\bin 19\d{2}\b",
]

UPCOMING_PATTERNS = [
    r"\bwill\b",
    r"\bscheduled\b",
    r"\bfollow up\b",
    r"\brepeat\b",
    r"\breturn\b",
    r"\btomorrow\b",
    r"\bnext\b",
    r"\bplan\b",
    r"\brecommend(?:ed)?\b",
    r"\bneed to\b",
    r"\bawait\b",
    r"\bpending\b",
    r"\bto be determined\b",
]

FAMILY_PATTERNS = [
    r"\bfamily history\b",
    r"\bmother\b",
    r"\bfather\b",
    r"\bsister\b",
    r"\bbrother\b",
    r"\bgrandmother\b",
    r"\bgrandfather\b",
    r"\baunt\b",
    r"\buncle\b",
]

VITAL_PATTERNS = [
    r"\bbp\b",
    r"\bblood pressure\b",
    r"\bsystolic\b",
    r"\bdiastolic\b",
    r"\bpulse\b",
    r"\bhr\b",
    r"\bheart rate\b",
    r"\bresp\b",
    r"\brespiratory rate\b",
    r"\btemp\b",
    r"\btemperature\b",
    r"\bspo2\b",
    r"\boxygen saturation\b",
    r"\bweight\b",
    r"\bwt\b",
    r"\bheight\b",
    r"\bht\b",
    r"\bbmi\b",
]

PROCEDURE_PATTERNS = [
    r"\bbiops(?:y|ies)\b",
    r"\bcolonoscopy\b",
    r"\bendoscopy\b",
    r"\begd\b",
    r"\bpolypectomy\b",
    r"\bsurgery\b",
    r"\bresection\b",
    r"\btransplant\b",
    r"\bcatheterization\b",
    r"\bfollow up\b",
    r"\bappointment\b",
]

TEST_PATTERNS = [
    r"\btest\b",
    r"\blab\b",
    r"\bpanel\b",
    r"\bcbc\b",
    r"\bcmp\b",
    r"\bbreath test\b",
    r"\ba1c\b",
    r"\bhemoglobin a1c\b",
    r"\bcreatinine\b",
    r"\bglucose\b",
    r"\bwbc\b",
    r"\bhgb\b",
    r"\bhct\b",
    r"\bbun\b",
    r"\bct\b",
    r"\bmri\b",
    r"\bultrasound\b",
    r"\bx-?ray\b",
    r"\bmammogram\b",
    r"\bpathology\b",
]

MEDICINE_PATTERNS = [
    r"\btablet\b",
    r"\bcapsule\b",
    r"\binhaler\b",
    r"\binjection\b",
    r"\bsuspension\b",
    r"\bsolution\b",
    r"\bcream\b",
    r"\bointment\b",
    r"\bmg\b",
    r"\bmcg\b",
    r"\bml\b",
    r"\btake\b",
    r"\bpropofol\b",
    r"\blidocaine\b",
    r"\baspirin\b",
    r"\balbuterol\b",
    r"\bcetirizine\b",
    r"\bfamotidine\b",
    r"\blactulose\b",
    r"\bmultivitamin\b",
    r"\bcholecalciferol\b",
]

MENTAL_STATUS_PATTERNS = [
    r"\balert\b",
    r"\boriented\b",
    r"\banxious\b",
    r"\bdepress(?:ed|ion)\b",
    r"\bconfus(?:ed|ion)\b",
    r"\bagitated\b",
    r"\blethargic\b",
    r"\bmood\b",
    r"\baffect\b",
]

IMMUNIZATION_PATTERNS = [
    r"\bvaccin(?:e|ation)\b",
    r"\bimmunization\b",
    r"\bflu shot\b",
    r"\bcovid(?:-19)? vaccine\b",
]

SOCIAL_HISTORY_PATTERNS = [
    r"\btobacco\b",
    r"\bsmok(?:e|ing|er)\b",
    r"\balcohol\b",
    r"\bdrug use\b",
    r"\bnever smoker\b",
    r"\bsocial history\b",
]

SDOH_PATTERNS = [
    r"\bhousing\b",
    r"\bfood insecurity\b",
    r"\bfinancial\b",
    r"\btransportation\b",
    r"\bemployment\b",
    r"\beducation\b",
    r"\bsocial determinants\b",
]

DEVICE_PATTERNS = [
    r"\bdevice\b",
    r"\bcatheter\b",
    r"\bstent\b",
    r"\bpacemaker\b",
    r"\bwalker\b",
    r"\bwheelchair\b",
    r"\bcpap\b",
    r"\bcannula\b",
]

PROBLEM_PATTERNS = [
    r"\bpain\b",
    r"\bdisease\b",
    r"\bsyndrome\b",
    r"\bdisorder\b",
    r"\binfection\b",
    r"\bhernia\b",
    r"\bgastritis\b",
    r"\bdiverticul(?:osis|itis)\b",
    r"\bpolyp\b",
    r"\bhemorrhoids?\b",
    r"\bhypertension\b",
    r"\bdiabetes\b",
    r"\bcopd\b",
    r"\bconstipation\b",
    r"\bheartburn\b",
    r"\bnausea\b",
    r"\bvomiting\b",
    r"\bfever\b",
    r"\bedema\b",
]


@dataclass
class EntityAssessment:
    result: EvaluationResult
    support_score: float
    date_score: float
    completeness_score: float


def normalize_text(value: Optional[str]) -> str:
    if not value:
        return ""
    value = value.lower()
    value = re.sub(r"[\[\]_/\\|:;,*()]+", " ", value)
    value = re.sub(r"[^a-z0-9.+\-\s]", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value


def contains_any(text: str, patterns: Iterable[str]) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def normalize_enum(value: Optional[str], allowed: Iterable[str], alias_map: Optional[Dict[str, str]] = None) -> Optional[str]:
    if value is None:
        return None
    value = value.strip().upper()
    if not value:
        return None
    if alias_map and value in alias_map:
        value = alias_map[value]
    return value if value in set(allowed) else None


def is_code_like(entity: str) -> bool:
    return bool(re.fullmatch(r"[A-Z]\d{1,2}(?:\.\d+)?", entity.strip().upper()))


class RuleBasedJudge:
    def evaluate_entity(self, entity: Entity) -> EntityAssessment:
        text = normalize_text(entity.text)
        heading = normalize_text(entity.heading)
        entity_name = normalize_text(entity.entity)
        context = self._best_context(entity_name, text)

        support_score = self._support_score(entity_name, text, heading)
        predicted_type = self._predict_type(entity_name, context, heading, entity.metadata_from_qa)
        predicted_assertion = self._predict_assertion(context, entity_name, support_score)
        predicted_temporality = self._predict_temporality(context, heading, support_score)
        predicted_subject = self._predict_subject(context, heading, support_score)

        entity_type = normalize_enum(entity.entity_type, ENTITY_TYPES)
        assertion = normalize_enum(entity.assertion, ASSERTION_TYPES)
        temporality = normalize_enum(
            entity.temporality,
            TEMPORALITY_TYPES,
            alias_map={"UNSPECIFIED": "UNCERTAIN"},
        )
        subject = normalize_enum(entity.subject, SUBJECT_TYPES)

        type_correct = self._is_type_match(entity_type, predicted_type, entity_name, context, support_score)
        assertion_correct = self._is_attr_match(assertion, predicted_assertion, support_score)
        temporality_correct = self._is_attr_match(temporality, predicted_temporality, support_score)
        subject_correct = self._is_attr_match(subject, predicted_subject, support_score)

        explanation = self._build_explanation(
            support_score=support_score,
            predicted_type=predicted_type,
            predicted_assertion=predicted_assertion,
            predicted_temporality=predicted_temporality,
            predicted_subject=predicted_subject,
        )

        result = EvaluationResult(
            is_type_correct=type_correct,
            is_assertion_correct=assertion_correct,
            is_temporality_correct=temporality_correct,
            is_subject_correct=subject_correct,
            explanation=explanation,
            corrected_type=predicted_type,
            corrected_assertion=predicted_assertion,
            corrected_temporality=predicted_temporality,
            corrected_subject=predicted_subject,
        )

        return EntityAssessment(
            result=result,
            support_score=support_score,
            date_score=self._date_score(entity, context, support_score, predicted_temporality),
            completeness_score=self._completeness_score(entity, predicted_type),
        )

    def build_report(self, file_name: str, entities: Iterable[Entity], assessments: Iterable[EntityAssessment]) -> FileReport:
        assessment_list = list(assessments)
        entity_list = list(entities)

        type_counts = {label: {"total": 0, "errors": 0} for label in ENTITY_TYPES}
        assertion_counts = {label: {"total": 0, "errors": 0} for label in ASSERTION_TYPES}
        temporality_counts = {label: {"total": 0, "errors": 0} for label in TEMPORALITY_TYPES}
        subject_counts = {label: {"total": 0, "errors": 0} for label in SUBJECT_TYPES}

        for entity, assessment in zip(entity_list, assessment_list):
            entity_type = normalize_enum(entity.entity_type, ENTITY_TYPES)
            assertion = normalize_enum(entity.assertion, ASSERTION_TYPES)
            temporality = normalize_enum(
                entity.temporality,
                TEMPORALITY_TYPES,
                alias_map={"UNSPECIFIED": "UNCERTAIN"},
            )
            subject = normalize_enum(entity.subject, SUBJECT_TYPES)

            if entity_type:
                type_counts[entity_type]["total"] += 1
                if not assessment.result.is_type_correct:
                    type_counts[entity_type]["errors"] += 1

            if assertion:
                assertion_counts[assertion]["total"] += 1
                if not assessment.result.is_assertion_correct:
                    assertion_counts[assertion]["errors"] += 1

            if temporality:
                temporality_counts[temporality]["total"] += 1
                if not assessment.result.is_temporality_correct:
                    temporality_counts[temporality]["errors"] += 1

            if subject:
                subject_counts[subject]["total"] += 1
                if not assessment.result.is_subject_correct:
                    subject_counts[subject]["errors"] += 1

        return FileReport(
            file_name=file_name,
            entity_type_error_rate=self._error_rates(type_counts),
            assertion_error_rate=self._error_rates(assertion_counts),
            temporality_error_rate=self._error_rates(temporality_counts),
            subject_error_rate=self._error_rates(subject_counts),
            event_date_accuracy=round(self._mean(a.date_score for a in assessment_list), 3),
            attribute_completeness=round(self._mean(a.completeness_score for a in assessment_list), 3),
        )

    def _support_score(self, entity_name: str, text: str, heading: str) -> float:
        if not entity_name:
            return 0.0
        if contains_any(entity_name, ADMIN_PATTERNS):
            return 0.0
        if entity_name in text:
            return 1.0

        entity_tokens = [token for token in entity_name.split() if token not in STOPWORDS]
        if not entity_tokens:
            return 0.0

        matched = sum(1 for token in entity_tokens if token in text)
        coverage = matched / len(entity_tokens)

        if coverage == 1.0:
            return 0.85
        if coverage >= 0.67 and len(entity_tokens) >= 2:
            return 0.6
        if coverage >= 0.5 and contains_any(heading, ADMIN_PATTERNS):
            return 0.1
        return 0.0

    def _best_context(self, entity_name: str, text: str) -> str:
        if not entity_name or entity_name not in text:
            return text

        index = text.find(entity_name)
        start = max(0, index - 140)
        end = min(len(text), index + len(entity_name) + 140)
        return text[start:end]

    def _predict_type(self, entity_name: str, context: str, heading: str, metadata: Dict[str, object]) -> Optional[str]:
        if contains_any(entity_name, ADMIN_PATTERNS):
            return None

        relations = {
            str(item.get("entity_type", "")).upper()
            for item in (metadata or {}).get("relations", [])
            if isinstance(item, dict)
        }

        joined = f"{entity_name} {context} {heading}".strip()

        if "VITAL_NAME_VALUE" in relations or "VITAL_NAME_UNIT" in relations or contains_any(joined, VITAL_PATTERNS):
            return "VITAL_NAME"
        if contains_any(joined, SOCIAL_HISTORY_PATTERNS):
            return "SOCIAL_HISTORY"
        if contains_any(joined, SDOH_PATTERNS):
            return "SDOH"
        if contains_any(joined, IMMUNIZATION_PATTERNS):
            return "IMMUNIZATION"
        if contains_any(joined, MENTAL_STATUS_PATTERNS):
            return "MENTAL_STATUS"
        if contains_any(joined, DEVICE_PATTERNS):
            return "MEDICAL_DEVICE"
        if "TEST_VALUE" in relations or "TEST_UNIT" in relations or contains_any(joined, TEST_PATTERNS):
            if not contains_any(joined, PROCEDURE_PATTERNS):
                return "TEST"
        if {"DOSE", "STRENGTH", "UNIT", "ROUTE", "FORM", "FREQUENCY", "STATUS", "DURATION"} & relations:
            if contains_any(joined, MEDICINE_PATTERNS):
                return "MEDICINE"
        if contains_any(joined, MEDICINE_PATTERNS):
            return "MEDICINE"
        if contains_any(joined, PROCEDURE_PATTERNS):
            return "PROCEDURE"
        if is_code_like(entity_name):
            return "PROBLEM"
        if contains_any(joined, PROBLEM_PATTERNS):
            return "PROBLEM"
        return "PROBLEM"

    def _predict_assertion(self, context: str, entity_name: str, support_score: float) -> Optional[str]:
        if support_score == 0.0:
            return None
        if self._entity_is_negated(entity_name, context):
            return "NEGATIVE"
        if self._entity_is_uncertain(entity_name, context):
            return "UNCERTAIN"
        if contains_any(context, NEGATION_PATTERNS) and not contains_any(context, UNCERTAINTY_PATTERNS):
            return "NEGATIVE"
        if contains_any(context, UNCERTAINTY_PATTERNS):
            return "UNCERTAIN"
        if entity_name.startswith("r") and is_code_like(entity_name):
            return "POSITIVE"
        return "POSITIVE"

    def _predict_temporality(self, context: str, heading: str, support_score: float) -> Optional[str]:
        if support_score == 0.0:
            return None
        joined = f"{heading} {context}".strip()
        if contains_any(joined, HISTORY_PATTERNS):
            return "CLINICAL_HISTORY"
        if contains_any(joined, UPCOMING_PATTERNS):
            return "UPCOMING"
        if contains_any(joined, UNCERTAINTY_PATTERNS):
            return "UNCERTAIN"
        return "CURRENT"

    def _predict_subject(self, context: str, heading: str, support_score: float) -> Optional[str]:
        if support_score == 0.0:
            return None
        joined = f"{heading} {context}".strip()
        if contains_any(joined, FAMILY_PATTERNS):
            return "FAMILY_MEMBER"
        return "PATIENT"

    def _is_type_match(
        self,
        actual: Optional[str],
        predicted: Optional[str],
        entity_name: str,
        context: str,
        support_score: float,
    ) -> bool:
        if actual is None:
            return False
        if support_score == 0.0 or predicted is None:
            return False
        if actual == predicted:
            return True

        # Some imaging and procedural mentions sit on the TEST/PROCEDURE boundary.
        if {actual, predicted} == {"TEST", "PROCEDURE"} and contains_any(f"{entity_name} {context}", TEST_PATTERNS):
            return True

        # Social History and SDOH often overlap in template-heavy notes.
        if {actual, predicted} == {"SOCIAL_HISTORY", "SDOH"}:
            return True
        return False

    def _is_attr_match(self, actual: Optional[str], predicted: Optional[str], support_score: float) -> bool:
        if actual is None:
            return False
        if support_score == 0.0 or predicted is None:
            return False
        return actual == predicted

    def _date_score(
        self,
        entity: Entity,
        context: str,
        support_score: float,
        predicted_temporality: Optional[str],
    ) -> float:
        if support_score == 0.0:
            return 0.0

        relations = {
            str(item.get("entity_type", "")).lower()
            for item in entity.metadata_from_qa.get("relations", [])
            if isinstance(item, dict)
        }
        has_date_relation = "exact_date" in relations or "derived_date" in relations
        has_date_text = bool(
            re.search(
                r"\b(?:encounter|service) date\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b|\b(?:today|tomorrow|yesterday)\b",
                context,
            )
        )

        if has_date_relation:
            return 1.0
        if has_date_text:
            return 0.85
        if predicted_temporality == "CURRENT":
            return 0.65
        if predicted_temporality in {"CLINICAL_HISTORY", "UPCOMING"}:
            return 0.45
        if predicted_temporality == "UNCERTAIN":
            return 0.3
        return 0.0

    def _completeness_score(self, entity: Entity, predicted_type: Optional[str]) -> float:
        populated = 0
        total = 4
        for value in [entity.entity_type, entity.assertion, entity.temporality, entity.subject]:
            if value and str(value).strip():
                populated += 1

        base_score = populated / total
        relations = [
            str(item.get("entity_type", "")).upper()
            for item in entity.metadata_from_qa.get("relations", [])
            if isinstance(item, dict)
        ]

        relation_bonus = 0.0
        if predicted_type == "MEDICINE" and any(
            rel in relations for rel in ["DOSE", "STRENGTH", "UNIT", "ROUTE", "FORM", "FREQUENCY", "STATUS"]
        ):
            relation_bonus = 0.2
        elif predicted_type == "TEST" and any(rel in relations for rel in ["TEST_VALUE", "TEST_UNIT", "EXACT_DATE"]):
            relation_bonus = 0.2
        elif predicted_type == "VITAL_NAME" and any(rel in relations for rel in ["VITAL_NAME_VALUE", "VITAL_NAME_UNIT"]):
            relation_bonus = 0.2
        elif predicted_type in {"PROCEDURE", "PROBLEM", "IMMUNIZATION"} and any(
            rel in relations for rel in ["EXACT_DATE", "DERIVED_DATE"]
        ):
            relation_bonus = 0.15
        elif entity.text and entity.entity:
            relation_bonus = 0.05

        return round(min(1.0, base_score + relation_bonus), 3)

    def _build_explanation(
        self,
        support_score: float,
        predicted_type: Optional[str],
        predicted_assertion: Optional[str],
        predicted_temporality: Optional[str],
        predicted_subject: Optional[str],
    ) -> str:
        if support_score == 0.0:
            return "entity appears unsupported or administrative in the local note text"
        return (
            f"supported mention; inferred type={predicted_type or 'NA'}, "
            f"assertion={predicted_assertion or 'NA'}, "
            f"temporality={predicted_temporality or 'NA'}, "
            f"subject={predicted_subject or 'NA'}"
        )

    def _entity_is_negated(self, entity_name: str, context: str) -> bool:
        if not entity_name:
            return False
        escaped = re.escape(entity_name)
        specific_patterns = [
            rf"\b(?:negative for|denies?|without|no|absence of)\b(?:\s+\w+){{0,4}}\s+{escaped}\b",
            rf"{escaped}\b(?:\s+\w+){{0,4}}\s+\b(?:negative|normal|resolved|cleared)\b",
        ]
        if any(re.search(pattern, context) for pattern in specific_patterns):
            return True
        return False

    def _entity_is_uncertain(self, entity_name: str, context: str) -> bool:
        if not entity_name:
            return False
        escaped = re.escape(entity_name)
        specific_patterns = [
            rf"\b(?:possible|possibly|probable|likely|suspected|suggestive of|concern for)\b(?:\s+\w+){{0,4}}\s+{escaped}\b",
            rf"{escaped}\b(?:\s+\w+){{0,6}}\s+\b(?:pending|possible|probable|likely|suspected|to be determined)\b",
        ]
        if any(re.search(pattern, context) for pattern in specific_patterns):
            return True
        return False

    def _error_rates(self, counts: Dict[str, Dict[str, int]]) -> Dict[str, float]:
        rates: Dict[str, float] = {}
        for label, stats in counts.items():
            total = stats["total"]
            rates[label] = round(stats["errors"] / total, 3) if total else 0.0
        return rates

    def _mean(self, values: Iterable[float]) -> float:
        values = list(values)
        if not values:
            return 0.0
        return sum(values) / len(values)
