from pathlib import Path
import re
import time
from urllib.parse import urlparse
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
        "title_label": "Title / Überschrift (H1)",
        "meta_label": "Meta-Description (optional)",
        "upload_label": (
            "Optional: Word-Entwurf (.docx) oder HTML/Markdown hochladen"
        ),
        "rich_editor_label": (
            "Formatierter Editor (Text aus Word/Docs/CMS einfügen – H1–H3 &"
            " Links bleiben sichtbar)"
        ),
        "rich_copy_hint": (
            "Tipp: Text im Editor einfügen, unten auf „HTML für Prüfung"
            " kopieren“ klicken und bei Bedarf ins Textfeld darunter"
            " einfügen – oder direkt .docx hochladen."
        ),
        "text_label": (
            "Artikel-Text (HTML, Markdown mit ## H2, eingefügtes HTML oder"
            " .docx)"
        ),
        "submit": "Artikel prüfen",
        "url_warning": "Bitte gib eine gültige URL mit https:// ein.",
        "url_error": "URL konnte nicht geladen werden",
        "text_warning": "Bitte füge zuerst einen Artikel-Text ein.",
        "missing_key": "GEMINI_API_KEY fehlt in den Streamlit Secrets.",
        "spinner": "Prüfe Artikel …",
        "expander_title": (
            "Ausgelesene Struktur anzeigen (H1–H3, Autor, Bilder & Links)"
        ),
        "label_title": "Title",
        "label_meta": "Meta-Description",
        "label_author": "Autor",
        "label_headings": "Überschriften",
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
                "2. Verstöße & Abweichungen (konkret zitieren, inkl. Entitäten,"
                " semantischem Rauschen, Bildern & Autorenprofil)"
            ),
            "3. Überschriften-Struktur (H1–H3) inkl. Verbesserungsvorschlägen",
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
        "title_label": "Title / nadpis (H1)",
        "meta_label": "Meta description (volitelné)",
        "upload_label": (
            "Volitelné: Nahrát koncept z Wordu (.docx) nebo HTML/Markdown"
        ),
        "rich_editor_label": (
            "Formátovaný editor (vložte text z Wordu/Docs/CMS – H1–H3 a"
            " odkazy zůstanou viditelné)"
        ),
        "rich_copy_hint": (
            "Tip: Vložte text do editoru, klikněte na „Kopírovat HTML pro"
            " kontrolu“ a vložte do pole níže – nebo nahrajte .docx."
        ),
        "text_label": (
            "Text článku (HTML, Markdown s ## H2, vložené HTML nebo .docx)"
        ),
        "submit": "Zkontrolovat článek",
        "url_warning": "Zadejte prosím platnou URL začínající na https://.",
        "url_error": "URL se nepodařilo načíst",
        "text_warning": "Nejprve prosím vložte text článku.",
        "missing_key": "V Streamlit Secrets chybí GEMINI_API_KEY.",
        "spinner": "Kontroluji článek …",
        "expander_title": (
            "Zobrazit načtenou strukturu (H1–H3, autor, obrázky a odkazy)"
        ),
        "label_title": "Title",
        "label_meta": "Meta description",
        "label_author": "Autor",
        "label_headings": "Nadpisy",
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
                "2. Chyby a odchylky (konkrétně citovat, vč. entit,"
                " sémantického šumu, obrázků a profilu autora)"
            ),
            "3. Struktura nadpisů (H1–H3) vč. návrhů na zlepšení",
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
        "title_label": "Title / nagłówek (H1)",
        "meta_label": "Meta description (opcjonalnie)",
        "upload_label": (
            "Opcjonalnie: prześlij szkic Word (.docx) lub HTML/Markdown"
        ),
        "rich_editor_label": (
            "Edytor formatowania (wklej tekst z Worda/Docs/CMS – H1–H3 i"
            " linki pozostaną widoczne)"
        ),
        "rich_copy_hint": (
            "Wskazówka: wklej tekst do edytora, kliknij „Kopiuj HTML do"
            " kontroli” i wklej w pole poniżej – lub prześlij .docx."
        ),
        "text_label": (
            "Tekst artykułu (HTML, Markdown z ## H2, wklejony HTML lub .docx)"
        ),
        "submit": "Sprawdź artykuł",
        "url_warning": "Podaj poprawny adres URL zaczynający się od https://.",
        "url_error": "Nie udało się pobrać adresu URL",
        "text_warning": "Najpierw wklej tekst artykułu.",
        "missing_key": "Brak GEMINI_API_KEY w Streamlit Secrets.",
        "spinner": "Sprawdzam artykuł …",
        "expander_title": (
            "Pokaż odczytaną strukturę (H1–H3, autor, obrazy i linki)"
        ),
        "label_title": "Title",
        "label_meta": "Meta description",
        "label_author": "Autor",
        "label_headings": "Nagłówki",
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
                "2. Błędy i odchylenia (z konkretnymi cytatami, w tym encje,"
                " szum semantyczny, obrazy i profil autora)"
            ),
            "3. Struktura nagłówków (H1–H3) wraz z propozycjami poprawek",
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
        "title_label": "Title / Heading (H1)",
        "meta_label": "Meta description (optional)",
        "upload_label": (
            "Optional: Upload Word draft (.docx) or HTML/Markdown"
        ),
        "rich_editor_label": (
            "Rich-text editor (paste from Word/Docs/CMS – H1–H3 & links stay"
            " visible)"
        ),
        "rich_copy_hint": (
            "Tip: paste into the editor, click “Copy HTML for check”, and paste"
            " into the box below – or upload .docx."
        ),
        "text_label": (
            "Article text (HTML, Markdown with ## H2, pasted HTML, or .docx)"
        ),
        "submit": "Check article",
        "url_warning": "Please enter a valid URL starting with https://.",
        "url_error": "Could not load URL",
        "text_warning": "Please paste an article text first.",
        "missing_key": "GEMINI_API_KEY is missing in Streamlit Secrets.",
        "spinner": "Checking article …",
        "expander_title": (
            "Show extracted structure (H1–H3, author, images & links)"
        ),
        "label_title": "Title",
        "label_meta": "Meta description",
        "label_author": "Author",
        "label_headings": "Headings",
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
                "2. Issues & Deviations (quote specifically, incl. entities,"
                " semantic noise, images & author profile)"
            ),
            "3. Heading Structure (H1–H3) incl. improvement suggestions",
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
- Genau eine H1, logische H2/H3-Hierarchie.
- Mindestens 2–3 interne Links mit sprechenden Ankertexten.
- Klare W-Fragen, präzise lokale Entitäten (DE/CZ/PL) und kein semantisches Rauschen für GEO.
- Autorenname bzw. Autorenprofil für E-E-A-T pflegen.
- Bilder mit Alt-Text und sprechenden Dateinamen.
- Keine Tippfehler oder unnatürlichen Übersetzungen.
""".strip()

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


def render_rich_editor(label: str, hint: str):
    st.caption(label)
    html_code = """
    <link href="https://cdn.jsdelivr.net/npm/quill@1.3.7/dist/quill.snow.css" rel="stylesheet">
    <div style="background:#fff;border-radius:6px;">
      <div id="toolbar">
        <select class="ql-header">
          <option value="1">H1</option>
          <option value="2">H2</option>
          <option value="3">H3</option>
          <option selected>Normal</option>
        </select>
        <button class="ql-bold"></button>
        <button class="ql-italic"></button>
        <button class="ql-link"></button>
        <button class="ql-list" value="bullet"></button>
        <button class="ql-clean"></button>
      </div>
      <div id="editor" style="height:210px;font-family:sans-serif;font-size:15px;"></div>
    </div>
    <div style="margin-top:8px;display:flex;gap:8px;align-items:center;">
      <button type="button" onclick="copyHtml()" style="padding:6px 12px;border:1px solid #ccc;border-radius:6px;background:#f6f6f6;cursor:pointer;">
        HTML für Prüfung kopieren
      </button>
      <span id="copy-status" style="font-size:13px;color:#2e7d32;"></span>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/quill@1.3.7/dist/quill.min.js"></script>
    <script>
      const quill = new Quill('#editor', {
        modules: { toolbar: '#toolbar' },
        theme: 'snow'
      });
      function copyHtml() {
        const html = quill.root.innerHTML.trim();
        navigator.clipboard.writeText(html).then(() => {
          document.getElementById('copy-status').textContent = 'Kopiert! Unten in das Textfeld einfügen.';
        }).catch(() => {
          const ta = document.createElement('textarea');
          ta.value = html;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand('copy');
          document.body.removeChild(ta);
          document.getElementById('copy-status').textContent = 'Kopiert! Unten in das Textfeld einfügen.';
        });
      }
    </script>
    """
    components.html(html_code, height=305)
    st.caption(hint)


def fetch_url_data(url: str, texts: dict):
    headers = {"User-Agent": "Mozilla/5.0 (compatible; 3magSEOCheck/1.0)"}
    resp = requests.get(url, headers=headers, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    author_info = texts["not_found"]
    meta_author = soup.find("meta", attrs={"name": "author"})
    if meta_author and meta_author.get("content", "").strip():
        author_info = meta_author["content"].strip()
    else:
        for script in soup.find_all("script", type="application/ld+json"):
            if script.string and '"author"' in script.string.lower():
                match = re.search(
                    r'"author"\s*:\s*\{[^}]*"name"\s*:\s*"([^"]+)"',
                    script.string,
                )
                if match:
                    author_info = (
                        f"{match.group(1)} ({texts['author_schema_suffix']})"
                    )
                    break

    for tag in soup(
        ["script", "style", "noscript", "svg", "nav", "footer", "aside"]
    ):
        tag.decompose()

    noise_keywords = [
        "related",
        "teaser",
        "recommend",
        "similar",
        "more-articles",
        "weitere",
        "passende",
        "empfehlung",
        "sidebar",
        "newsletter",
        "comments",
    ]
    for el in list(soup.find_all(True)):
        classes = " ".join(el.get("class", [])).lower()
        el_id = (el.get("id") or "").lower()
        if any(k in classes or k in el_id for k in noise_keywords):
            el.decompose()

    if author_info == texts["not_found"]:
        author_el = soup.find(
            class_=lambda c: c
            and any(
                k in (" ".join(c).lower() if isinstance(c, list) else c.lower())
                for k in ["author", "byline", "autor"]
            )
        )
        if author_el:
            author_text = author_el.get_text(" ", strip=True)
            if author_text:
                author_info = author_text[:120]

    title = soup.title.get_text(strip=True) if soup.title else ""
    meta_tag = soup.find("meta", attrs={"name": "description"})
    meta_desc = meta_tag.get("content", "").strip() if meta_tag else ""

    main = soup.find("article") or soup.find("main") or soup.body

    headings = []
    if main:
        for h in main.find_all(["h1", "h2", "h3"]):
            text = h.get_text(" ", strip=True)
            if text:
                headings.append(f"{h.name.upper()}: {text}")

    base_domain = urlparse(url).netloc.replace("www.", "")
    internal_links = []
    external_links = []
    if main:
        for a in main.find_all("a", href=True):
            href = a["href"].strip()
            anchor = a.get_text(" ", strip=True) or "[no anchor]"
            parsed_href = urlparse(href)
            if href.startswith("/") or (
                base_domain and base_domain in parsed_href.netloc
            ):
                internal_links.append(f"{anchor} -> {href}")
            elif href.startswith("http"):
                external_links.append(f"{anchor} -> {href}")

    images = []
    if main:
        for img in main.find_all("img"):
            src = img.get("src") or img.get("data-src") or ""
            alt = (img.get("alt") or "").strip()
            if not src:
                continue
            filename = urlparse(src).path.split("/")[-1] or src
            alt_status = f"ALT: '{alt}'" if alt else texts["alt_missing"]
            images.append(f"{filename} ({alt_status})")

    body_text = main.get_text("\n", strip=True) if main else ""

    return {
        "title": title,
        "meta_desc": meta_desc,
        "author": author_info,
        "headings": headings,
        "internal_links": internal_links[:30],
        "external_links": external_links[:20],
        "images": images[:20],
        "body_text": body_text[:12000],
    }


mode = st.radio(
    t["mode_label"],
    [t["mode_text"], t["mode_url"]],
    horizontal=True,
)
model_name = "gemini-3.5-flash-lite"

if mode == t["mode_text"]:
    render_rich_editor(t["rich_editor_label"], t["rich_copy_hint"])

with st.form("seo_check_form"):
    keyword = st.text_input(t["keyword_label"])
    extra_rules = st.text_area(
        t["extra_rules_label"],
        height=70,
        placeholder=t["extra_rules_placeholder"],
    )

    if mode == t["mode_url"]:
        url_input = st.text_input(t["url_label"])
        title = meta_desc = article_text = ""
        uploaded_file = None
    else:
        url_input = ""
        title = st.text_input(t["title_label"])
        meta_desc = st.text_area(t["meta_label"], height=70)
        uploaded_file = st.file_uploader(
            t["upload_label"],
            type=["docx", "md", "html", "txt"],
        )
        article_text = st.text_area(t["text_label"], height=260)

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
            st.stop()

        headings_block = "\n".join(data["headings"]) or "-"
        int_links_block = "\n".join(data["internal_links"]) or "-"
        ext_links_block = "\n".join(data["external_links"]) or "-"
        images_block = "\n".join(data["images"]) or "-"

        with st.expander(t["expander_title"]):
            st.markdown(f"**{t['label_title']}:** {data['title'] or '-'}")
            st.markdown(f"**{t['label_meta']}:** {data['meta_desc'] or '-'}")
            st.markdown(f"**{t['label_author']}:** {data['author']}")
            st.markdown(
                f"**{t['label_headings']}:**\n```text\n"
                + headings_block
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
        - Language: {lang}
        - URL: {url_input}
        - Title: {data['title']}
        - Meta-Description: {data['meta_desc']}
        - Author: {data['author']}
        - Focus Keyword/Region: {keyword}
        - Headings (H1–H3):
{headings_block}
        - Internal Links:
{int_links_block}
        - External Links:
{ext_links_block}
        - Images (Filename & Alt Text):
{images_block}
        - Article Text:
{data['body_text']}
        """
    else:
        if uploaded_file is not None:
            if uploaded_file.name.endswith(".docx"):
                article_text = parse_docx(uploaded_file)
            else:
                article_text = uploaded_file.read().decode(
                    "utf-8", errors="ignore"
                )

        if not article_text.strip():
            st.warning(t["text_warning"])
            st.stop()
        context = f"""
        - Language: {lang}
        - Title/H1: {title}
        - Meta-Description: {meta_desc}
        - Author: {t['author_draft_missing']}
        - Focus Keyword/Region: {keyword}
        - Article Text (may include HTML tags like <h1>/<h2>/<h3>/<a> or Markdown):
{article_text[:12000]}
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
    - Am Ende des HTML-Textes können gelegentlich Teaser-Überschriften für „Passende Artikel“, „Weitere Events“ oder ähnliche Empfehlungsboxen stehen. Werte diese NICHT als Fehler in der H1–H3-Hierarchie des eigentlichen Artikels.
    - Prüfe explizit, ob ein Autorenname bzw. Autorenprofil vorhanden ist (E-E-A-T). Falls fehlend („{t['not_found']}“), kritisiere das klar als fehlendes Vertrauenssignal.
    - Prüfe bei den Bildern explizit (sofern Bilddaten vorhanden sind), ob ein Alt-Text existiert und ob die Dateinamen sprechend/SEO-freundlich sind (keine IMG_1234, Screenshot_... o. Ä.).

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
