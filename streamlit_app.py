import streamlit as st
import html
from spell_engine import FinancialSpellChecker

st.set_page_config(page_title="Financial Spelling Correction System", layout="wide")

CORPUS_FILE = "data/reuters_200k.txt"
MAX_CHARS = 500


@st.cache_resource
def load_engine():
    return FinancialSpellChecker(CORPUS_FILE)


engine = load_engine()

with st.sidebar:
    st.header("Sorted Corpus Dictionary")
    st.caption(f"Total Words: {engine.total_words:,} | Unique Vocab: {len(engine.vocab):,}")
    search_query = st.text_input("Search word:", placeholder="Type prefix (e.g., prof)...")

    if search_query.strip():
        filtered_words = [
            w for w in engine.sorted_vocab if w.startswith(search_query.strip().lower())
        ]
    else:
        filtered_words = engine.sorted_vocab

    st.write(f"Showing {len(filtered_words):,} words:")
    st.dataframe(
        {"Vocabulary (A-Z)": filtered_words},
        height=420,
        use_container_width=True,
        hide_index=True,
    )

st.title("Financial Domain Spelling Correction System")
st.markdown(
    "Probabilistic **Bigram** & **Damerau-Levenshtein** Spellchecker trained on Reuters-21578."
)

if "editor_text" not in st.session_state:
    st.session_state.editor_text = (
        "The company reported a huge prophet in the first quarter as exporst "
        "and financal demand surged across Asian markets."
    )

col_btn1, col_btn2 = st.columns([1, 4])
with col_btn1:
    if st.button("Load Sample Error Text"):
        st.session_state.editor_text = (
            "The company reported a huge prophet in the first quarter as exporst "
            "and financal demand surged across Asian markets."
        )
        st.rerun()

text_input = st.text_area(
    f"Text Editor (Max {MAX_CHARS} characters):",
    key="editor_text",
    max_chars=MAX_CHARS,
    height=140,
)
st.caption(f"Characters: {len(text_input)} / {MAX_CHARS}")

errors = engine.check_text(text_input)

st.subheader("Highlighted Analysis")
if not errors:
    st.success("No spelling or contextual errors detected!")
else:
    highlighted_html = ""
    last_idx = 0
    for err in errors:
        highlighted_html += html.escape(text_input[last_idx : err["start"]])
        word_escaped = html.escape(err["word"])
        if err["type"] == "Non-word Error":
            style = (
                "background-color:#FEE2E2; color:#B91C1C; "
                "border-bottom:2px solid #B91C1C; padding:1px 4px; "
                "border-radius:3px; font-weight:600;"
            )
        else:
            style = (
                "background-color:#FEF3C7; color:#B45309; "
                "border-bottom:2px solid #B45309; padding:1px 4px; "
                "border-radius:3px; font-weight:600;"
            )
        highlighted_html += (
            f'<span style="{style}" title="{err["type"]}">{word_escaped}</span>'
        )
        last_idx = err["end"]
    highlighted_html += html.escape(text_input[last_idx:])

    st.markdown(
        f'<div style="padding:15px; border:1px solid #CBD5E1; border-radius:8px; '
        f'background:white; color:#1E293B; font-size:16px; line-height:1.8;">'
        f"{highlighted_html}</div>",
        unsafe_allow_html=True,
    )
    st.caption(":red[**RED**]: Non-word Error (Typo) | :orange[**AMBER**]: Real-word Error (Context Mismatch)")

    st.subheader("Correction Suggestions (Click to Apply)")
    for i, err in enumerate(errors):
        with st.expander(f"**{err['word']}** — *{err['type']}*", expanded=True):
            if not err["suggestions"]:
                st.write("No suggestions within Edit Distance <= 2.")
            else:
                cols = st.columns(len(err["suggestions"]))
                for idx, (cand, dist, prob) in enumerate(err["suggestions"]):
                    display_word = (
                        cand.capitalize() if err["word"][0].isupper() else cand
                    )
                    if cols[idx].button(
                        f"{display_word} (Dist: {dist})", key=f"fix_{i}_{idx}"
                    ):
                        updated = (
                            text_input[: err["start"]]
                            + display_word
                            + text_input[err["end"] :]
                        )
                        st.session_state.editor_text = updated
                        st.rerun()
