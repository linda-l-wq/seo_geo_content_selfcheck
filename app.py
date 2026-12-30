from pathlib import Path
import re
import time
import traceback
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from docx import Document
from google import genai
from google.genai import errors
import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="3mag SEO & GEO Check",
    page_icon="✅",
    layout="centered",
)

UI_TEXTS = {
    "de": {
        "title": "SEO- & GEO-Artikel-Check",
        "subtitle": (
            "Prüfe Entwürfe oder Live-Artikel gegen Überschriften, interne"
            " Links, Bilder, SEO und GEO."
        ),
        "password_label": "Team-Passwort",
        "mode_label": "Was möchtest du prüfen?",
        "mode_text": "Text / Entwurf einfügen",
        "mode_url": "Live-URL prüfen",
        "keyword_label": "Fokus-Keyword / Region (z. B. Veranstaltungen Görlitz)",
        "extra_rules_label": (
            "Zusätzliche Vorgaben nur für diesen Check (optional)"
        ),
        "extra_rules_placeholder": (
            "z. B. Fokus auf Familien, Link zu Kategorie einbauen"
        ),
        "url_label": "Artikel-URL (z. B. https://3mag.eu/de/...)",
        "meta_label": "Meta-Description (optional)",
        "upload_label": (
            "Optional: Word-Entwurf (.docx) oder HTML/Markdown hochladen"
        ),
        "rich_editor_label": (
            "Formatierter Editor (Text aus Word/Docs/CMS einfügen – vor dem"
            " Prüfen auf „Inhalt für Prüfung übernehmen“ klicken)"
        ),
        "editor_button": "Inhalt für Prüfung übernehmen",
        "editor_applied": "Übernommen.",
        "editor_empty": "Editor ist leer.",
        "submit": "Artikel prüfen",
        "url_warning": "Bitte gib eine gültige URL mit https:// ein.",
        "url_error": "URL konnte nicht geladen werden",
        "text_warning": (
            "Bitte füge zuerst einen Artikel-Text ein (oder lade eine Datei"
            " hoch) und klicke im Editor auf „Inhalt für Prüfung"
            " übernehmen“."
        ),
        "missing_key": "GEMINI_API_KEY fehlt in den Streamlit Secrets.",
        "spinner": "Prüfe Artikel …",
        "expander_title": (
            "Ausgelesene Struktur anzeigen (H1–H6, Autor, Bilder & Links)"
        ),
        "label_title": "Title",
        "label_meta": "Meta-Description",
        "label_author": "Autor",
        "label_headings": "Überschriften",
        "label_all_headings": "Alle Überschriften auf der Seite",
        "label_internal_links": "Interne Links",
        "label_images": "Bilder",
        "alt_missing": "ALT: FEHLT!",
        "not_found": "Nicht gefunden",
        "author_schema_suffix": "aus Schema/JSON-LD",
        "author_draft_missing": (
            "Nicht separat angegeben (falls im Text kein Autor steht, als"
            " fehlend anmerken)"
        ),
        "output_lang": "Deutsch",
        "sections": [
            "1. Ampel (Grün / Gelb / Rot) + kurze Begründung",
            (
                "2. Kritische Verstöße (nur was absolut nicht stimmt – konkret"
                " zitieren, inkl. Entitäten, semantischem Rauschen, Bildern &"
                " Autorenprofil)"
            ),
            "3. Überschriften-Struktur (H1–H4) inkl. Verbesserungsvorschlägen",
            "4. Interne & externe Verlinkung inkl. konkreter Link-Ideen",
            (
                "5. SEO- & GEO-Optimierung (inkl. Meta-Description-Vorschlag"
                " max. 155 Zeichen)"
            ),
        ],
    },
    "cs": {
        "title": "SEO a GEO kontrola článku",
        "subtitle": (
            "Zkontrolujte koncepty nebo živé články (nadpisy, interní odkazy,"
            " obrázky, SEO a GEO)."
        ),
        "password_label": "Týmové heslo",
        "mode_label": "Co chcete zkontrolovat?",
        "mode_text": "Vložit text / koncept",
        "mode_url": "Zkontrolovat URL",
        "keyword_label": "Hlavní klíčové slovo / region (např. akce Liberec)",
        "extra_rules_label": "Doplňující pokyny jen pro tuto kontrolu (volitelné)",
        "extra_rules_placeholder": "např. zaměření na rodiny, doplnit odkaz",
        "url_label": "URL článku (např. https://3mag.eu/cs/...)",
        "meta_label": "Meta description (volitelné)",
        "upload_label": (
            "Volitelné: Nahrát koncept z Wordu (.docx) nebo HTML/Markdown"
        ),
        "rich_editor_label": (
            "Formátovaný editor (vložte text a před kontrolou klikněte na"
            " „Převzít obsah ke kontrole“)"
        ),
        "editor_button": "Převzít obsah ke kontrole",
        "editor_applied": "Převzato.",
        "editor_empty": "Editor je prázdný.",
        "submit": "Zkontrolovat článek",
        "url_warning": "Zadejte prosím platnou URL začínající na https://.",
        "url_error": "URL se nepodařilo načíst",
        "text_warning": (
            "Nejprve prosím vložte text článku nebo nahrajte soubor a v"
            " editoru klikněte na „Převzít obsah ke kontrole“."
        ),
        "missing_key": "V Streamlit Secrets chybí GEMINI_API_KEY.",
        "spinner": "Kontroluji článek …",
        "expander_title": (
            "Zobrazit načtenou strukturu (H1–H6, autor, obrázky a odkazy)"
        ),
        "label_title": "Title",
        "label_meta": "Meta description",
        "label_author": "Autor",
        "label_headings": "Nadpisy",
        "label_all_headings": "Všechny nadpisy na stránce",
        "label_internal_links": "Interní odkazy",
        "label_images": "Obrázky",
        "alt_missing": "ALT: CHYBÍ!",
        "not_found": "Nenalezeno",
        "author_schema_suffix": "ze Schema/JSON-LD",
        "author_draft_missing": (
            "Neuvedeno samostatně (pokud v textu autor chybí, upozornit na to)"
        ),
        "output_lang": "češtině",
        "sections": [
            "1. Semafor (Zelená / Žlutá / Červená) + stručné zdůvodnění",
            (
                "2. Kritické chyby (jen to, co je zásadně špatně – konkrétně"
                " citovat, vč. entit, sémantického šumu, obrázků a autora)"
            ),
            "3. Struktura nadpisů (H1–H4) vč. návrhů na zlepšení",
            "4. Interní a externí prolinkování vč. konkrétních tipů na odkazy",
            (
                "5. SEO a GEO optimalizace (vč. návrhu Meta description max."
                " 155 znaků)"
            ),
        ],
    },
    "pl": {
        "title": "Kontrola SEO i GEO artykułu",
        "subtitle": (
            "Sprawdź szkice lub opublikowane artykuły pod kątem nagłówków,"
            " linków wewnętrznych, obrazów, SEO i GEO."
        ),
        "password_label": "Hasło zespołu",
        "mode_label": "Co chcesz sprawdzić?",
        "mode_text": "Wklej tekst / szkic",
        "mode_url": "Sprawdź URL",
        "keyword_label": "Słowo kluczowe / region (np. wydarzenia Zgorzelec)",
        "extra_rules_label": (
            "Dodatkowe wytyczne tylko dla tego sprawdzenia (opcjonalnie)"
        ),
        "extra_rules_placeholder": "np. nacisk na rodziny, dodaj link",
        "url_label": "Adres URL artykułu (np. https://3mag.eu/pl/...)",
        "meta_label": "Meta description (opcjonalnie)",
        "upload_label": (
            "Opcjonalnie: prześlij szkic Word (.docx) lub HTML/Markdown"
        ),
        "rich_editor_label": (
            "Edytor formatowania (wklej tekst i przed sprawdzeniem kliknij"
            " „Przekaż treść do sprawdzenia”)"
        ),
        "editor_button": "Przekaż treść do sprawdzenia",
        "editor_applied": "Przekazano.",
        "editor_empty": "Edytor jest pusty.",
        "submit": "Sprawdź artykuł",
        "url_warning": "Podaj poprawny adres URL zaczynający się od https://.",
        "url_error": "Nie udało się pobrać adresu URL",
        "text_warning": (
            "Najpierw wklej tekst artykułu lub prześlij plik i kliknij w"
            " edytorze „Przekaż treść do sprawdzenia”."
        ),
        "missing_key": "Brak GEMINI_API_KEY w Streamlit Secrets.",
        "spinner": "Sprawdzam artykuł …",
        "expander_title": (
            "Pokaż odczytaną strukturę (H1–H6, autor, obrazy i linki)"
        ),
        "label_title": "Title",
        "label_meta": "Meta description",
        "label_author": "Autor",
        "label_headings": "Nagłówki",
        "label_all_headings": "Wszystkie nagłówki na stronie",
        "label_internal_links": "Linki wewnętrzne",
        "label_images": "Obrazy",
        "alt_missing": "ALT: BRAK!",
        "not_found": "Nie znaleziono",
        "author_schema_suffix": "ze Schema/JSON-LD",
        "author_draft_missing": (
            "Nie podano osobno (jeśli w tekście brak autora, wskaż to jako"
            " brak)"
        ),
        "output_lang": "polsku",
        "sections": [
            "1. Ocena (Zielona / Żółta / Czerwona) + krótkie uzasadnienie",
            (
                "2. Krytyczne błędy (tylko to, co jest całkowicie błędne –"
                " cytować, w tym encje, szum, obrazy i autor)"
            ),
            "3. Struktura nagłówków (H1–H4) wraz z propozycjami poprawek",
            (
                "4. Linkowanie wewnętrzne i zewnętrzne wraz z konkretnymi"
                " pomysłami"
            ),
            (
                "5. Optymalizacja SEO i GEO (w tym propozycja Meta description"
                " maks. 155 znaków)"
            ),
        ],
    },
    "en": {
        "title": "SEO & GEO Article Check",
        "subtitle": (
            "Check drafts or live articles for headings, internal links,"
            " images, SEO, and GEO."
        ),
        "password_label": "Team password",
        "mode_label": "What would you like to check?",
        "mode_text": "Paste text / draft",
        "mode_url": "Check live URL",
        "keyword_label": "Focus keyword / region (e.g. events Görlitz)",
        "extra_rules_label": "Additional rules for this check only (optional)",
        "extra_rules_placeholder": (
            "e.g. focus on families, add link to category"
        ),
        "url_label": "Article URL (e.g. https://3mag.eu/en/...)",
        "meta_label": "Meta description (optional)",
        "upload_label": (
            "Optional: Upload Word draft (.docx) or HTML/Markdown"
        ),
        "rich_editor_label": (
            "Rich-text editor (paste text and click “Use content for check”"
            " before checking)"
        ),
        "editor_button": "Use content for check",
        "editor_applied": "Applied.",
        "editor_empty": "Editor is empty.",
        "submit": "Check article",
        "url_warning": "Please enter a valid URL starting with https://.",
        "url_error": "Could not load URL",
        "text_warning": (
            "Please paste an article text or upload a file first and click"
            " “Use content for check” in the editor."
        ),
        "missing_key": "GEMINI_API_KEY is missing in Streamlit Secrets.",
        "spinner": "Checking article …",
        "expander_title": (
            "Show extracted structure (H1–H6, author, images & links)"
        ),
        "label_title": "Title",
        "label_meta": "Meta description",
        "label_author": "Author",
        "label_headings": "Headings",
        "label_all_headings": "All headings on page",
        "label_internal_links": "Internal links",
        "label_images": "Images",
        "alt_missing": "ALT: MISSING!",
        "not_found": "Not found",
        "author_schema_suffix": "from Schema/JSON-LD",
        "author_draft_missing": (
            "Not provided separately (if missing in the text, flag it as"
            " missing)"
        ),
        "output_lang": "English",
        "sections": [
            "1. Traffic Light (Green / Yellow / Red) + brief rationale",
            (
                "2. Critical Issues (only what is fundamentally broken – quote"
                " specifically, incl. entities, noise, images & author)"
            ),
            "3. Heading Structure (H1–H4) incl. improvement suggestions",
            "4. Internal & External Linking incl. concrete link ideas",
            (
                "5. SEO & GEO Optimization (incl. Meta description suggestion"
                " max. 155 characters)"
            ),
        ],
    },
}

