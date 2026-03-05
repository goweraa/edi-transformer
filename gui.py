"""
EDI Transformer — tkinter GUI
Wraps the edi_transformer package pipeline in a desktop UI (zero new deps).

Run:
    cd edi-transformer
    PYTHONPATH=. python3 gui.py
"""

import json
import re
import threading
import tkinter as tk
from tkinter import filedialog, scrolledtext, ttk

from edi_transformer.parser import tokenize, parse_envelope
from edi_transformer.detector import detect_transaction_type
from edi_transformer.handlers import get_handler
from edi_transformer.errors import EDITransformerError, EDIParseError, UnsupportedTransactionError

# ── Colors (VS Code dark theme) ───────────────────────────────────────────────
BG       = "#1e1e1e"
FG       = "#d4d4d4"
TOOLBAR  = "#2d2d2d"
STATUS   = "#007acc"
SEL_BG   = "#264f78"
BORDER   = "#3c3c3c"

C_KEY    = "#9cdcfe"   # JSON keys
C_STR    = "#ce9178"   # string values
C_NUM    = "#b5cea8"   # number values
C_KW     = "#569cd6"   # true / false / null
C_BRACE  = "#da70d6"   # { } [ ]
C_ERROR  = "#f44747"   # error text

FONT_MONO = ("Consolas", 11)
FONT_UI   = ("Segoe UI", 10) if tk.TkVersion else ("TkDefaultFont", 10)


class EDITransformerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EDI Transformer")
        self.geometry("1100x680")
        self.minsize(800, 500)
        self.configure(bg=BG)

        self._type_var = tk.StringVar(value="Auto")
        self._status_var = tk.StringVar(value="Ready")
        self._output_text = ""   # last successful transform result

        self._build_toolbar()
        self._build_panes()
        self._build_statusbar()

        self.bind("<Control-Return>", lambda _e: self._on_transform())
        self.bind("<Control-o>", lambda _e: self._on_open())

    # ── Build UI ──────────────────────────────────────────────────────────────

    def _build_toolbar(self):
        bar = tk.Frame(self, bg=TOOLBAR, pady=6, padx=8)
        bar.pack(side=tk.TOP, fill=tk.X)

        # Left cluster
        left = tk.Frame(bar, bg=TOOLBAR)
        left.pack(side=tk.LEFT)

        self._btn_open = self._toolbar_btn(left, "Open File", self._on_open)
        self._btn_open.pack(side=tk.LEFT, padx=(0, 6))

        tk.Label(left, text="Type:", bg=TOOLBAR, fg=FG, font=FONT_UI).pack(side=tk.LEFT)
        self._type_combo = ttk.Combobox(
            left, textvariable=self._type_var,
            values=["Auto", "204", "214", "990"],
            state="readonly", width=7,
        )
        self._type_combo.pack(side=tk.LEFT, padx=(4, 12))

        self._btn_transform = self._toolbar_btn(left, "Transform  Ctrl+↵", self._on_transform, accent=True)
        self._btn_transform.pack(side=tk.LEFT, padx=(0, 6))

        self._btn_clear = self._toolbar_btn(left, "Clear", self._on_clear)
        self._btn_clear.pack(side=tk.LEFT)

        # Right label
        tk.Label(bar, text="project44  TIM", bg=TOOLBAR, fg="#555555",
                 font=("Segoe UI", 9, "italic")).pack(side=tk.RIGHT, padx=4)

    def _toolbar_btn(self, parent, text, command, accent=False):
        bg   = "#0e639c" if accent else "#3a3a3a"
        abg  = "#1177bb" if accent else "#4a4a4a"
        btn  = tk.Button(
            parent, text=text, command=command,
            bg=bg, fg=FG, activebackground=abg, activeforeground=FG,
            relief=tk.FLAT, padx=10, pady=4, font=FONT_UI, cursor="hand2",
            bd=0, highlightthickness=0,
        )
        return btn

    def _build_panes(self):
        paned = tk.PanedWindow(self, orient=tk.HORIZONTAL, bg=BORDER,
                               sashwidth=5, sashrelief=tk.FLAT)
        paned.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # ── Left pane ─────────────────────────────────────────────────────────
        left_frame = tk.Frame(paned, bg=BG)
        paned.add(left_frame, minsize=300, width=520)

        tk.Label(left_frame, text=" EDI Input", bg=TOOLBAR, fg="#9e9e9e",
                 font=FONT_UI, anchor="w").pack(fill=tk.X)

        self._input_text = scrolledtext.ScrolledText(
            left_frame,
            font=FONT_MONO, bg=BG, fg=FG,
            insertbackground=FG, selectbackground=SEL_BG,
            relief=tk.FLAT, bd=0, wrap=tk.NONE,
            undo=True,
        )
        self._input_text.pack(fill=tk.BOTH, expand=True)
        self._input_text.bind("<KeyRelease>", self._on_input_change)

        # ── Right pane ────────────────────────────────────────────────────────
        right_frame = tk.Frame(paned, bg=BG)
        paned.add(right_frame, minsize=300)

        header = tk.Frame(right_frame, bg=TOOLBAR)
        header.pack(fill=tk.X)
        tk.Label(header, text=" JSON Output", bg=TOOLBAR, fg="#9e9e9e",
                 font=FONT_UI, anchor="w").pack(side=tk.LEFT, fill=tk.X, expand=True)

        self._btn_copy = self._toolbar_btn(header, "Copy", self._on_copy)
        self._btn_copy.pack(side=tk.RIGHT, padx=(0, 2), pady=2)
        self._btn_save = self._toolbar_btn(header, "Save", self._on_save)
        self._btn_save.pack(side=tk.RIGHT, padx=(0, 2), pady=2)

        self._output_pane = scrolledtext.ScrolledText(
            right_frame,
            font=FONT_MONO, bg=BG, fg=FG,
            insertbackground=FG, selectbackground=SEL_BG,
            relief=tk.FLAT, bd=0, wrap=tk.NONE,
            state=tk.DISABLED,
        )
        self._output_pane.pack(fill=tk.BOTH, expand=True)
        self._configure_highlight_tags()

    def _build_statusbar(self):
        bar = tk.Frame(self, bg=TOOLBAR, pady=3, padx=8)
        bar.pack(side=tk.BOTTOM, fill=tk.X)
        tk.Label(bar, textvariable=self._status_var, bg=TOOLBAR, fg="#9e9e9e",
                 font=FONT_UI, anchor="w").pack(side=tk.LEFT)

    # ── Syntax highlighting tags ──────────────────────────────────────────────

    def _configure_highlight_tags(self):
        p = self._output_pane
        p.tag_configure("key",   foreground=C_KEY)
        p.tag_configure("str",   foreground=C_STR)
        p.tag_configure("num",   foreground=C_NUM)
        p.tag_configure("kw",    foreground=C_KW)
        p.tag_configure("brace", foreground=C_BRACE)
        p.tag_configure("error", foreground=C_ERROR)

    def _apply_highlighting(self):
        p = self._output_pane
        for tag in ("key", "str", "num", "kw", "brace", "error"):
            p.tag_remove(tag, "1.0", tk.END)

        content = p.get("1.0", tk.END)

        patterns = [
            # JSON keys  — "word":
            ("key",   r'"([^"\\]|\\.)*"\s*:'),
            # String values — ": "..."  (skip keys already matched by position)
            ("str",   r'(?<=:\s)"([^"\\]|\\.)*"'),
            # Bare string values after comma or bracket
            ("str",   r'(?<=[,\[\s])\s*"([^"\\]|\\.)*"'),
            # Numbers
            ("num",   r'\b-?\d+(\.\d+)?([eE][+-]?\d+)?\b'),
            # Keywords
            ("kw",    r'\b(true|false|null)\b'),
            # Braces / brackets
            ("brace", r'[{}\[\]]'),
        ]

        for tag, pattern in patterns:
            for m in re.finditer(pattern, content):
                start = f"1.0 + {m.start()} chars"
                end   = f"1.0 + {m.end()} chars"
                p.tag_add(tag, start, end)

    # ── Event handlers ────────────────────────────────────────────────────────

    def _on_open(self):
        path = filedialog.askopenfilename(
            title="Open EDI file",
            filetypes=[("EDI files", "*.edi *.txt *.x12"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
        except OSError as e:
            self._set_status(f"Error opening file: {e}", error=True)
            return
        self._input_text.delete("1.0", tk.END)
        self._input_text.insert("1.0", content)
        self._set_status(f"Loaded: {path}")

    def _on_transform(self):
        raw = self._input_text.get("1.0", tk.END).strip()
        if not raw:
            self._set_status("Nothing to transform — paste EDI or open a file.", error=True)
            return

        self._btn_transform.configure(state=tk.DISABLED, text="Transforming…")
        self._set_status("Transforming…")

        def worker():
            try:
                segments, sub_sep = tokenize(raw)
                envelope = parse_envelope(segments)
                tx_type_choice = self._type_var.get()
                tx_type = (detect_transaction_type(segments)
                           if tx_type_choice == "Auto"
                           else tx_type_choice)
                handler = get_handler(tx_type)
                result  = handler.transform(segments, envelope, sub_sep)
                output  = json.dumps(result, indent=2, ensure_ascii=False)
                seg_count = len(segments)
                self.after(0, lambda: self._display_output(output, tx_type, seg_count))
            except (EDIParseError, UnsupportedTransactionError, EDITransformerError) as exc:
                self.after(0, lambda: self._display_error(str(exc)))
            except Exception as exc:
                self.after(0, lambda: self._display_error(f"Unexpected error: {exc}"))

        threading.Thread(target=worker, daemon=True).start()

    def _on_clear(self):
        self._input_text.delete("1.0", tk.END)
        self._write_output("")
        self._output_text = ""
        self._set_status("Ready")

    def _on_copy(self):
        if not self._output_text:
            return
        self.clipboard_clear()
        self.clipboard_append(self._output_text)
        self._set_status("Copied to clipboard.")

    def _on_save(self):
        if not self._output_text:
            return
        path = filedialog.asksaveasfilename(
            title="Save JSON output",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._output_text)
            self._set_status(f"Saved: {path}")
        except OSError as e:
            self._set_status(f"Save failed: {e}", error=True)

    def _on_input_change(self, _event=None):
        # Re-enable transform button if it was left disabled somehow
        self._btn_transform.configure(state=tk.NORMAL, text="Transform  Ctrl+↵")

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _display_output(self, output: str, tx_type: str, seg_count: int):
        self._output_text = output
        self._write_output(output)
        self._apply_highlighting()
        self._set_status(f"Detected {tx_type}  ·  {seg_count} segments  ·  Ready")
        self._btn_transform.configure(state=tk.NORMAL, text="Transform  Ctrl+↵")

    def _display_error(self, message: str):
        self._output_text = ""
        self._write_output(message, error=True)
        self._set_status(f"Error: {message}", error=True)
        self._btn_transform.configure(state=tk.NORMAL, text="Transform  Ctrl+↵")

    def _write_output(self, text: str, error: bool = False):
        p = self._output_pane
        p.configure(state=tk.NORMAL)
        p.delete("1.0", tk.END)
        p.insert("1.0", text)
        if error:
            p.tag_add("error", "1.0", tk.END)
        p.configure(state=tk.DISABLED)

    def _set_status(self, message: str, error: bool = False):
        self._status_var.set(f"  {message}")


def main():
    app = EDITransformerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
