import customtkinter as ctk
import threading
import requests
import json
import time
from datetime import datetime
import tkinter as tk
from PIL import Image
import sys, os

def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

# ── Theme ──────────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "llama3.2"

#Theme Colors
BG_DEEP    = "#0a0a0f"
BG_PANEL   = "#111118"
BG_CARD    = "#16161f"
BG_INPUT   = "#1c1c28"
ACCENT     = "#7c6aff"
ACCENT2    = "#a78bfa"
ACCENT_DIM = "#3d3470"
USER_BUBBLE  = "#1e1a3a"
BOT_BUBBLE   = "#12121a"
TEXT_PRIMARY = "#e8e6ff"
TEXT_SEC     = "#8b87b8"
TEXT_DIM     = "#4a4768"
BORDER       = "#2a2640"
SUCCESS      = "#4ade80"
ERROR_COL    = "#f87171"

FONT_TITLE   = ("Georgia", 22, "bold")
FONT_HEADING = ("Georgia", 13)
FONT_BODY    = ("Courier New", 12)
FONT_SMALL   = ("Courier New", 10)
FONT_MONO    = ("Courier New", 11)
FONT_LABEL   = ("Courier New", 9)

#THINKING BUBBLE ANIMATION
class AnimatedDot(ctk.CTkLabel):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._dots = 0
        self._running = False

    def start(self):
        self._running = True
        self._animate()

    def stop(self):
        self._running = False
        self.configure(text="")

    def _animate(self):
        if not self._running:
            return
        dots = "⬤ " * (self._dots % 4)
        self.configure(text=dots or "  ")
        self._dots += 1
        self.after(400, self._animate)

#MESSAGE BUBBLE
class MessageBubble(ctk.CTkFrame):
    def __init__(self, master, role, content, timestamp, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.role = role
        is_user = role == "user"

        self.grid_columnconfigure(0, weight=1)

        # Outer row frame
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=0, column=0, sticky="ew", padx=0, pady=(4, 8))
        row.grid_columnconfigure(0 if is_user else 1, weight=1)

        # Avatar
        avatar_text = "YOU" if is_user else "AI"
        avatar_color = ACCENT if is_user else "#2d2d40"
        avatar = ctk.CTkLabel(
            row,
            text=avatar_text,
            font=("Courier New", 8, "bold"),
            width=36, height=36,
            fg_color=avatar_color,
            text_color=TEXT_PRIMARY if is_user else TEXT_SEC,
            corner_radius=6,
        )

        # Bubble
        bubble_color = USER_BUBBLE if is_user else BOT_BUBBLE
        bubble = ctk.CTkFrame(
            row,
            fg_color=bubble_color,
            corner_radius=12,
            border_width=1,
            border_color=ACCENT_DIM if is_user else BORDER,
        )

        # Header (role + time)
        header = ctk.CTkFrame(bubble, fg_color="transparent")
        header.pack(fill="x", padx=14, pady=(10, 4))

        role_lbl = ctk.CTkLabel(
            header,
            text="You" if is_user else "Llama 3.2",
            font=("Courier New", 10, "bold"),
            text_color=ACCENT2 if is_user else SUCCESS,
        )
        role_lbl.pack(side="left")

        ts_lbl = ctk.CTkLabel(
            header,
            text=timestamp,
            font=FONT_LABEL,
            text_color=TEXT_DIM,
        )
        ts_lbl.pack(side="right")

        # Separator
        sep = ctk.CTkFrame(bubble, height=1, fg_color=BORDER)
        sep.pack(fill="x", padx=14)

        # Content
        # Use a tk.Text for selectable, wrapping text
        text_frame = ctk.CTkFrame(bubble, fg_color="transparent")
        text_frame.pack(fill="both", expand=True, padx=14, pady=(8, 12))

        txt = tk.Text(
            text_frame,
            wrap="word",
            font=FONT_BODY,
            bg=bubble_color,
            fg=TEXT_PRIMARY,
            bd=0,
            highlightthickness=0,
            relief="flat",
            cursor="arrow",
            spacing1=2,
            spacing3=2,
            selectbackground=ACCENT_DIM,
            selectforeground=TEXT_PRIMARY,
        )
        txt.insert("1.0", content)
        txt.configure(state="disabled")
        txt.pack(fill="both", expand=True)

        # Auto-resize height
        txt.update_idletasks()
        lines = int(txt.index("end-1c").split(".")[0])
        txt.configure(height=max(1, lines))

        # Layout
        if is_user:
            avatar.grid(row=0, column=1, sticky="n", padx=(8, 0))
            bubble.grid(row=0, column=0, sticky="e", padx=(60, 8))
        else:
            avatar.grid(row=0, column=0, sticky="n", padx=(0, 8))
            bubble.grid(row=0, column=1, sticky="w", padx=(8, 60))


