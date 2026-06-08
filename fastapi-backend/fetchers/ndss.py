import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Optional

from core.fetcher_base import BaseFetcher
from core.utils import generate_paper_hash

import re


def clean_category(s: str) -> str:
    s = re.sub(r"^Session\s+\d+[A-Za-z]?:\s*", "", s)
    s = re.sub(r"\d", "", s)
    return s.strip()


class NDSSFetcher(BaseFetcher):
    BASE_LIST_URL1 = "https://www.ndss-symposium.org/ndss-program/symposium-{year}/"
    BASE_LIST_URL2 = "https://www.ndss-symposium.org/ndss-program/ndss-{year}/"
    BASE_LIST_URL3 = "https://www.ndss-symposium.org/ndss-program/{year}-program/"

    def fetch(self, year: int) -> List[Dict]:
        if year >= 2023:
            url = self.BASE_LIST_URL1
        elif year < 2021:
            url = self.BASE_LIST_URL3
        else:
            url = self.BASE_LIST_URL2
        year = str(year)
        url = url.format(year=year)
        resp = requests.get(url)
        soup = BeautifulSoup(resp.text, "html.parser")
        
        papers = []
        for session_tag in soup.select("a.list-group-item.list-group-item-warning.card-subheading-session"):
            session_name = session_tag.select_one("div.col-5")
            if not session_name:
                continue
            session_name = session_name.find("strong")
            if not session_name:
                continue
            session_name = list(session_name.stripped_strings)[0]
            category = clean_category(session_name)

            paper_list = session_tag.find_next("ul")
            for paper in paper_list.select("li.list-group-item"):
                rows = paper.select("div.row")
                abstract = rows[1].get_text(strip=True)

                pdf = rows[0].select_one("div.buttons-col a.btn.btn-light.btn-sm")
                pdf = pdf["href"] if pdf else None

                title_tag = rows[0].find("strong")
                title = title_tag.get_text(strip=True)
                link = title_tag.find("a")
                link = link["href"] if link else None

                authors = rows[0].find("i").get_text(strip=True)

                papers.append({
                    "title": title,
                    "authors": authors,
                    "category": category,
                    "abstract": abstract,
                    "url": link,
                    "pdf": pdf,
                    "year": year,
                    "venue": "NDSS",
                    "hash": generate_paper_hash(title, authors)
                })
        
        return papers