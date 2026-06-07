import requests
import logging
import re
from difflib import SequenceMatcher
from docx import Document
from typing import Optional, Tuple


TITLE_SIMILARITY_THRESHOLD = 0.90   
YEAR_MATCH_REQUIRED = True
AUTHOR_MATCH_REQUIRED = False
CANDIDATES_TO_CHECK = 5
REQUEST_TIMEOUT = 15



year_re = re.compile(r'\b(19|20)\d{2}\b')
author_year_re = re.compile(r'^(?P<authors>.+?)\s*\(\s*(?P<year>(?:19|20)\d{2})\s*\)')
after_year_title_re = re.compile(r'\)\.\s*(?P<title>[^.]+)')


def extract_metadata_from_reference(ref: str) -> Tuple[Optional[str], Optional[int], Optional[str]]:
    if not ref:
        return None, None, None

    ref = ref.strip()
    year = None
    first_author_family = None
    title = None

    # Extract year
    ymatch = year_re.search(ref)
    if ymatch:
        year = int(ymatch.group(0))

    # Extract authors + first author family
    aym = author_year_re.search(ref)
    if aym:
        authors_str = aym.group('authors')
        first_author_segment = authors_str.split(',')[0].strip()
        first_author_family = first_author_segment.split()[-1]

    # Extract title
    tym = after_year_title_re.search(ref)
    if tym:
        title = tym.group('title').strip()

    return title, year, first_author_family

# ------------ TITLE SIMILARITY -----------------------
def title_similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()

# ------------ STRICT DOI FINDER -----------------------
def find_doi_strict(reference_string: str) -> Optional[str]:
    if not reference_string.strip():
        return None

    title, year, first_author = extract_metadata_from_reference(reference_string)

    # If no title extracted, fall back to whole reference
    query_title = title if title else reference_string

    base_url = "https://api.crossref.org/works"
    headers = {"User-Agent": USER_AGENT}
    params = {
        "query.title": query_title,
        "rows": CANDIDATES_TO_CHECK
    }

    try:
        resp = requests.get(base_url, params=params, headers=headers, timeout=REQUEST_TIMEOUT)
        resp.raise_for_status()

        data = resp.json()
        items = data.get("message", {}).get("items", [])

        for item in items:
            # Candidate title
            cand_titles = item.get("title", [])
            cand_title = cand_titles[0] if cand_titles else ""

            # Title similarity
            sim = title_similarity(query_title, cand_title)
            if sim < TITLE_SIMILARITY_THRESHOLD:
                continue  # fail

            # Year check
            cand_year = None
            if "issued" in item and item["issued"].get("date-parts"):
                cand_year = item["issued"]["date-parts"][0][0]

            if YEAR_MATCH_REQUIRED and year and cand_year and cand_year != year:
                continue

            # Author check (optional)
            if AUTHOR_MATCH_REQUIRED:
                cand_first_author = None
                if item.get("author"):
                    cand_first_author = item["author"][0].get("family")

                if cand_first_author and first_author:
                    if first_author.lower() not in cand_first_author.lower():
                        continue

            # If all checks passed → return DOI
            return item.get("DOI")

        return None

    except Exception as e:
        print(f"Error: {e}")
        return None