class ThinkingBubble(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(0, weight=1)

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=0, column=0, sticky="ew", padx=0, pady=(4, 8))
        row.grid_columnconfigure(1, weight=1)

        avatar = ctk.CTkLabel(
            row, text="AI",
            font=("Courier New", 8, "bold"),
            width=36, height=36,
            fg_color="#2d2d40",
            text_color=TEXT_SEC,
            corner_radius=6,
        )
        avatar.grid(row=0, column=0, sticky="n", padx=(0, 8))

        bubble = ctk.CTkFrame(
            row,
            fg_color=BOT_BUBBLE,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
        )
        bubble.grid(row=0, column=1, sticky="w", padx=(8, 60))

        inner = ctk.CTkFrame(bubble, fg_color="transparent")
        inner.pack(padx=18, pady=14)

        lbl = ctk.CTkLabel(inner, text="Thinking ", font=FONT_SMALL, text_color=TEXT_SEC)
        lbl.pack(side="left")

        self.dot = AnimatedDot(inner, text="", font=FONT_SMALL, text_color=ACCENT2)
        self.dot.pack(side="left")
        self.dot.start()

    def stop(self):
        self.dot.stop()


class LlamaChatApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MONKEY BOT")
        self.geometry("900x720")
        self.minsize(700, 500)
        self.configure(fg_color=BG_DEEP)
        self.iconbitmap(resource_path("logo.ico"))

        self.conversation_history = []
        self._thinking_bubble = None
        self._stream_bubble = None
        self._stream_txt_widget = None

        self._build_ui()
        self._check_ollama_status()

    # ── UI Construction ────────────────────────────────────────────────────────

    def _build_ui(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_chat_area()
        self._build_input_area()
        self._build_statusbar()

    def _build_header(self):
        hdr = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=0, height=64,
                           border_width=0)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)
        hdr.grid_columnconfigure(1, weight=1)

        # Logo mark
        logo_img = ctk.CTkImage(
            light_image=Image.open(resource_path("display.png")),
            dark_image=Image.open(resource_path("display.png")),
            size=(40, 40)  # ← adjust size as you like
        )
        logo = ctk.CTkLabel(hdr, image=logo_img, text="")
        logo.grid(row=0, column=0, padx=(20, 10), pady=14)

        # Title block
        title_block = ctk.CTkFrame(hdr, fg_color="transparent")
        title_block.grid(row=0, column=1, sticky="w")

        ctk.CTkLabel(
            title_block,
            text="LLAMA CHAT",
            font=("Courier New", 16, "bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_block,
            text="powered by Ollama · llama3.2",
            font=FONT_LABEL,
            text_color=TEXT_SEC,
        ).pack(anchor="w")

        # Controls
        ctrl = ctk.CTkFrame(hdr, fg_color="transparent")
        ctrl.grid(row=0, column=2, padx=20)

        self.status_dot = ctk.CTkLabel(ctrl, text="●", font=("Arial", 14), text_color=TEXT_DIM)
        self.status_dot.pack(side="left", padx=(0, 6))

        self.status_lbl = ctk.CTkLabel(ctrl, text="connecting...", font=FONT_SMALL, text_color=TEXT_DIM)
        self.status_lbl.pack(side="left", padx=(0, 16))

        clear_btn = ctk.CTkButton(
            ctrl, text="Clear", width=70, height=30,
            font=FONT_SMALL,
            fg_color=BG_INPUT, hover_color=BORDER,
            text_color=TEXT_SEC, border_width=1, border_color=BORDER,
            corner_radius=6,
            command=self._clear_chat,
        )
        clear_btn.pack(side="left")

        # Bottom border
        ctk.CTkFrame(self, height=1, fg_color=BORDER).grid(row=0, column=0, sticky="sew")

    def _build_chat_area(self):
        wrapper = ctk.CTkFrame(self, fg_color=BG_DEEP, corner_radius=0)
        wrapper.grid(row=1, column=0, sticky="nsew")
        wrapper.grid_rowconfigure(0, weight=1)
        wrapper.grid_columnconfigure(0, weight=1)

        self.scroll = ctk.CTkScrollableFrame(
            wrapper,
            fg_color=BG_DEEP,
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=ACCENT_DIM,
            corner_radius=0,
        )
        self.scroll.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        self.scroll.grid_columnconfigure(0, weight=1)

        # Welcome card
        self._show_welcome()

    def _show_welcome(self):
        card = ctk.CTkFrame(
            self.scroll,
            fg_color=BG_CARD,
            corner_radius=16,
            border_width=1,
            border_color=BORDER,
        )
        card.grid(row=0, column=0, sticky="ew", padx=60, pady=40)

        ctk.CTkLabel(
            card,
            text="⬡",
            font=("Georgia", 40),
            text_color=ACCENT,
        ).pack(pady=(28, 0))

        ctk.CTkLabel(
            card,
            text="Welcome to Llama Chat",
            font=("Georgia", 18, "bold"),
            text_color=TEXT_PRIMARY,
        ).pack(pady=(8, 4))

        ctk.CTkLabel(
            card,
            text="Your local AI assistant — private, fast, offline.",
            font=FONT_SMALL,
            text_color=TEXT_SEC,
        ).pack()

        tips = ctk.CTkFrame(card, fg_color=BG_INPUT, corner_radius=10)
        tips.pack(fill="x", padx=28, pady=(20, 28))

        for tip in [
            "→  Ask anything — code, writing, analysis",
            "→  Runs 100% locally via Ollama",
            "→  Press Enter or click Send to chat",
            "→  Shift+Enter for a new line",
        ]:
            ctk.CTkLabel(tips, text=tip, font=FONT_SMALL, text_color=TEXT_SEC,
                         anchor="w").pack(fill="x", padx=16, pady=3)

        self._welcome_card = card
        self._msg_row = 1  # next message goes here

    def _build_input_area(self):
        ctk.CTkFrame(self, height=1, fg_color=BORDER).grid(row=2, column=0, sticky="ew")

        panel = ctk.CTkFrame(self, fg_color=BG_PANEL, corner_radius=0)
        panel.grid(row=3, column=0, sticky="ew")
        panel.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(panel, fg_color="transparent")
        inner.grid(row=0, column=0, sticky="ew", padx=20, pady=14)
        inner.grid_columnconfigure(0, weight=1)

        # Text box
        input_frame = ctk.CTkFrame(
            inner,
            fg_color=BG_INPUT,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
        )
        input_frame.grid(row=0, column=0, sticky="ew", padx=(0, 12))

        self.input_box = tk.Text(
            input_frame,
            height=3,
            font=FONT_BODY,
            bg=BG_INPUT,
            fg=TEXT_PRIMARY,
            insertbackground=ACCENT2,
            bd=0,
            highlightthickness=0,
            relief="flat",
            wrap="word",
            padx=14,
            pady=10,
            selectbackground=ACCENT_DIM,
        )
        self.input_box.pack(fill="both", expand=True)
        self.input_box.bind("<Return>", self._on_enter)
        self.input_box.bind("<Shift-Return>", lambda e: None)
        self.input_box.focus()

        # Placeholder
        self._placeholder = "Ask Llama anything…"
        self._show_placeholder()
        self.input_box.bind("<FocusIn>",  self._hide_placeholder)
        self.input_box.bind("<FocusOut>", self._show_placeholder)

        # Send button
        self.send_btn = ctk.CTkButton(
            inner,
            text="Send  ↵",
            width=100, height=62,
            font=("Courier New", 12, "bold"),
            fg_color=ACCENT,
            hover_color=ACCENT2,
            text_color="#ffffff",
            corner_radius=12,
            command=self._send_message,
        )
        self.send_btn.grid(row=0, column=1)

        # Hint
        ctk.CTkLabel(
            panel,
            text="Enter to send · Shift+Enter for new line",
            font=FONT_LABEL,
            text_color=TEXT_DIM,
        ).grid(row=1, column=0, pady=(0, 8))

    def _build_statusbar(self):
        bar = ctk.CTkFrame(self, fg_color=BG_DEEP, corner_radius=0, height=22)
        bar.grid(row=4, column=0, sticky="ew")
        bar.grid_propagate(False)

        self.token_lbl = ctk.CTkLabel(
            bar,
            text="",
            font=FONT_LABEL,
            text_color=TEXT_DIM,
        )
        self.token_lbl.pack(side="right", padx=16)

    # ── Placeholder ────────────────────────────────────────────────────────────

    def _show_placeholder(self, event=None):
        if not self.input_box.get("1.0", "end-1c").strip():
            self.input_box.configure(fg=TEXT_DIM)
            self.input_box.delete("1.0", "end")
            self.input_box.insert("1.0", self._placeholder)

    def _hide_placeholder(self, event=None):
        if self.input_box.get("1.0", "end-1c") == self._placeholder:
            self.input_box.configure(fg=TEXT_PRIMARY)
            self.input_box.delete("1.0", "end")

    # ── Status ─────────────────────────────────────────────────────────────────

    def _check_ollama_status(self):
        def check():
            try:
                r = requests.get("http://localhost:11434/api/tags", timeout=3)
                if r.status_code == 200:
                    self.after(0, lambda: self._set_status(True))
                else:
                    self.after(0, lambda: self._set_status(False))
            except Exception:
                self.after(0, lambda: self._set_status(False))

        threading.Thread(target=check, daemon=True).start()
        self.after(10000, self._check_ollama_status)

    def _set_status(self, online: bool):
        if online:
            self.status_dot.configure(text_color=SUCCESS)
            self.status_lbl.configure(text="Ollama online", text_color=SUCCESS)
        else:
            self.status_dot.configure(text_color=ERROR_COL)
            self.status_lbl.configure(text="Ollama offline", text_color=ERROR_COL)

    # ── Messaging ──────────────────────────────────────────────────────────────

    def _on_enter(self, event):
        if not event.state & 0x1:  # shift not held
            self._send_message()
            return "break"

    def _get_input(self):
        txt = self.input_box.get("1.0", "end-1c").strip()
        if txt == self._placeholder:
            return ""
        return txt

    def _clear_input(self):
        self.input_box.configure(fg=TEXT_DIM)
        self.input_box.delete("1.0", "end")
        self.input_box.insert("1.0", self._placeholder)

    def _send_message(self):
        text = self._get_input()
        if not text:
            return

        # Hide welcome card
        if hasattr(self, "_welcome_card") and self._welcome_card.winfo_exists():
            self._welcome_card.grid_forget()

        self._clear_input()
        self.send_btn.configure(state="disabled", text="…")

        ts = datetime.now().strftime("%H:%M")
        self._add_bubble("user", text, ts)

        self.conversation_history.append({"role": "user", "content": text})
        self._show_thinking()

        threading.Thread(
            target=self._stream_response,
            daemon=True,
        ).start()

    def _add_bubble(self, role, content, ts):
        bubble = MessageBubble(
            self.scroll, role=role, content=content, timestamp=ts
        )
        bubble.grid(row=self._msg_row, column=0, sticky="ew", padx=10, pady=0)
        self._msg_row += 1
        self._scroll_bottom()

    def _show_thinking(self):
        self._thinking_bubble = ThinkingBubble(self.scroll)
        self._thinking_bubble.grid(row=self._msg_row, column=0, sticky="ew", padx=10)
        self._thinking_bubble_row = self._msg_row
        self._msg_row += 1
        self._scroll_bottom()

    def _hide_thinking(self):
        if self._thinking_bubble:
            self._thinking_bubble.stop()
            self._thinking_bubble.grid_forget()
            self._thinking_bubble.destroy()
            self._thinking_bubble = None
            self._msg_row -= 1

    def _stream_response(self):
        try:
            payload = {
                "model": MODEL,
                "messages": self.conversation_history,
                "stream": True,
            }
            response = requests.post(OLLAMA_URL, json=payload, stream=True, timeout=120)

            full_text = ""
            self.after(0, self._hide_thinking)
            self.after(50, self._create_stream_bubble)
            time.sleep(0.06)

            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        chunk = data.get("message", {}).get("content", "")
                        full_text += chunk
                        self.after(0, lambda c=chunk: self._append_stream(c))
                        if data.get("done"):
                            break
                    except json.JSONDecodeError:
                        pass

            self.conversation_history.append({"role": "assistant", "content": full_text})
            self.after(0, self._finish_stream)
            self.after(0, lambda: self.token_lbl.configure(
                text=f"~{len(full_text.split())} words"
            ))

        except requests.exceptions.ConnectionError:
            self.after(0, self._hide_thinking)
            self.after(0, lambda: self._add_bubble(
                "assistant",
                "⚠  Could not connect to Ollama.\n\nMake sure it is running:\n  ollama serve\n\nAnd that llama3.2 is pulled:\n  ollama pull llama3.2",
                datetime.now().strftime("%H:%M"),
            ))
            self.after(0, self._re_enable_input)
        except Exception as e:
            self.after(0, self._hide_thinking)
            self.after(0, lambda: self._add_bubble(
                "assistant",
                f"⚠  Error: {str(e)}",
                datetime.now().strftime("%H:%M"),
            ))
            self.after(0, self._re_enable_input)

    def _create_stream_bubble(self):
        ts = datetime.now().strftime("%H:%M")
        # Create a raw frame mimicking MessageBubble for streaming
        outer = ctk.CTkFrame(self.scroll, fg_color="transparent")
        outer.grid(row=self._msg_row, column=0, sticky="ew", padx=10, pady=(4, 8))
        outer.grid_columnconfigure(0, weight=1)
        self._msg_row += 1

        row = ctk.CTkFrame(outer, fg_color="transparent")
        row.grid(row=0, column=0, sticky="ew")
        row.grid_columnconfigure(1, weight=1)

        avatar = ctk.CTkLabel(row, text="AI", font=("Courier New", 8, "bold"),
                              width=36, height=36, fg_color="#2d2d40",
                              text_color=TEXT_SEC, corner_radius=6)
        avatar.grid(row=0, column=0, sticky="n", padx=(0, 8))

        bubble = ctk.CTkFrame(row, fg_color=BOT_BUBBLE, corner_radius=12,
                              border_width=1, border_color=BORDER)
        bubble.grid(row=0, column=1, sticky="ew", padx=(8, 60))

        header = ctk.CTkFrame(bubble, fg_color="transparent")
        header.pack(fill="x", padx=14, pady=(10, 4))
        ctk.CTkLabel(header, text="Llama 3.2", font=("Courier New", 10, "bold"),
                     text_color=SUCCESS).pack(side="left")
        ctk.CTkLabel(header, text=ts, font=FONT_LABEL, text_color=TEXT_DIM).pack(side="right")
        ctk.CTkFrame(bubble, height=1, fg_color=BORDER).pack(fill="x", padx=14)

        tf = ctk.CTkFrame(bubble, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=14, pady=(8, 12))

        self._stream_txt_widget = tk.Text(
            tf, wrap="word", font=FONT_BODY, bg=BOT_BUBBLE,
            fg=TEXT_PRIMARY, bd=0, highlightthickness=0,
            relief="flat", cursor="arrow", spacing1=2, spacing3=2,
            selectbackground=ACCENT_DIM, selectforeground=TEXT_PRIMARY,
            height=1,
        )
        self._stream_txt_widget.pack(fill="both", expand=True)
        self._stream_bubble = outer

    def _append_stream(self, chunk: str):
        if self._stream_txt_widget:
            self._stream_txt_widget.configure(state="normal")
            self._stream_txt_widget.insert("end", chunk)
            lines = int(self._stream_txt_widget.index("end-1c").split(".")[0])
            self._stream_txt_widget.configure(height=max(1, lines), state="disabled")
            self._scroll_bottom()

    def _finish_stream(self):
        self._stream_txt_widget = None
        self._stream_bubble = None
        self._re_enable_input()

    def _re_enable_input(self):
        self.send_btn.configure(state="normal", text="Send  ↵")
        self.input_box.focus()

    def _clear_chat(self):
        for widget in self.scroll.winfo_children():
            widget.destroy()
        self.conversation_history = []
        self._msg_row = 1
        self._show_welcome()
        self.token_lbl.configure(text="")

    def _scroll_bottom(self):
        self.scroll._parent_canvas.yview_moveto(1.0)


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = LlamaChatApp()
    app.mainloop()