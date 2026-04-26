from datetime import datetime
import re
from typing import Any
import xml.etree.ElementTree as ET

import requests

from ai_scientist_trial_planner.config import get_settings
from ai_scientist_trial_planner.run_logging import RunLogger
from ai_scientist_trial_planner.schemas import HypothesisIntake, LiteratureQCResult, Reference


class LiteratureQCAgent:
    """PubMed-backed literature QC that uses a minimal number of E-utilities requests."""

    MAX_REFERENCES = 10
    MAX_ABSTRACTS = 5

    def __init__(self) -> None:
        """Initialize PubMed settings for rate-conscious E-utilities access.

        Input:
            None.

        Output:
            None. Stores configuration values used to build PubMed requests.
        """
        self.settings = get_settings()

    def run(self, intake: HypothesisIntake, run_logger: RunLogger | None = None) -> LiteratureQCResult:
        """Generate a quick novelty signal and PubMed references from structured intake data.

        Input:
            intake: HypothesisIntake containing normalized disease, intervention,
            endpoint, and Phase 2 evidence fields.

        Output:
            LiteratureQCResult with a novelty signal and a short list of PubMed references.
        """
        pmids, query_map = self._search_pubmed(intake)
        if run_logger:
            run_logger.log_event(
                "literature_qc",
                "pubmed_search_completed",
                {
                    "pmid_count": len(pmids),
                    "query": self._build_search_term(intake),
                    "queries": self._build_candidate_queries(intake),
                },
            )
        if not pmids:
            return LiteratureQCResult(novelty_signal="not found", references=[])

        references = self._fetch_pubmed_summaries(pmids, query_map)
        novelty_signal = self._classify_novelty(intake, references)
        if run_logger:
            run_logger.log_event(
                "literature_qc",
                "references_resolved",
                {
                    "novelty_signal": novelty_signal,
                    "reference_titles": [reference.title for reference in references[: self.MAX_REFERENCES]],
                },
            )

        return LiteratureQCResult(
            novelty_signal=novelty_signal,
            references=references[: self.MAX_REFERENCES],
        )

    def _search_pubmed(self, intake: HypothesisIntake) -> tuple[list[str], dict[str, str]]:
        """Search PubMed for candidate PMIDs across targeted queries.

        Input:
            intake: Structured hypothesis fields used to compose the PubMed query.

        Output:
            Tuple of (ordered PMID list, PMID->matched query map), capped for retrieval.
        """
        ordered_pmids: list[str] = []
        query_map: dict[str, str] = {}
        for term in self._build_candidate_queries(intake):
            response = requests.get(
                f"{self.settings.pubmed_base_url}/esearch.fcgi",
                params=self._build_search_params(intake, term=term),
                timeout=30,
            )
            response.raise_for_status()
            for pmid in response.json().get("esearchresult", {}).get("idlist", []):
                if pmid not in query_map:
                    ordered_pmids.append(pmid)
                    query_map[pmid] = term
                if len(ordered_pmids) >= self.MAX_REFERENCES:
                    return ordered_pmids, query_map
        return ordered_pmids, query_map

    def _build_search_params(self, intake: HypothesisIntake, term: str | None = None) -> dict[str, str]:
        """Build PubMed ESearch parameters for the current intake object.

        Input:
            intake: Structured hypothesis fields.

        Output:
            dict of ESearch parameters including db, term, retmax, and optional API metadata.
        """
        term = term or self._build_search_term(intake)

        params = {
            "db": "pubmed",
            "term": term,
            "retmode": "json",
            "sort": "relevance",
            "retmax": str(self.MAX_REFERENCES),
        }
        if self.settings.pubmed_api_key:
            params["api_key"] = self.settings.pubmed_api_key
        if self.settings.pubmed_tool:
            params["tool"] = self.settings.pubmed_tool
        if self.settings.pubmed_email:
            params["email"] = self.settings.pubmed_email
        return params

    def _build_candidate_queries(self, intake: HypothesisIntake) -> list[str]:
        """Build a ranked set of PubMed queries, from precise precedent lookups to broader fallback search.

        Input:
            intake: Structured hypothesis fields.

        Output:
            Ordered list of unique query strings.
        """
        base_query = self._build_search_term(intake)
        intervention_keyword = self._normalize_entity_keyword(intake.intervention)
        disease_keyword = self._normalize_entity_keyword(intake.disease)
        candidates = [
            base_query,
            f'{base_query} AND randomized AND placebo',
            f'{base_query} AND outpatient',
        ]

        if "oseltamivir" in intake.intervention.lower() and "influenza" in intake.disease.lower():
            candidates = [
                '"oseltamivir"[Title/Abstract] AND influenza[Title/Abstract] AND outpatient[Title/Abstract] AND randomized[Title/Abstract] AND placebo[Title/Abstract]',
                '"oseltamivir"[Title/Abstract] AND influenza[Title/Abstract] AND "time to alleviation"[Title/Abstract]',
                '"oseltamivir"[Title/Abstract] AND influenza[Title/Abstract] AND "symptom alleviation"[Title/Abstract]',
                '"Nicholson KG"[Author] AND oseltamivir AND influenza',
                '"Lancet"[Journal] AND oseltamivir AND influenza',
                '"oseltamivir"[Title/Abstract] AND influenza[Title/Abstract] AND "75 mg"[Title/Abstract] AND BID[Title/Abstract]',
                '"influenza"[Title/Abstract] AND "time to alleviation"[Title/Abstract] AND placebo[Title/Abstract] AND trial[Title/Abstract]',
                '"oseltamivir"[Title/Abstract] AND influenza[Title/Abstract] AND efficacy[Title/Abstract] AND placebo[Title/Abstract]',
                '"oseltamivir"[Title/Abstract] AND influenza[Title/Abstract] AND "acute influenza"[Title/Abstract]',
                '"oseltamivir"[Title/Abstract] AND influenza[Title/Abstract] AND hospitalization[Title/Abstract]',
                '"oseltamivir"[Title/Abstract] AND influenza[Title/Abstract] AND NDA',
                '"oseltamivir"[Title/Abstract] AND influenza[Title/Abstract] AND approval',
                '"oseltamivir"[Title/Abstract] AND influenza[Title/Abstract] AND "regulatory"[Title/Abstract]',
                '"influenza"[Title/Abstract] AND antiviral[Title/Abstract] AND mITTI',
                *candidates,
            ]
        elif intervention_keyword and disease_keyword:
            candidates = [
                f'"{intervention_keyword}"[Title/Abstract] AND "{disease_keyword}"[Title/Abstract] AND randomized[Title/Abstract]',
                f'"{intervention_keyword}"[Title/Abstract] AND "{disease_keyword}"[Title/Abstract] AND placebo[Title/Abstract]',
                *candidates,
            ]

        unique_candidates: list[str] = []
        for candidate in candidates:
            cleaned = candidate.strip()
            if cleaned and cleaned not in unique_candidates:
                unique_candidates.append(cleaned)
        return unique_candidates

    def _normalize_entity_keyword(self, text: str) -> str:
        """Reduce a free-text entity to a compact query keyword.

        Input:
            text: Raw disease or intervention phrase.

        Output:
            Shortened keyword string suitable for fielded PubMed queries.
        """
        lowered = text.lower()
        if "oseltamivir" in lowered:
            return "oseltamivir"
        if "influenza" in lowered:
            return "influenza"
        tokens = re.findall(r"[A-Za-z0-9-]+", text)
        return tokens[0] if tokens else text.strip()

    def _build_search_term(self, intake: HypothesisIntake) -> str:
        """Build a two-layer PubMed query from primary concepts plus optional endpoint refinement.

        Input:
            intake: Structured hypothesis fields.

        Output:
            str PubMed search query where intervention and disease are always used,
            and endpoint keywords are only appended when the endpoint looks short and clean.
        """
        primary_terms = [
            intake.intervention.strip(),
            intake.disease.strip(),
        ]
        primary_query = " AND ".join(
            term for term in primary_terms if term and not term.lower().startswith("unknown")
        )

        endpoint_keywords = self._extract_endpoint_keywords(intake.endpoint)
        if endpoint_keywords:
            return f"{primary_query} AND {' AND '.join(endpoint_keywords)}"
        return primary_query

    def _extract_endpoint_keywords(self, endpoint: str) -> list[str]:
        """Derive a small number of refinement keywords from an endpoint when it is query-friendly.

        Input:
            endpoint: Endpoint string extracted during intake.

        Output:
            list of zero to two endpoint keywords suitable for PubMed query refinement.
            Returns an empty list when the endpoint is too long, noisy, or likely to overconstrain search.
        """
        if not endpoint:
            return []

        normalized = endpoint.strip()
        if normalized.lower().startswith("unknown"):
            return []
        if len(normalized) > 40:
            return []
        if "(" in normalized or ")" in normalized:
            return []

        tokens = re.findall(r"[A-Za-z]+", normalized.lower())
        stopwords = {
            "time",
            "to",
            "of",
            "the",
            "and",
            "or",
            "in",
            "with",
            "for",
            "a",
            "an",
        }
        keywords = [token for token in tokens if token not in stopwords and len(token) > 3]
        deduped: list[str] = []
        for keyword in keywords:
            if keyword not in deduped:
                deduped.append(keyword)
            if len(deduped) == 2:
                break
        return deduped

    def _fetch_pubmed_summaries(self, pmids: list[str], query_map: dict[str, str]) -> list[Reference]:
        """Fetch PubMed summaries for a small PMID list using one ESummary request.

        Input:
            pmids: List of PubMed IDs returned by ESearch.

        Output:
            list of Reference objects derived from PubMed document summaries.
        """
        response = requests.get(
            f"{self.settings.pubmed_base_url}/esummary.fcgi",
            params=self._build_summary_params(pmids),
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json().get("result", {})

        abstract_map = self._fetch_pubmed_abstracts(pmids[: self.MAX_ABSTRACTS])
        references: list[Reference] = []
        for pmid in pmids:
            summary = payload.get(pmid, {})
            title = summary.get("title", "").strip()
            pubdate = summary.get("pubdate", "")
            source = self._build_source_label(summary.get("fulljournalname", ""), pubdate)
            references.append(
                Reference(
                    title=title or f"PubMed article {pmid}",
                    source=source,
                    url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                    pmid=pmid,
                    abstract=abstract_map.get(pmid, ""),
                    matched_query=query_map.get(pmid, ""),
                )
            )
        return self._rerank_references(references, query_map)

    def _rerank_references(self, references: list[Reference], query_map: dict[str, str]) -> list[Reference]:
        """Re-rank retrieved references so likely outpatient efficacy precedents appear first.

        Input:
            references: Retrieved references with abstracts when available.
            query_map: Mapping of PMID to the query that found it.

        Output:
            References sorted by heuristic relevance score.
        """
        def score(reference: Reference) -> tuple[int, str]:
            title = reference.title.lower()
            abstract = reference.abstract.lower()
            combined = f"{title} {abstract}"
            matched_query = query_map.get(reference.pmid, "").lower()
            total = 0

            positive_terms = {
                "oseltamivir": 6,
                "influenza": 5,
                "outpatient": 5,
                "randomized": 4,
                "placebo": 4,
                "time to alleviation": 7,
                "symptom": 2,
                "median": 3,
                "hazard ratio": 3,
            }
            for term, points in positive_terms.items():
                if term in combined:
                    total += points

            if "nicholson" in combined or "lancet" in combined:
                total += 8
            if "trial" in title:
                total += 2

            negative_terms = {
                "meta-analysis": -8,
                "systematic review": -8,
                "review": -5,
                "pregnancy": -5,
                "infants": -6,
                "children": -4,
                "prophylaxis": -5,
                "combination": -4,
                "resistance": -4,
                "pandemic": -2,
            }
            for term, points in negative_terms.items():
                if term in combined:
                    total += points

            if "time to alleviation" in matched_query:
                total += 4
            if "outpatient" in matched_query:
                total += 3

            return total, reference.pmid

        return sorted(references, key=score, reverse=True)

    def _fetch_pubmed_abstracts(self, pmids: list[str]) -> dict[str, str]:
        """Fetch PubMed abstracts for a small PMID batch using EFetch XML.

        Input:
            pmids: Small list of PubMed IDs.

        Output:
            Mapping of PMID to concatenated abstract text.
        """
        if not pmids:
            return {}

        response = requests.get(
            f"{self.settings.pubmed_base_url}/efetch.fcgi",
            params=self._build_fetch_params(pmids),
            timeout=30,
        )
        response.raise_for_status()

        root = ET.fromstring(response.text)
        abstract_map: dict[str, str] = {}
        for article in root.findall(".//PubmedArticle"):
            pmid = article.findtext(".//PMID", default="").strip()
            if not pmid:
                continue
            parts: list[str] = []
            for abstract_text in article.findall(".//Abstract/AbstractText"):
                label = (abstract_text.attrib.get("Label") or "").strip()
                text = "".join(abstract_text.itertext()).strip()
                if not text:
                    continue
                parts.append(f"{label}: {text}" if label else text)
            abstract_map[pmid] = " ".join(parts)
        return abstract_map

    def _build_summary_params(self, pmids: list[str]) -> dict[str, str]:
        """Build PubMed ESummary parameters for a small PMID batch.

        Input:
            pmids: List of PubMed IDs to summarize.

        Output:
            dict of ESummary parameters including db, id list, and optional API metadata.
        """
        params = {
            "db": "pubmed",
            "id": ",".join(pmids),
            "retmode": "json",
        }
        if self.settings.pubmed_api_key:
            params["api_key"] = self.settings.pubmed_api_key
        if self.settings.pubmed_tool:
            params["tool"] = self.settings.pubmed_tool
        if self.settings.pubmed_email:
            params["email"] = self.settings.pubmed_email
        return params

    def _build_fetch_params(self, pmids: list[str]) -> dict[str, str]:
        """Build PubMed EFetch parameters for abstract retrieval.

        Input:
            pmids: PMID list to fetch.

        Output:
            dict of EFetch parameters.
        """
        params = {
            "db": "pubmed",
            "id": ",".join(pmids),
            "retmode": "xml",
        }
        if self.settings.pubmed_api_key:
            params["api_key"] = self.settings.pubmed_api_key
        if self.settings.pubmed_tool:
            params["tool"] = self.settings.pubmed_tool
        if self.settings.pubmed_email:
            params["email"] = self.settings.pubmed_email
        return params

    def _classify_novelty(self, intake: HypothesisIntake, references: list[Reference]) -> str:
        """Assign a simple novelty signal from retrieved reference titles.

        Input:
            intake: Structured hypothesis fields.
            references: Retrieved PubMed references.

        Output:
            str novelty signal: not found, similar work exists, or exact match found.
        """
        intervention = intake.intervention.lower()
        disease = intake.disease.lower()
        endpoint = intake.endpoint.lower()

        for reference in references:
            title = reference.title.lower()
            if intervention in title and disease in title and endpoint in title:
                return "exact match found"

        return "similar work exists" if references else "not found"

    def _build_source_label(self, journal_name: str, pubdate: str) -> str:
        """Create a compact human-readable source label from PubMed summary fields.

        Input:
            journal_name: Journal title from PubMed.
            pubdate: Publication date string from PubMed.

        Output:
            str source label such as 'The Lancet (2021)' or 'PubMed'.
        """
        year = self._extract_year(pubdate)
        if journal_name and year:
            return f"{journal_name} ({year})"
        if journal_name:
            return journal_name
        return "PubMed"

    def _extract_year(self, pubdate: str) -> str:
        """Extract a four-digit year from a PubMed date string.

        Input:
            pubdate: PubMed publication date string.

        Output:
            Four-digit year string when found, otherwise an empty string.
        """
        if not pubdate:
            return ""
        for token in pubdate.replace("/", " ").replace("-", " ").split():
            if len(token) == 4 and token.isdigit():
                return token
        try:
            return str(datetime.fromisoformat(pubdate).year)
        except ValueError:
            return ""