DEFAULT_GUIDELINES = """
- Einheitliche, zielgruppengerechte Anrede ohne Mischmasch.
- Genau eine H1, logische H2/H3/H4-Hierarchie.
- Mindestens 2–3 interne Links mit sprechenden Ankertexten (kein „mehr lesen“).
- Klare W-Fragen, präzise lokale Entitäten (DE/CZ/PL) und kein semantisches Rauschen für GEO.
- Autorenname bzw. Autorenprofil für E-E-A-T pflegen.
- Bilder mit Alt-Text und sprechenden Dateinamen.
- Keine Tippfehler oder unnatürlichen Übersetzungen.
""".strip()

_quill_component = components.declare_component(
    "quill_editor",
    path=str(Path(__file__).parent / "quill_component"),
)

lang = st.sidebar.selectbox(
    "Sprache / Jazyk / Język / Language",
    options=["de", "cs", "pl", "en"],
    format_func=lambda x: {
        "de": "Deutsch (DE)",
        "cs": "Čeština (CS)",
        "pl": "Polski (PL)",
        "en": "English (EN)",
    }[x],
    index=0,
)
t = UI_TEXTS[lang]

st.title(t["title"])
st.write(t["subtitle"])

if "APP_PASSWORD" in st.secrets:
    pw = st.text_input(t["password_label"], type="password")
    if pw != st.secrets["APP_PASSWORD"]:
        st.stop()


