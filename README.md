 # 🐒 Monkey Bot — Local AI Chat Desktop App

A sleek, fully offline AI chatbot desktop app built with Python.  
No internet required. No subscriptions. Just you and your local LLM.

---

## ✨ Features

- 🌑 Premium dark UI built with CustomTkinter
- ⚡ Streaming responses — text appears as it's generated
- 💬 Multi-turn conversation memory
- 🔴 Live Ollama connection status indicator
- 📋 Selectable & copyable message text
- 🖼️ Custom logo & window icon
- 📦 Ships as a single `.exe` — no Python needed to run

---

## 📥 Download

👉 **[Download the latest release](../../releases/latest)**  
Just download `LlamaChat.exe` and run it. No install needed.

> ⚠️ Requires [Ollama](https://ollama.com) running locally with `llama3.2` pulled.

---

## 🚀 Quick Start (for developers)

### 1. Install Ollama
Download from https://ollama.com

### 2. Pull the model
```bash
ollama pull llama3.2
ollama serve
```

### 3. Run the app
```bash
pip install -r requirements.txt
python CHATBOT.py
```

---

## 🔨 Build the exe yourself

```powershell
pyinstaller --onefile --windowed --name "LlamaChat" `
  --icon="logo.ico" `
  --add-data "logo.ico;." `
  --add-data "display.png;." `
  --add-data "$(python -c 'import customtkinter, os; print(os.path.dirname(customtkinter.__file__))');customtkinter" `
  CHATBOT.py
```

Output will be in `dist/LlamaChat.exe`

---

## 🛠️ Built With

- [Python](https://python.org)
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)
- [Ollama](https://ollama.com)
- [Llama 3.2](https://ollama.com/library/llama3.2)
- [PyInstaller](https://pyinstaller.org)

---

## 📄 License

MIT License — free to use, modify, and share.
