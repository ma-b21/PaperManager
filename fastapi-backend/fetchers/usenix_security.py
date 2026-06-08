import requests
from bs4 import BeautifulSoup
from typing import List, Dict

from core.fetcher_base import BaseFetcher
from core.utils import generate_paper_hash

import re

def clean_category(s: str) -> str:
    s = re.sub(r"\b(\d+)\s*:", ":", s)

    s = re.sub(r"\bTrack\s*\d+\s*$", "", s)

    s = re.sub(r"\b\d+\s*$", "", s)
    return s.strip()

class UsenixSecurityFetcher(BaseFetcher):
    BASE_URL = "https://www.usenix.org/conference/usenixsecurity{year}/technical-sessions"

    def fetch(self, year: int) -> List[Dict]:
        or_year = year
        year = str(year)[2:]
        url = self.BASE_URL.format(year=year)
        resp = requests.get(url)
        soup = BeautifulSoup(resp.text, "html.parser")

        papers = []
        for category_tag in soup.select("article.node-session"):
            category = category_tag.select_one("h2").get_text(strip=True)
            category = clean_category(category)
            for div in category_tag.select("article.node-paper"):
                title = div.select_one("h2").get_text(strip=True)
                authors = div.select(".field-name-field-presented-by, .field-name-field-paper-people-text")
                if not authors:
                    continue
                abstract = div.select(".field-name-field-paper-description-long")[0].get_text()
                authors = authors[0].get_text()
                link_tag = div.select_one("h2 a")
                link = "https://www.usenix.org" + link_tag["href"] if link_tag else None
                pdf = f"https://www.usenix.org/system/files/usenixsecurity{year}-{link_tag["href"].split("/")[-1]}.pdf"\
                    if link_tag else None

                papers.append({
                    "title": title,
                    "authors": authors,
                    "category": category,
                    "abstract": abstract,
                    "url": link,
                    "pdf": pdf,
                    "year": or_year,
                    "venue": "Usenix Security",
                    "hash": generate_paper_hash(title, authors)
                })
        return papers