@st.cache_data(ttl=300)
def load_guidelines(lang_code: str) -> str:
    base_dir = Path(__file__).parent
    candidates = [
        base_dir / f"guidelines.{lang_code}.md",
        base_dir / "guidelines.md",
    ]
    for path in candidates:
        if path.exists():
            content = path.read_text(encoding="utf-8").strip()
            if content:
                return content
    return DEFAULT_GUIDELINES


def parse_docx(uploaded_file) -> str:
    doc = Document(uploaded_file)
    lines = []
    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue
        style = p.style.name.lower() if p.style and p.style.name else ""
        if "heading 1" in style or "überschrift 1" in style:
            lines.append(f"# {text}")
        elif "heading 2" in style or "überschrift 2" in style:
            lines.append(f"## {text}")
        elif "heading 3" in style or "überschrift 3" in style:
            lines.append(f"### {text}")
        else:
            lines.append(text)
    return "\n\n".join(lines)


def _decode_response_html(resp: requests.Response) -> str:
    content_type = (resp.headers.get("Content-Type") or "").lower()
    charset_match = re.search(r"charset=([^\s;]+)", content_type)
    if charset_match:
        resp.encoding = charset_match.group(1).strip("\"'")
    else:
        head_bytes = resp.content[:4096]
        meta_match = re.search(
            rb'<meta[^>]+charset=["\']?([a-zA-Z0-9_-]+)',
            head_bytes,
            re.IGNORECASE,
        )
        if meta_match:
            resp.encoding = meta_match.group(1).decode("ascii", errors="ignore")
        elif resp.apparent_encoding:
            resp.encoding = resp.apparent_encoding
        else:
            resp.encoding = "utf-8"
    return resp.content.decode(resp.encoding or "utf-8", errors="replace")


