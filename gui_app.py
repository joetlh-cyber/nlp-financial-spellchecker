import tkinter as tk
from tkinter import messagebox
from spell_engine import FinancialSpellChecker

MAX_CHARS = 500
CORPUS_FILE = "data/reuters_200k.txt"


class SpellCheckerGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Financial NLP Spelling Correction System (Reuters-21578)")
        self.root.geometry("920x560")
        self.root.configure(bg="#F4F6F9")

        # Initialize NLP engine
        try:
            self.engine = FinancialSpellChecker(CORPUS_FILE)
        except FileNotFoundError:
            messagebox.showerror(
                "Corpus Not Found",
                f"Cannot find '{CORPUS_FILE}'. Please place it in the same directory.",
            )
            self.root.destroy()
            return

        self.current_errors = []
        self._build_ui()
        self._populate_dictionary(self.engine.sorted_vocab)

    def _build_ui(self):
        # top header
        header_frame = tk.Frame(self.root, bg="#1E293B", pady=10, padx=15)
        header_frame.pack(fill=tk.X)
        tk.Label(
            header_frame,
            text="Financial Domain Spelling Correction System",
            font=("Helvetica", 14, "bold"),
            fg="white",
            bg="#1E293B",
        ).pack(side=tk.LEFT)
        tk.Label(
            header_frame,
            text=f"Corpus: {self.engine.total_words:,} words | Vocab: {len(self.engine.vocab):,}",
            font=("Helvetica", 10),
            fg="#94A3B8",
            bg="#1E293B",
        ).pack(side=tk.RIGHT)

        # Main container (Left: Editor, Right: Dictionary)
        main_frame = tk.Frame(self.root, bg="#F4F6F9", padx=15, pady=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Panel: Text Editor
        left_frame = tk.Frame(main_frame, bg="#F4F6F9")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))

        toolbar = tk.Frame(left_frame, bg="#F4F6F9")
        toolbar.pack(fill=tk.X, pady=(0, 6))

        # Check button
        tk.Button(
            toolbar,
            text="Check Spelling",
            command=self.run_spell_check,
            bg="#DBEAFE",
            fg="#0F172A",
            activeforeground="#0F172A",
            font=("Helvetica", 10, "bold"),
            padx=12,
            pady=4,
            relief=tk.RAISED,
            cursor="hand2",
        ).pack(side=tk.LEFT)

        # Clear button
        tk.Button(
            toolbar,
            text="Clear",
            command=self.clear_text,
            bg="#FEE2E2",
            fg="#7F1D1D",
            activeforeground="#7F1D1D",
            font=("Helvetica", 10),
            padx=10,
            pady=4,
            relief=tk.RAISED,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=(8, 0))

        # Load sample error button
        tk.Button(
            toolbar,
            text="Load Sample Error Text",
            command=self.load_sample_text,
            bg="#E2E8F0",
            fg="#1E293B",
            activeforeground="#1E293B",
            font=("Helvetica", 9),
            padx=10,
            pady=4,
            relief=tk.RAISED,
            cursor="hand2",
        ).pack(side=tk.LEFT, padx=8)

        self.char_count_label = tk.Label(
            toolbar,
            text=f"Characters: 0 / {MAX_CHARS}",
            font=("Helvetica", 10),
            fg="#475569",
            bg="#F4F6F9",
        )
        self.char_count_label.pack(side=tk.RIGHT)

        tk.Label(
            left_frame,
            text="Text Editor (Max 500 characters — Click highlighted words for suggestions):",
            font=("Helvetica", 10, "bold"),
            fg="#334155",
            bg="#F4F6F9",
            anchor="w",
        ).pack(fill=tk.X)

        self.text_editor = tk.Text(
            left_frame,
            wrap=tk.WORD,
            font=("Consolas", 12),
            height=15,
            padx=10,
            pady=10,
            bd=1,
            relief=tk.SOLID,
        )
        self.text_editor.pack(fill=tk.BOTH, expand=True, pady=(4, 8))
        self.text_editor.bind("<KeyRelease>", self._enforce_char_limit)

        # Configure highlight tags for Non-word and Real-word errors
        self.text_editor.tag_configure(
            "non_word", background="#FEE2E2", foreground="#B91C1C", underline=True
        )
        self.text_editor.tag_configure(
            "real_word", background="#FEF3C7", foreground="#B45309", underline=True
        )
        self.text_editor.tag_bind("non_word", "<Button-1>", self._on_error_click)
        self.text_editor.tag_bind("real_word", "<Button-1>", self._on_error_click)

        # Legend & status bar
        legend_frame = tk.Frame(left_frame, bg="#F4F6F9")
        legend_frame.pack(fill=tk.X)
        tk.Label(
            legend_frame,
            text="■ Non-word Error (Typo)",
            fg="#B91C1C",
            bg="#F4F6F9",
            font=("Helvetica", 9, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 15))
        tk.Label(
            legend_frame,
            text="■ Real-word Error (Context Mismatch)",
            fg="#B45309",
            bg="#F4F6F9",
            font=("Helvetica", 9, "bold"),
        ).pack(side=tk.LEFT)

        self.status_label = tk.Label(
            left_frame,
            text="Ready. Enter text and click 'Check Spelling'.",
            font=("Helvetica", 9),
            fg="#475569",
            bg="#E2E8F0",
            anchor="w",
            padx=8,
            pady=5,
        )
        self.status_label.pack(fill=tk.X, pady=(8, 0))

        # --- RIGHT PANEL: Sorted Dictionary & Search ---
        right_frame = tk.Frame(main_frame, width=260, bg="#F4F6F9")
        right_frame.pack(side=tk.RIGHT, fill=tk.Y)
        right_frame.pack_propagate(False)

        tk.Label(
            right_frame,
            text="Sorted Corpus Dictionary:",
            font=("Helvetica", 10, "bold"),
            fg="#334155",
            bg="#F4F6F9",
            anchor="w",
        ).pack(fill=tk.X)

        search_frame = tk.Frame(right_frame, bg="#F4F6F9", pady=4)
        search_frame.pack(fill=tk.X)
        tk.Label(search_frame, text="Search:", bg="#F4F6F9", font=("Helvetica", 9)).pack(
            side=tk.LEFT
        )
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._filter_dictionary)
        tk.Entry(
            search_frame, textvariable=self.search_var, font=("Helvetica", 10), relief=tk.SOLID, bd=1
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        list_frame = tk.Frame(right_frame, bd=1, relief=tk.SOLID)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.dict_listbox = tk.Listbox(
            list_frame,
            yscrollcommand=scrollbar.set,
            font=("Consolas", 10),
            activestyle="none",
        )
        self.dict_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.dict_listbox.yview)

    def _populate_dictionary(self, words):
        self.dict_listbox.delete(0, tk.END)
        for w in words:
            self.dict_listbox.insert(tk.END, w)

    def _filter_dictionary(self, *args):
        query = self.search_var.get().strip().lower()
        if not query:
            filtered = self.engine.sorted_vocab
        else:
            filtered = [w for w in self.engine.sorted_vocab if w.startswith(query)]
        self._populate_dictionary(filtered)

    def _enforce_char_limit(self, event=None):
        content = self.text_editor.get("1.0", "end-1c")
        if len(content) > MAX_CHARS:
            self.text_editor.delete(f"1.0 + {MAX_CHARS} chars", tk.END)
            content = self.text_editor.get("1.0", "end-1c")
        self.char_count_label.config(text=f"Characters: {len(content)} / {MAX_CHARS}")

    def clear_text(self):
        """Clear all text, error highlights, and reset character counter."""
        self.text_editor.delete("1.0", tk.END)
        self.text_editor.tag_remove("non_word", "1.0", tk.END)
        self.text_editor.tag_remove("real_word", "1.0", tk.END)
        self.current_errors = []
        self._enforce_char_limit()
        self.status_label.config(text="Editor cleared. Ready for new input.")

    def load_sample_text(self):
        sample = (
            "The company reported a huge prophet in the first quarter as exporst "
            "and financal demand surged across Asian markets."
        )
        self.text_editor.delete("1.0", tk.END)
        self.text_editor.insert("1.0", sample)
        self._enforce_char_limit()
        self.run_spell_check()

    def run_spell_check(self):
        # clear existing highlights
        self.text_editor.tag_remove("non_word", "1.0", tk.END)
        self.text_editor.tag_remove("real_word", "1.0", tk.END)

        text = self.text_editor.get("1.0", "end-1c")
        self.current_errors = self.engine.check_text(text)

        for err in self.current_errors:
            start_idx = f"1.0 + {err['start']} chars"
            end_idx = f"1.0 + {err['end']} chars"
            tag = "non_word" if err["type"] == "Non-word Error" else "real_word"
            self.text_editor.tag_add(tag, start_idx, end_idx)

        self.status_label.config(
            text=f"Scan complete: Found {len(self.current_errors)} potential error(s). Click any highlighted word to fix."
        )

    def _on_error_click(self, event):
        # determine character offset where user clicked
        click_index = self.text_editor.index(f"@{event.x},{event.y}")
        char_offset = int(self.text_editor.count("1.0", click_index)[0])

        clicked_error = None
        for err in self.current_errors:
            if err["start"] <= char_offset <= err["end"]:
                clicked_error = err
                break

        if not clicked_error:
            return

        # build popup suggestion menu
        popup = tk.Menu(self.root, tearoff=0)
        popup.add_command(
            label=f"[{clicked_error['type']}] '{clicked_error['word']}'",
            state=tk.DISABLED,
        )
        popup.add_separator()

        if not clicked_error["suggestions"]:
            popup.add_command(label="No suggestions within Edit Distance <= 2", state=tk.DISABLED)
        else:
            for cand_word, dist, _ in clicked_error["suggestions"]:
                # preserve capitalization if original word started with uppercase
                display_word = (
                    cand_word.capitalize()
                    if clicked_error["word"][0].isupper()
                    else cand_word
                )
                popup.add_command(
                    label=f"{display_word}   (Min Edit Distance: {dist})",
                    command=lambda e=clicked_error, w=display_word: self._replace_word(e, w),
                )

        popup.tk_popup(event.x_root, event.y_root)

    def _replace_word(self, error_info, replacement: str):
        start_idx = f"1.0 + {error_info['start']} chars"
        end_idx = f"1.0 + {error_info['end']} chars"
        self.text_editor.delete(start_idx, end_idx)
        self.text_editor.insert(start_idx, replacement)
        self._enforce_char_limit()
        # rerun spell check to update offsets and remaining highlights
        self.run_spell_check()


if __name__ == "__main__":
    root = tk.Tk()
    app = SpellCheckerGUI(root)
    root.mainloop()
