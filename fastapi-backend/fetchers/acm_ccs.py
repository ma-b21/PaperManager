import requests
from bs4 import BeautifulSoup
import time
import random
import re

from playwright.sync_api import sync_playwright
import time
import random

from core.fetcher_base import BaseFetcher
from core.utils import generate_paper_hash

from typing import Dict, List



def clean_category(s: str) -> str:
    s = re.sub(r"^SESSION:\s+(Session\s+[\d\-]+[A-Za-z]?:)?\s*", "", s)
    s = re.sub(r"\s+I+$", "", s)
    return s.strip()

class ACMCCSFetcher(BaseFetcher):
    BASE_LIST_URL = "https://dl.acm.org/conference/ccs/proceedings"

    def fetch(self, year: int) -> List[Dict]:
        year = str(year)
        res = self._get_proceedings_html(self.BASE_LIST_URL)
        soup = BeautifulSoup(res, "html.parser")
        proceedings = soup.select("li.conference__proceedings")
        year_url = ""
        for proceeding in proceedings:
            a = proceeding.select_one("a")
            if year in a.get_text():
                year_url = "https://dl.acm.org" + a["href"]
                break
        if not year_url:
            print("year error")
            return []
        papers = self._fetch_ccs_proceedings(year_url)
        for paper in papers:
            paper["year"] = year
            paper["venue"] = "ACM CCS"
            paper["hash"] = generate_paper_hash(paper["title"], paper["authors"])
        
        return papers

    def _get_proceedings_html(self, url: str) -> str:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=False,
                args=[
                "--window-position=-32000,-32000",  # 把窗口移到不可见区域
                "--window-size=800,600",
                ],
            )
            context = browser.new_context()
            page = context.new_page()
            page.goto(url, wait_until="domcontentloaded")

            page.wait_for_load_state("networkidle", timeout=600000)

            html = page.content()
            browser.close()
            return html

    def _fetch_ccs_proceedings(self, proceedings_url: str) -> List[Dict]:
        resp = self._get_proceedings_html(proceedings_url)
        soup = BeautifulSoup(resp, "html.parser")

        cate_dois: Dict[str, List] = {}
        for session in soup.select("div.toc__section.accordion-tabbed__tab"):
            session_name = session.select_one("a")
            if not session_name:
                continue
            session_name = session_name.get_text(strip=True).strip("\"")
            inp = session.select_one("input.section--dois")
            if not inp:
                continue
            session_name = clean_category(session_name)
            cate_dois[session_name] = []
            val = inp.get("value")
            if val:
                cate_dois[session_name].extend(val.split(","))

        papers = []

        for category, all_dois in cate_dois.items():
            for idx, doi in enumerate(all_dois, 1):
                paper_url = f"https://dl.acm.org/doi/{doi}"
                try:
                    r = self._get_proceedings_html(paper_url)
                    paper_soup = BeautifulSoup(r, "html.parser")
                    core = paper_soup.select_one("div.core-container")
                    meta_type = core.select_one("div.meta-panel__type").get_text(strip=True)
                    if meta_type != "research-article":
                        print(f"[{idx}/{len(all_dois)} {category}] SKIP For Meta-Type {meta_type.upper()}")
                        continue

                    title = core.select_one("h1").get_text(strip=True).strip("\"")
                    author_list = core.select_one("span.authors")
                    authors = author_list.select("span.dropBlock a[aria-expanded=\"false\"]")
                    authors = [author["title"] for author in authors]
                    authors = ", ".join(authors)

                    abstract = paper_soup.select_one("section#abstract").select_one("div").get_text(strip=True).strip("\"")
                    
                    pdf = core.select_one("a.btn.btn--pdf.red")
                    pdf = pdf["href"] if pdf else None
                    papers.append({
                        "title": title,
                        "authors": authors,
                        "category": category,
                        "abstract": abstract,
                        "url": paper_url,
                        "pdf": pdf,
                        # "year": "2024",
                        # "venue": "Usenix Security",
                        # "hash": generate_paper_hash(title, authors)
                    })

                    print(f"[{idx}/{len(all_dois)} {category}] {title}")
                    # 随机延迟
                    # time.sleep(random.uniform(*delay_range))
                except Exception as e:
                    print(f"Error fetching {doi}: {e}")
                    continue

        return papers