def _class_str(el) -> str:
    raw = el.attrs.get("class") if getattr(el, "attrs", None) else None
    if isinstance(raw, list):
        return " ".join(str(x) for x in raw).lower()
    return str(raw or "").lower()


def fetch_url_data(url: str, texts: dict):
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; 3magSEOCheck/1.0)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
    }
    resp = requests.get(
        url,
        headers=headers,
        timeout=15,
        allow_redirects=True,
    )
    resp.raise_for_status()
    html_text = _decode_response_html(resp)
    soup = BeautifulSoup(html_text, "html.parser")

    author_info = texts["not_found"]
    meta_author = soup.find("meta", attrs={"name": "author"})
    if meta_author and (meta_author.get("content") or "").strip():
        author_info = (meta_author.get("content") or "").strip()
    else:
        for script in soup.find_all("script", type="application/ld+json"):
            script_text = script.string or script.get_text() or ""
            if '"author"' in script_text.lower():
                match = re.search(
                    r'"author"\s*:\s*\{[^}]*"name"\s*:\s*"([^"]+)"',
                    script_text,
                )
                if match:
                    author_info = (
                        f"{match.group(1)} ({texts['author_schema_suffix']})"
                    )
                    break

    for tag in soup.find_all(["script", "style", "noscript", "svg"]):
        tag.decompose()

    if author_info == texts["not_found"]:
        author_el = soup.find(
            class_=lambda c: c
            and any(
                k in (
                    " ".join(c).lower()
                    if isinstance(c, list)
                    else str(c).lower()
                )
                for k in ["author", "byline", "autor"]
            )
        )
        if author_el:
            author_text = author_el.get_text(" ", strip=True)
            if author_text:
                author_info = author_text[:120]

    title = soup.title.get_text(strip=True) if soup.title else ""
    meta_tag = soup.find("meta", attrs={"name": "description"})
    meta_desc = (meta_tag.get("content") or "").strip() if meta_tag else ""

    # Kandidaten sammeln: NICHT blind den ersten <article> nehmen (kann Teaser-Karte sein)
    candidates = []
    for sel in [
        soup.find_all("article"),
        soup.find_all("main"),
        soup.find_all(attrs={"role": "main"}),
        soup.find_all(
            class_=lambda c: c
            and any(
                k in (
                    " ".join(c).lower()
                    if isinstance(c, list)
                    else str(c).lower()
                )
                for k in [
                    "entry-content",
                    "post-content",
                    "article-content",
                    "article-body",
                    "prose",
                ]
            )
        ),
    ]:
        candidates.extend(sel)
    if soup.body:
        candidates.append(soup.body)

    content_root = soup.body
    best_score = -1
    for c in candidates:
        if c is None:
            continue
        text_len = len(re.sub(r"\s+", " ", c.get_text(" ", strip=True)))
        h_count = len(c.find_all(["h1", "h2", "h3", "h4"]))
        cls = _class_str(c)
        teaser_penalty = (
            0.25
            if any(k in cls for k in ["related", "teaser", "card", "grid"])
            else 1.0
        )
        score = (text_len + (h_count * 250)) * teaser_penalty
        if h_count > 0 and score > best_score:
            content_root = c
            best_score = score

    headings = []
    seen_headings = set()
    if content_root:
        for h in content_root.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
            text = re.sub(r"\s+", " ", h.get_text(" ", strip=True)).strip()
            key = (h.name.upper(), text)
            if text and key not in seen_headings:
                seen_headings.add(key)
                headings.append(f"{h.name.upper()}: {text}")

    # Alle Überschriften auf der gesamten Seite (für Diagnose & Vollständigkeit)
    all_headings = []
    seen_all = set()
    content_descendants = set(content_root.descendants) if content_root else set()
    if soup.body:
        for h in soup.body.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
            text = re.sub(r"\s+", " ", h.get_text(" ", strip=True)).strip()
            key = (h.name.upper(), text)
            if text and key not in seen_all:
                seen_all.add(key)
                loc = "in content" if h in content_descendants else "outside"
                all_headings.append(f"{h.name.upper()} [{loc}]: {text}")

    heading_counts = {
        tag: sum(1 for item in headings if item.startswith(f"{tag}:"))
        for tag in ["H1", "H2", "H3", "H4"]
    }

    base_domain = urlparse(url).netloc.replace("www.", "")
    internal_links = []
    external_links = []
    seen_links = set()
    if content_root:
        for a in content_root.find_all("a", href=True):
            href = (a.get("href") or "").strip()
            if not href or href.startswith(
                ("#", "mailto:", "tel:", "javascript:")
            ):
                continue
            abs_href = urljoin(url, href)
            anchor = (
                re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
                or "[no anchor]"
            )
            if abs_href in seen_links:
                continue
            seen_links.add(abs_href)
            parsed_href = urlparse(abs_href)
            link_domain = parsed_href.netloc.replace("www.", "")
            if base_domain and base_domain in link_domain:
                internal_links.append(f"{anchor} -> {abs_href}")
            elif abs_href.startswith("http"):
                external_links.append(f"{anchor} -> {abs_href}")

    images = []
    seen_images = set()
    img_root = content_root or soup.body
    if img_root:
        for img in img_root.find_all("img"):
            src = (
                img.get("src")
                or img.get("data-src")
                or img.get("data-lazy-src")
                or img.get("data-original")
                or ""
            ).strip()
            if not src and img.get("srcset"):
                src = img.get("srcset").split(",")[0].strip().split(" ")[0]
            if not src or src.startswith("data:image/svg+xml"):
                continue
            abs_src = urljoin(url, src)
            if abs_src in seen_images:
                continue
            seen_images.add(abs_src)
            alt = re.sub(r"\s+", " ", (img.get("alt") or "")).strip()
            filename = urlparse(abs_src).path.split("/")[-1] or abs_src
            alt_status = f"ALT: '{alt}'" if alt else texts["alt_missing"]
            images.append(f"{filename} ({alt_status})")

    full_body_text = (
        content_root.get_text("\n", strip=True) if content_root else ""
    )
    full_body_text = re.sub(r"\n{3,}", "\n\n", full_body_text)
    word_count = len(re.findall(r"\b\w+\b", full_body_text))

    return {
        "title": title,
        "meta_desc": meta_desc,
        "author": author_info,
        "headings": headings,
        "all_headings": all_headings,
        "heading_counts": heading_counts,
        "internal_links": internal_links[:30],
        "external_links": external_links[:20],
        "images": images[:20],
        "word_count": word_count,
        "body_text": full_body_text[:25000],
    }


