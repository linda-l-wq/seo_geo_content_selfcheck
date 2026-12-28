from pathlib import Path
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from google import genai
from google.genai import errors
import requests
import streamlit as st

st.set_page_config(
    page_title="3mag SEO & GEO Check", page_icon="✅", layout="centered"
)
st.title("SEO- & GEO-Artikel-Check")
st.write(
    "Prüfe Entwürfe oder Live-Artikel gegen eure Redaktions-, SEO- und"
    " GEO-Guidelines."
)

if "APP_PASSWORD" in st.secrets:
    pw = st.text_input("Team-Passwort", type="password")
    if pw != st.secrets["APP_PASSWORD"]:
        st.stop()

DEFAULT_GUIDELINES = """
- Einheitliche Anrede: Du.
- Genau eine H1, logische H2/H3-Struktur.
- Mindestens 2–3 interne Links mit sprechenden Ankertexten.
- Klare W-Fragen und lokale Entitäten (DE/CZ/PL) für GEO.
""".strip()


@st.cache_data(ttl=300)
def load_guidelines() -> str:
    path = Path(__file__).parent / "guidelines.md"
    if path.exists():
        content = path.read_text(encoding="utf-8").strip()
        if content:
            return content
    return DEFAULT_GUIDELINES


def fetch_url_data(url: str):
    headers = {"User-Agent": "Mozilla/5.0 (compatible; 3magSEOCheck/1.0)"}
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()

    title = soup.title.get_text(strip=True) if soup.title else ""
    meta_tag = soup.find("meta", attrs={"name": "description"})
    meta_desc = meta_tag.get("content", "").strip() if meta_tag else ""

    headings = []
    for h in soup.find_all(["h1", "h2", "h3"]):
        text = h.get_text(" ", strip=True)
        if text:
            headings.append(f"{h.name.upper()}: {text}")

    base_domain = urlparse(url).netloc.replace("www.", "")
    internal_links = []
    external_links = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        anchor = a.get_text(" ", strip=True) or "[kein Ankertext]"
        parsed_href = urlparse(href)
        if href.startswith("/") or (
            base_domain and base_domain in parsed_href.netloc
        ):
            internal_links.append(f"{anchor} -> {href}")
        elif href.startswith("http"):
            external_links.append(f"{anchor} -> {href}")

    main = soup.find("article") or soup.find("main") or soup.body
    body_text = main.get_text("\n", strip=True) if main else ""

    return {
        "title": title,
        "meta_desc": meta_desc,
        "headings": headings,
        "internal_links": internal_links[:30],
        "external_links": external_links[:20],
        "body_text": body_text[:12000],
    }


base_guidelines = load_guidelines()
with st.expander("Aktive Redaktions-Guidelines anzeigen"):
    st.markdown(base_guidelines)

mode = st.radio(
    "Was möchtest du prüfen?",
    ["Text / Entwurf einfügen", "Live-URL prüfen"],
    horizontal=True,
)
model_name = st.selectbox(
    "Gemini-Modell",
    ["gemini-3.5-flash-lite", "gemini-2.5-flash"],
    index=0,
)

with st.form("seo_check_form"):
    keyword = st.text_input(
        "Fokus-Keyword / Region (z. B. Veranstaltungen Görlitz)"
    )
    extra_rules = st.text_area(
        "Zusätzliche Vorgaben nur für diesen Check (optional)",
        height=70,
        placeholder="z. B. Fokus auf Familien, Link zu /de/kultur einbauen",
    )

    if mode == "Live-URL prüfen":
        url_input = st.text_input("Artikel-URL (z. B. https://3mag.eu/de/...)")
        title = meta_desc = article_text = ""
    else:
        url_input = ""
        title = st.text_input("Title / Überschrift (H1)")
        meta_desc = st.text_area("Meta-Description (optional)", height=70)
        article_text = st.text_area(
            "Artikel-Text (gerne mit ## H2-Überschriften & [Linktext](URL))",
            height=300,
        )

    submitted = st.form_submit_button("Artikel prüfen")

if submitted:
    if mode == "Live-URL prüfen":
        if not url_input.strip().startswith("http"):
            st.warning("Bitte gib eine gültige URL mit https:// ein.")
            st.stop()
        try:
            data = fetch_url_data(url_input.strip())
        except Exception as e:
            st.error(f"URL konnte nicht geladen werden: {e}")
            st.stop()

        headings_block = "\n".join(data["headings"]) or "Keine H1–H3 gefunden"
        int_links_block = (
            "\n".join(data["internal_links"]) or "Keine internen Links gefunden"
        )
        ext_links_block = (
            "\n".join(data["external_links"]) or "Keine externen Links gefunden"
        )

        with st.expander("Ausgelesene Struktur anzeigen (H1–H3 & Links)"):
            st.markdown(f"**Title:** {data['title'] or 'fehlt'}")
            st.markdown(
                f"**Meta-Description:** {data['meta_desc'] or 'fehlt'}"
            )
            st.markdown(
                "**Überschriften:**\n```text\n" + headings_block + "\n```"
            )
            st.markdown(
                f"**Interne Links ({len(data['internal_links'])}):**\n```text\n"
                + int_links_block
                + "\n```"
            )

        context = f"""
        - URL: {url_input}
        - Title: {data['title']}
        - Meta-Description: {data['meta_desc']}
        - Fokus-Keyword/Region: {keyword}
        - Überschriften (H1–H3):
{headings_block}
        - Interne Links:
{int_links_block}
        - Externe Links:
{ext_links_block}
        - Artikeltext:
{data['body_text']}
        """
    else:
        if not article_text.strip():
            st.warning("Bitte füge zuerst einen Artikel-Text ein.")
            st.stop()
        context = f"""
        - Title/H1: {title}
        - Meta-Description: {meta_desc}
        - Fokus-Keyword/Region: {keyword}
        - Artikeltext:
{article_text[:12000]}
        """

    api_key = st.secrets.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        st.error("GEMINI_API_KEY fehlt in den Streamlit Secrets.")
        st.stop()

    client = genai.Client(api_key=api_key)

    effective_guidelines = base_guidelines
    if extra_rules.strip():
        effective_guidelines += (
            f"\n\n## Zusatzvorgaben für diesen Check\n{extra_rules.strip()}"
        )

    prompt = f"""
    Du bist ein strenger, praxisnaher SEO- und GEO-Redakteur für das Magazin 3mag (Deutschland, Tschechien, Polen).
    Bewerte den Artikel verbindlich gegen die folgenden Guidelines.

    GUIDELINES:
    {effective_guidelines}

    ARTIKELDATEN:
    {context}

    Gliedere dein Feedback in genau diese Punkte:
    1. **Guideline-Ampel (Grün / Gelb / Rot)** + kurze Begründung.
    2. **Verstöße & Abweichungen von den Guidelines** (konkret zitieren, falls etwas nicht passt).
    3. **Überschriften-Struktur (H1–H3)** inkl. Verbesserungsvorschlägen.
    4. **Interne & externe Verlinkung** inkl. konkreter Link-Ideen.
    5. **SEO- & GEO-Optimierung** (inkl. Meta-Description-Vorschlag max. 155 Zeichen).
    """

    try:
        with st.spinner("Prüfe Artikel gegen Guidelines …"):
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
        st.markdown("---")
        st.markdown(response.text)
    except errors.APIError as e:
        st.error(f"Gemini-API-Fehler ({e.code}): {e.message}")
    except Exception as e:
        st.error(f"Unerwarteter Fehler: {e}")
