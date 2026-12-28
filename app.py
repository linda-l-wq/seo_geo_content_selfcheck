import streamlit as st
from google import genai

st.set_page_config(page_title="3mag SEO & GEO Check", page_icon="✅", layout="centered")
st.title("SEO- & GEO-Artikel-Check")
st.write("Prüfe deinen Artikel-Entwurf vor der Veröffentlichung auf Suchmaschinen- und KI-Optimierung.")

# Einfacher Passwortschutz (über Streamlit Secrets)
if "APP_PASSWORD" in st.secrets:
    pw = st.text_input("Team-Passwort", type="password")
    if pw != st.secrets["APP_PASSWORD"]:
        st.stop()

with st.form("seo_check_form"):
    title = st.text_input("Title / Überschrift (H1)")
    meta_desc = st.text_area("Meta-Description (optional)", height=70)
    keyword = st.text_input("Haupt-Keyword / Region (z. B. Veranstaltungen Görlitz)")
    article_text = st.text_area("Artikel-Text (Entwurf)", height=300)
    submitted = st.form_submit_button("Artikel prüfen")

if submitted:
    if not article_text.strip():
        st.warning("Bitte füge zuerst einen Artikel-Text ein.")
    else:
        client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

        prompt = f"""
        Du bist ein erfahrener SEO- und GEO-Redakteur für das Dreiländereck-Magazin 3mag (Deutschland, Tschechien, Polen).
        Prüfe den folgenden Artikel-Entwurf praxisnah und gib konkretes, umsetzbares Feedback auf Deutsch.

        Eingaben:
        - Titel/H1: {title}
        - Meta-Description: {meta_desc}
        - Fokus-Keyword/Region: {keyword}
        - Artikeltext: {article_text}

        Gliedere dein Feedback in genau diese Punkte:
        1. **Kurzbewertung (Ampel: Grün / Gelb / Rot)** mit 2 Sätzen Begründung.
        2. **SEO-Check:** Keyword in H1/Einstieg, Meta-Description-Vorschlag (max. 155 Zeichen), Zwischenüberschriften (H2/H3), Hinweis auf Thin Content oder Rechtschreib-/Übersetzungsfehler.
        3. **GEO-Check (für ChatGPT, Perplexity, Gemini):** Klare Antworten auf W-Fragen (Wer, Was, Wann, Wo)? Konkrete lokale Entitäten (Orte, Einrichtungen, Regionen) genannt? Gut zitierbare, faktenreiche Absätze?
        4. **3 konkrete Sofort-Verbesserungen** als Bulletpoints.
        """

        with st.spinner("Prüfe Artikel …"):
            response = client.models.generate_content(
                model="gemini-3.8-flash",
                contents=prompt,
            )

        st.markdown("---")
        st.markdown(response.text)
