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

SAMPLE_TEXT = (
    "The company reported a not profit and higher earnings per shape "
    "as exporst and financal demand surged."
)

if "editor_text" not in st.session_state:
    st.session_state.editor_text = SAMPLE_TEXT
if "checked_text" not in st.session_state:
    st.session_state.checked_text = SAMPLE_TEXT


def reset_sample_text():
    st.session_state.editor_text = SAMPLE_TEXT
    st.session_state.checked_text = SAMPLE_TEXT


def clear_text():
    st.session_state.editor_text = ""
    st.session_state.checked_text = ""


def trigger_spell_check():
    st.session_state.checked_text = st.session_state.editor_text


def apply_fix(start_idx: int, end_idx: int, replacement: str):
    current = st.session_state.checked_text
    updated = current[:start_idx] + replacement + current[end_idx:]
    st.session_state.editor_text = updated
    st.session_state.checked_text = updated


with st.sidebar:
    st.header("Sorted Corpus Dictionary")
    st.caption(f"Total Words: {engine.total_words:,} | Unique Vocab: {len(engine.vocab):,}")
    search_query = st.text_input("Search word:", placeholder="Type prefix (e.g., bear)...")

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
        width="stretch",
        hide_index=True,
    )

st.title("Financial Domain Spelling Correction System")
st.markdown(
    "Probabilistic **Bigram** & **Damerau-Levenshtein** Spellchecker trained on Reuters-21578."
)

col_btn1, col_btn2, col_btn3, _ = st.columns([1.2, 1.5, 1.0, 2.3])
with col_btn1:
    st.button("Check Spelling", type="primary", on_click=trigger_spell_check)
with col_btn2:
    st.button("Load Sample Error Text", on_click=reset_sample_text)
with col_btn3:
    st.button("Clear Text", on_click=clear_text)

text_input = st.text_area(
    f"Text Editor (Max {MAX_CHARS} characters):",
    key="editor_text",
    max_chars=MAX_CHARS,
    height=140,
)
st.caption(f"Characters: {len(text_input)} / {MAX_CHARS}")

# Run check on the text submitted via "Check Spelling"
target_text = st.session_state.checked_text
errors = engine.check_text(target_text)

st.subheader("Highlighted Analysis")
if not target_text.strip():
    st.info("Enter text above and click 'Check Spelling' to analyze.")
elif not errors:
    st.success("No spelling or contextual errors detected!")
else:
    highlighted_html = ""
    last_idx = 0
    for err in errors:
        highlighted_html += html.escape(target_text[last_idx : err["start"]])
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
    highlighted_html += html.escape(target_text[last_idx:])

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
                    cols[idx].button(
                        f"{display_word} (Dist: {dist})",
                        key=f"fix_{i}_{idx}",
                        on_click=apply_fix,
                        args=(err["start"], err["end"], display_word),
                    )