# ------------ PUT YOUR REFERENCES HERE -----------------
References = [
    "Lepore, D. (2024). Intermediaries in innovation systems: match or mismatch?. Journal of the Knowledge Economy, 15(3), 12678-12708.",
    "Zheng, X., & Cai, Y. (2022). Transforming innovation systems into innovation ecosystems: The role of public policy. Sustainability, 14(12), 7520.",
    "Dobni, C. B., Stolworthy, J., Wilson, G. A., Case, T., & Keating, J. P. (2025). Innovation culture, technology transfer & performance: An empirical examination of the US Department of Energy National Laboratories. The Journal of Technology Transfer, 1-16.",
    "Pandey, R., Agarwal, A., & Mazumdar, S. (2025). Strategies for Technology Transfer of Intellectual Property Rights in Academic Institutions. Journal of Intellectual Property Rights (JIPR), 30(5), 640-649.",
    "Hernández Fernández, F. (2026). Technology Transfer in the Health Sector: Between Voluntary Licenses and Competition. In Geopolitical Risks and Geoeconomics in International Economic Law: Asian Perspectives and Beyond (pp. 339-360). Singapore: Springer Nature Singapore.",
    "McGIVERN, L. A. U. R. E. N. (2023). Trade‐related aspects of intellectual property rights flexibilities and public health: implementation of compulsory licensing provisions into national patent legislation. The Milbank Quarterly, 101(4), 1280-1303.",
    "Kabirigi, M., Abbasiharofteh, M., Sun, Z., & Hermans, F. (2022). The importance of proximity dimensions in agricultural knowledge and innovation systems: The case of banana disease management in Rwanda. Agricultural Systems, 202, 103465.",
    "Rocha, A. (2023). UNIVERSITY TECHNOLOGY TRANSFER: FROM THE INVENTION DISCLOSURE TO THE LICENSING AGREEMENT. Transfer Technológií Bulletin, (2), 22-34.",
    "Akinseesin, O. O. (2025). The Implications Of Introducing Sustainability And Climate Change As Grounds For Compulsory Licensing Under The World Trade Organization (WTO) Trade Related Intellectual Property (TRIPS) Agreement.",
    "Huang, X. (2025). Technology Transfer in Higher Education (Doctoral dissertation, Budapesti Corvinus Egyetem).",
    "Cheng, W. (2022). Intellectual property and international clean technology diffusion: pathways and prospects. Asian Journal of International Law, 12(2), 370-402.",
    "Liang, H. W., Chu, Y. C., & Han, T. H. (2023). Fortifying health care intellectual property transactions with blockchain. Journal of Medical Internet Research, 25, e44578.",
    "Lepore, D. (2024). Intermediaries in innovation systems: match or mismatch?. Journal of the Knowledge Economy, 15(3), 12678-12708.",
    "Alemán-D'az, A. Y. (2023). Motivations guiding public research funding in science, technology and innovation (STI) policy: a synthesis. In Handbook of Public Funding of Research (pp. 38-54). Edward Elgar Publishing.",
    "Murray, S. (2026). The Impact of Embedding Knowledge Exchange on Small and Medium-Sized Enterprises (SMEs) (Doctoral dissertation, University of Hertfordshire).",
    "Odei, S. A., & Hamplová, E. (2022). Innovations in small businesses: do public procurement contracts and intellectual property rights matter?. Heliyon, 8(9).",
    "Rosli, A., & Cacciolatti, L. (2022). The role of universities in the development of the local knowledge base: supporting innovation ecosystems through skills development and entrepreneurship. International Journal of Intellectual Property Management, 12(1), 64-87.",
    "Bolo, M. (2025). A Research Commercialization and Technology Transfer Framework.",
    "SARKI, U. A., OGAH, A., & OGAH, A. (2025). SMART TECHNOLOGIES AND URBAN INFRASTRUCTURE EFFICIENCY AS DRIVERS OF SUSTAINABLE DEVELOPMENT IN LAFIA METROPOLIS, NIGERIA. International Journal of Earth Design and Innovation Research.",
    "Pandey, R., Agarwal, A., & Mazumdar, S. (2025). Strategies for Technology Transfer of Intellectual Property Rights in Academic Institutions. Journal of Intellectual Property Rights (JIPR), 30(5), 640-649.",
    "Stanciu, I. T., & Lupasco, A. (2025). The Impact of Compulsory Licensing on Access to Life-saving Medicines in Low-income Countries under the WTO’s TRIPS Agreement.",
    "Cheng, W. (2022). Intellectual property and international clean technology diffusion: pathways and prospects. Asian Journal of International Law, 12(2), 370-402.",
    "Fernández, F. H. (2025). Technology transfer under the TRIPS agreement: a comeback to address global crises. In European Yearbook of International Economic Law 2024 (pp. 61-86). Cham: Springer Nature Switzerland.",
    "Boronat, A. (2024). IPCEI: a market design tool for pro-competitive industrial policies in Europe?. Journal of European Competition Law & Practice, 15(8), 526-536.",
    "Gilbert, R. J. (2022). Innovation matters: competition policy for the high-technology economy. MIT press.",
    "Jamali, H. R. (2024). Navigating intellectual property (IP): A comparative analysis of Australian universities’ IP policies. Plos one, 19(5), e0304647.",
    "Sattiraju, V., Ligade, V. S., Muragundi, P., Pandey, R., & Janodia, M. D. (2023). National and higher education institutions (HEIs) IP policies: comparison of Indian HEIs’ IP policies from a global perspective. Journal of the Knowledge Economy, 14(2), 1979-2006.",
    "Tkeshelashvili, K., Dutt, P. K., & Gurgenidze, M. (2024). Commercialisation of Intellectual Property: A Comparative Analysis of Georgia and Estonia. TalTech Journal of European Studies, 14(1)."
]
# ------------ PROCESS REFERENCES & EXPORT DOCX ----------

doc = Document()

for ref in References:
    doi = find_doi_strict(ref)

    if doi:
        msg = f"{ref}\nDOI: {doi}"
        print(msg)
        doc.add_paragraph(msg)
    else:
        msg = f"{ref}\nDOI not found (strict)"
        print(msg)
        doc.add_paragraph(msg)

doc.save("REFDOI_strict.docx")

print("DONE — Strict DOI search complete.")
