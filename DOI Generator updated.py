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
USER_AGENT = "digitalconsults31@gmail.com"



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

# ------------ PUT YOUR REFERENCES HERE 

References = [
    "Bok-Rae, K. (2015). Past, present and future of Hallyu (Korean Wave). American International Journal of Contemporary Research, 5(5), 154-160.",
    "Jin, D. Y. (2016). New Korean Wave: Transnational Cultural Power in the Age of Social Media. University of Illinois Press.",
    "Schneider, C. J. (2017). The political economy of regional integration. Annual Review of Political Science, 20, 229-248.",
    "Eisay, A. M. (2025). Global Migration and Cultural Integration: An Anthropological Examination of Transnational Communities. European Journal of Humanistic Studies and Social Dynamics, 13-25.",
    "Bengesser, C., Esser, A., & Steemers, J. (2023). Young Danish audiences and British screen content: A critical reflection on transnational consumption, geo-linguistic regions, and cultural proximity. Nordicom Review, 44(1).",
    "Nye, J. S. (2004). Soft Power: The Means to Success in World Politics. Public Affairs.",
    "Thussu, D. K. (2006). Media on the Move: Global Flow and Contra-Flow. Routledge.",
    "Huat, C. B. (2015). Conceptualizing an East Asian popular culture. In The Inter-Asia Cultural Studies Reader (pp. 115-139). Routledge.",
    "Shin, G. C., & Whitaker, M. D. (2023). The Korean wave before and after a more digital post-pandemic era. In The Korean Wave in a Post-Pandemic World: BTS, Cosmax and Squid Game (pp. 313-409). Singapore: Springer Nature Singapore.",
    "Chua, B. H., & Iwabuchi, K. (Eds.). (2008). East Asian Pop Culture: Analysing the Korean Wave. Hong Kong University Press.",
    "Otmazgin, N. (2018). A new cultural geography of East Asia: Imagining a ‘region’ through popular culture. In The Relevance of Regions in a Globalized World (pp. 79-92). Routledge.",
    "Park, J. S. (2016). The Korean wave: Transnational cultural flows in East Asia. In Korea at the Center: Dynamics of Regionalism in Northeast Asia (pp. 244-256). Routledge.",
    "Lim, L., & Lee, H. K. (Eds.). (2018). Routledge Handbook of Cultural and Creative Industries in Asia (pp. 225-238). London: Routledge.",
    "Bloomberg. (2025, February 21). Anime, manga power Japan’s strategy for soft power influence. https://www.bloomberg.com/news/features/2025-02-21/anime-manga-power-japan-s-strategy-for-soft-power-influence",
    "Felbermayr, G. J., & Toubal, F. (2010). Cultural proximity and trade. European Economic Review, 54(2), 279-293.",
    "Raes, N. (2018). A Pokébalancing Act: The Management of Japanese Cultural 'Odor' in Pokémon. Illinois State University.",
    "Seaborn, K., Kotani, H., & Pennefather, P. (2024). From 'made in' to mukokuseki: Exploring the visual perception of national identity in robots. ACM Transactions on Human-Robot Interaction, 14(1), 1-21.",
    "Lie, J. (2014). K-pop: Popular Music, Cultural Amnesia, and Economic Innovation in South Korea. University of California Press.",
    "Ho, D. (2023). Asian vs. liberal democracy: Identifying the locus of conflict in the Asian values debate. Political Science, 75(2), 165-192.",
    "Thompson, M. R. (2024). What’s Asia got to do with it? 'Asian values' as reactionary culturalism. In The Palgrave Handbook of Political Norms in Southeast Asia (pp. 277-293). Singapore: Springer Nature Singapore.",
    "World Economic Forum. (2020, February 10). 'Parasite' is the first non-English language film to win Best Picture at the Oscars. https://www.weforum.org/stories/2020/02/korea-parasite-historic-oscar-language/",
    "Sánchez-Cacicedo, A. (2014). Power Shifts in Asia: External Involvement in Intra-State Conflicts. In Building States, Building Peace: Global and Regional Involvement in Sri Lanka and Myanmar (pp. 153-172). London: Palgrave Macmillan UK.",
    "The Diplomat. (2024, April 18). When China banned Korean boy bands. https://thediplomat.com/2024/04/when-china-banned-korean-boy-bands/",
    "Ahn, J. H., & Yoon, E. K. (2020). Between Love and Hate: The New Korean Wave, Japanese Female Fans, and Anti-Korean Sentiment in Japan. Journal of Contemporary Eastern Asia, 19(2).",
    "Jin, D. (2016). New Korean Wave: Transnational Cultural Power in the Age of Social Media. University of Illinois Press.",
    "Billboard. (2021, July 14). PSY’s 'Gangnam Style' turns 10: How its video became the first member of YouTube’s billion views club. https://www.billboard.com/music/pop/psy-gangnam-style-10th-anniversary-youtube-billion-views-club-1235115043/",
    "GRAMMY. (2021, March 9). Meet the first-time GRAMMY nominees: BTS. The Recording Academy. https://www.grammy.com/news/bts-interview-2021-grammys-meet-the-first-time-grammy-nominee",
    "Variety. (2021, November 16). 'Squid Game' hits Netflix No. 1 all-time: 1.6 billion hours streamed in four weeks. https://variety.com/2021/digital/news/squid-game-all-time-most-popular-show-netflix-1235113196/",
    "Otmazgin, N. (2018). A new cultural geography of East Asia: Imagining a ‘region’ through popular culture. In The Relevance of Regions in a Globalized World (pp. 79-92). Routledge.",
    "Appadurai, A. (2023). Disjuncture and Difference in the Global Cultural Economy. In Postcolonialism (pp. 1801-1823). Routledge.",
    "Hyeri, P. (2024). Higher image raised Hallyu exports last year to KRW 19.54T. https://www.korea.net/NewsFocus/Business/view?articleId=253159",
    "Kim, H. (2025). Hallyu, the Korean Wave: South Korea's Transition to 'Cultural Powerhouse'. The Journal of Law, Social Justice and Global Development, (28), 16-25.",
    "Jin, D. Y., Yoon, K., & Min, W. (2021). Transnational Hallyu: The Globalization of Korean Digital and Popular Culture. Rowman & Littlefield.",
    "Lee, J. (2010). 'Winter Sonata' Dreams: The Influence of the Korean Wave on Japanese Society.",
    "Iwabuchi, K. (2011). Cultural flows: Japan and East Asia. In Routledge Handbook of Japanese Culture and Society (pp. 263-272). Routledge.",
    "Katrini, E. (2018). Sharing Culture: On Definitions, Values, and Emergence. The Sociological Review, 66(2), 425-446.",
    "Peng, H. P. (2025). Navigating Asian Media: The Impact of Trendy Dramas on Future East Asian Pop Culture Shifts and Global Culture: Clusters of Future Studies: Past and Futures; Technological Trends. In Future of Media in Asia: Artificial Intelligence, Digital Technology and Media Practice (pp. 173-188). Cham: Springer Nature Switzerland.",
    "Wei, C. G. (2022). Asian Culture, Diplomacy and Foreign Relations, Volume I: China (Vol. 13). Brill."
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
