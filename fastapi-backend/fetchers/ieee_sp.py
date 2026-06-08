import requests
from typing import Dict, List, Optional

from core.fetcher_base import BaseFetcher
from core.utils import generate_paper_hash


class IeeeSPFetcher(BaseFetcher):
    BASE_LIST_URL = "https://www.computer.org/csdl/api/v1/graphql"
    GRAPHQL_URL = "https://www.computer.org/csdl/api/v1/graphql"

    def fetch(self, year: int) -> List[Dict]:
        proceeding_id = self._resolve_proceeding_id(year)
        if not proceeding_id:
            return []

        payload = {
            "variables": {
                "proceedingId": proceeding_id,
                "limitResults": 10000,
                "skipResults": 0,
            },
            "query": (
                "query ($proceedingId: String!, $limitResults: Int, $skipResults: Int) {\n"
                "  proceeding: proceeding(proceedingId: $proceedingId) {\n"
                "    id\n"
                "    groupId\n"
                "    acronym\n"
                "    issn\n"
                "    isbn\n"
                "    startDate\n"
                "    endDate\n"
                "    location\n"
                "    website\n"
                "    title\n"
                "    volume\n"
                "    displayVolume\n"
                "    year\n"
                "    __typename\n"
                "  }\n"
                "\n"
                "  articlesByProceeding: articlesByProceedingWithPagination(\n"
                "    proceedingId: $proceedingId\n"
                "    limit: $limitResults\n"
                "    skip: $skipResults\n"
                "  ) {\n"
                "    limit\n"
                "    skipped\n"
                "    totalResults\n"
                "    articleResults {\n"
                "      id\n"
                "      title\n"
                "      normalizedTitle\n"
                "      authors {\n"
                "        fullName\n"
                "        givenName\n"
                "        surname\n"
                "        affiliation\n"
                "        __typename\n"
                "      }\n"
                "      contentType\n"
                "      sectionTitle\n"
                "      abstract\n"
                "      normalizedAbstract\n"
                "      doi\n"
                "      fno\n"
                "      hasPdf\n"
                "      year\n"
                "      __typename\n"
                "    }\n"
                "    __typename\n"
                "  }\n"
                "\n"
                "  proceedingVolumes: proceedingVolumes(proceedingId: $proceedingId) {\n"
                "    id\n"
                "    volume\n"
                "    __typename\n"
                "  }\n"
                "}"
            ),
        }

        response = requests.post(self.GRAPHQL_URL, json=payload)
        response.raise_for_status()
        data = response.json().get("data", {})

        proceeding_meta = data.get("proceeding") or {}
        venue_title = proceeding_meta.get(
            "title") or "IEEE Symposium on Security and Privacy"

        articles = data.get("articlesByProceeding", {}
                            ).get("articleResults") or []

        papers: List[Dict] = []
        for article in articles:
            title = article.get("title") or ""
            if not title:
                continue

            authors = self._extract_authors(article.get("authors") or [])
            if not authors:
                continue

            category = article.get(
                "sectionTitle") or article.get("contentType")
            abstract = article.get("abstract") or article.get(
                "normalizedAbstract")
            doi = (article.get("doi") or "").strip()

            url = f"https://doi.org/{doi}" if doi else None

            papers.append({
                "title": title,
                "authors": authors,
                "category": category,
                "abstract": abstract,
                "url": url,
                "pdf": None,
                "year": self._parse_year(article.get("year")) or year,
                "venue": "IEEE S&P",
                "hash": generate_paper_hash(title, authors),
            })

        return papers

    def _resolve_proceeding_id(self, year: int) -> Optional[str]:
        payload = {
            "variables": {"groupId": "1000646"},
            "query": (
                "query ($groupId: String) {\n"
                "  proceedings(groupId: $groupId) {\n"
                "    id\n"
                "    acronym\n"
                "    title\n"
                "    volume\n"
                "    displayVolume\n"
                "    year\n"
                "    __typename\n"
                "  }\n"
                "}"
            ),
        }

        response = requests.post(self.BASE_LIST_URL, json=payload)
        response.raise_for_status()
        data = response.json().get("data", {})
        proceedings = data.get("proceedings") or []

        target_year = str(year)
        for item in proceedings:
            item_year = str(item.get("year")) if item.get(
                "year") is not None else ""
            if item_year == target_year:
                proceeding_id = item.get("id")
                if proceeding_id:
                    return proceeding_id
        return None

    @staticmethod
    def _extract_authors(authors_payload: List[Dict]) -> List[str]:
        authors: List[str] = []
        for author in authors_payload:
            full_name = (author.get("fullName") or "").strip()
            if full_name:
                authors.append(full_name)
                continue
            given = (author.get("givenName") or "").strip()
            surname = (author.get("surname") or "").strip()
            name_parts = [part for part in (given, surname) if part]
            if name_parts:
                authors.append(" ".join(name_parts))
        return authors

    @staticmethod
    def _parse_year(value: Optional[str]) -> Optional[int]:
        if not value:
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None