mode = st.radio(
    t["mode_label"],
    [t["mode_text"], t["mode_url"]],
    horizontal=True,
)
model_name = "gemini-3.5-flash-lite"

editor_html = ""
if mode == t["mode_text"]:
    st.caption(t["rich_editor_label"])
    editor_html = (
        _quill_component(
            initial_html="",
            labels={
                "button": t["editor_button"],
                "applied": t["editor_applied"],
                "empty": t["editor_empty"],
            },
            key="quill_article",
        )
        or ""
    )

with st.form("seo_check_form"):
    keyword = st.text_input(t["keyword_label"])
    extra_rules = st.text_area(
        t["extra_rules_label"],
        height=70,
        placeholder=t["extra_rules_placeholder"],
    )

    if mode == t["mode_url"]:
        url_input = st.text_input(t["url_label"])
        meta_desc = ""
        uploaded_file = None
    else:
        url_input = ""
        meta_desc = st.text_area(t["meta_label"], height=70)
        uploaded_file = st.file_uploader(
            t["upload_label"],
            type=["docx", "md", "html", "txt"],
        )

    submitted = st.form_submit_button(t["submit"])

if submitted:
    if mode == t["mode_url"]:
        if not url_input.strip().startswith("http"):
            st.warning(t["url_warning"])
            st.stop()
        try:
            data = fetch_url_data(url_input.strip(), t)
        except Exception as e:
            st.error(f"{t['url_error']}: {e}")
            st.code(traceback.format_exc())
            st.stop()

        headings_block = "\n".join(data["headings"]) or "-"
        all_headings_block = "\n".join(data["all_headings"]) or "-"
        int_links_block = "\n".join(data["internal_links"]) or "-"
        ext_links_block = "\n".join(data["external_links"]) or "-"
        images_block = "\n".join(data["images"]) or "-"
        hc = data["heading_counts"]

        with st.expander(t["expander_title"]):
            st.markdown(f"**{t['label_title']}:** {data['title'] or '-'}")
            st.markdown(f"**{t['label_meta']}:** {data['meta_desc'] or '-'}")
            st.markdown(f"**{t['label_author']}:** {data['author']}")
            st.caption(
                f"Wörter (extrahierter Bereich): {data['word_count']} | "
                f"H1: {hc['H1']}, H2: {hc['H2']}, H3: {hc['H3']}, H4: {hc['H4']}"
            )
            st.markdown(
                f"**{t['label_headings']}:**\n```text\n"
                + headings_block
                + "\n```"
            )
            st.markdown(
                f"**{t['label_all_headings']}"
                f" ({len(data['all_headings'])}):**\n```text\n"
                + all_headings_block
                + "\n```"
            )
            st.markdown(
                f"**{t['label_internal_links']}"
                f" ({len(data['internal_links'])}):**\n```text\n"
                + int_links_block
                + "\n```"
            )
            st.markdown(
                f"**{t['label_images']} ({len(data['images'])}):**\n```text\n"
                + images_block
                + "\n```"
            )

        context = f"""
        - Source: Live URL
        - Language: {lang}
        - URL: {url_input}
        - Title: {data['title']}
        - Meta-Description: {data['meta_desc']}
        - Author: {data['author']}
        - Extracted Word Count: {data['word_count']}
        - Heading Counts: H1={hc['H1']}, H2={hc['H2']}, H3={hc['H3']}, H4={hc['H4']}
        - Focus Keyword/Region: {keyword}
        - Headings (Content Container):
{headings_block}
        - All Headings on Page:
{all_headings_block}
        - Internal Links:
{int_links_block}
        - External Links:
{ext_links_block}
        - Images (Filename & Alt Text):
{images_block}
        - Article Text (up to 25,000 chars):
{data['body_text']}
        """
    else:
        article_text = ""
        if uploaded_file is not None:
            if uploaded_file.name.endswith(".docx"):
                article_text = parse_docx(uploaded_file)
            else:
                article_text = uploaded_file.read().decode(
                    "utf-8", errors="ignore"
                )
        elif editor_html.strip():
            article_text = editor_html.strip()

        if not article_text.strip():
            st.warning(t["text_warning"])
            st.stop()
        word_count = len(re.findall(r"\b\w+\b", article_text))
        context = f"""
        - Source: Draft / Editor / File
        - Language: {lang}
        - Meta-Description: {meta_desc}
        - Author: {t['author_draft_missing']}
        - Word Count: {word_count}
        - Focus Keyword/Region: {keyword}
        - Article Text (HTML from rich editor or uploaded file):
{article_text[:25000]}
        """

    api_key = st.secrets.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        st.error(t["missing_key"])
        st.stop()

    client = genai.Client(api_key=api_key)

    effective_guidelines = load_guidelines(lang)
    if extra_rules.strip():
        effective_guidelines += (
            f"\n\n## Additional Check Rules\n{extra_rules.strip()}"
        )

    sections_block = "\n".join(t["sections"])

    prompt = f"""
    Du bist ein strenger, praxisnaher SEO- und GEO-Redakteur für das Magazin 3mag (Deutschland, Tschechien, Polen).
    Bewerte den Artikel verbindlich gegen die folgenden internen Guidelines (gib sie nicht als sichtbaren Regelkatalog aus, sondern wende sie direkt auf den Text an).
    Schreibe die gesamte Antwort – einschließlich ALLER Überschriften, Begriffe und Zitate von Statuswerten – ausschließlich auf {t["output_lang"]}.

    INTERNAL GUIDELINES:
    {effective_guidelines}

    ARTICLE DATA:
    {context}

    Wichtige Prüfhinweise:
    - Konzentriere dich strikt auf das, was ABSOLUT nicht stimmt (kritische Blocker, keine Kleinigkeiten oder Schönheitsfehler).
    - Harte Wortzahl-Regel: Ist `Extracted Word Count` >= 600 (oder `Word Count` >= 600), bewerte den Artikel NIEMALS als „Thin Content“. Nenne Längenkritik nur, wenn die gemessene Wortzahl unter 400 liegt oder eine explizite Mindestwortzahl aus den Guidelines/Zusatzvorgaben nachweislich unterschritten wird.
    - Am Ende des HTML-Textes können Teaser-Überschriften für „Passende Artikel“, „Weitere Events“ o. Ä. stehen. Werte diese NICHT als Fehler in der Überschriften-Hierarchie des eigentlichen Artikels.
    - Prüfe explizit, ob ein Autorenname bzw. Autorenprofil vorhanden ist (E-E-A-T). Falls fehlend („{t['not_found']}“), kritisiere das klar.
    - Prüfe Ankertexte interner Links auf generische Phrasen wie „mehr lesen“ oder „hier“.
    - Prüfe bei den Bildern explizit (sofern Bilddaten vorhanden sind), ob ein Alt-Text existiert und ob die Dateinamen sprechend/SEO-freundlich sind.

    Gliedere dein Feedback in genau diese 5 Überschriften (exakt in {t["output_lang"]} übernehmen):
{sections_block}
    """

    response = None
    last_error = None
    max_retries = 3

    with st.spinner(t["spinner"]):
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                break
            except errors.APIError as e:
                last_error = e
                if e.code in (429, 500, 503) and attempt < max_retries - 1:
                    time.sleep(2 * (attempt + 1))
                    continue
                break
            except Exception as e:
                last_error = e
                break

    if response is not None:
        st.markdown("---")
        st.markdown(response.text)
    elif isinstance(last_error, errors.APIError):
        st.error(
            f"Gemini-API-Fehler ({last_error.code}): {last_error.message}"
        )
    else:
        st.error(f"Fehler: {last_error}")
