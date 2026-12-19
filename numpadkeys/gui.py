"""Small Tk settings editor. The daemon hot-reloads the config when you press Save."""
import tkinter as tk
from tkinter import messagebox, ttk

from . import config

COMMON_KEYS = ["KP0", "KP1", "KP2", "KP3", "KP4", "KP5", "KP6", "KP7", "KP8", "KP9", "KPDOT",
               "KPENTER", "KPPLUS", "KPMINUS", "KPASTERISK", "KPSLASH", "COPILOT",
               "F13", "F14", "F15", "F16", "F17", "F18", "F19", "F20", "F21", "F22", "F24",
               "PROG1", "PROG2", "CALC", "MENU", "PRINT", "SCROLLLOCK", "PAUSE", "INSERT"]
WHEN_LABELS = {"Num Lock off": "numlock_off", "Num Lock on": "numlock_on", "Always": "always"}
WHEN_REV = {v: k for k, v in WHEN_LABELS.items()}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Numpad Keys")
        self.geometry("720x460")
        self.raw = config.load()
        self.raw.setdefault("mappings", {})

        cols = ("key", "type", "value", "when")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=12)
        for c, w in zip(cols, (90, 90, 360, 110)):
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=w)
        self.tree.pack(fill="both", expand=True, padx=8, pady=8)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        form = ttk.Frame(self)
        form.pack(fill="x", padx=8)
        self.key = ttk.Combobox(form, values=COMMON_KEYS, width=12)
        self.type = ttk.Combobox(form, values=config.ACTION_TYPES, width=9, state="readonly")
        self.value = ttk.Entry(form, width=40)
        self.when = ttk.Combobox(form, values=list(WHEN_LABELS), width=12, state="readonly")
        for i, (label, w) in enumerate((("Key", self.key), ("Action", self.type), ("Value", self.value), ("Active", self.when))):
            ttk.Label(form, text=label).grid(row=0, column=i, sticky="w")
            w.grid(row=1, column=i, padx=3, sticky="we")
        form.columnconfigure(2, weight=1)
        self.type.set("command")
        self.when.set("Num Lock off")

        hint = ("Value: a shell command, a key combo like ctrl+alt+t or playpause, or a URL. "
                "Run `numpadkeys detect` to find key names.")
        ttk.Label(self, text=hint, wraplength=700, foreground="#666").pack(anchor="w", padx=8, pady=4)

        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=8)
        ttk.Button(bar, text="Add / Update", command=self.upsert).pack(side="left")
        ttk.Button(bar, text="Delete", command=self.delete).pack(side="left", padx=6)
        ttk.Button(bar, text="Save", command=self.save).pack(side="right")
        self.refresh()

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for name, m in self.raw["mappings"].items():
            upper = name.upper().removeprefix("KEY_")
            when = m.get("when", "numlock_off" if upper in config.NUMLOCK_DEPENDENT else "always")
            self.tree.insert("", "end", iid=name, values=(name, m.get("type"), m.get("value", ""), WHEN_REV.get(when, when)))

    def on_select(self, _):
        sel = self.tree.selection()
        if not sel:
            return
        k, t, v, w = self.tree.item(sel[0], "values")
        self.key.set(k); self.type.set(t); self.when.set(w)
        self.value.delete(0, "end"); self.value.insert(0, v)

    def upsert(self):
        name = self.key.get().strip().upper()
        if not name:
            return
        entry = {"type": self.type.get(), "value": self.value.get(), "when": WHEN_LABELS[self.when.get()]}
        try:  # validate before accepting
            config.parse({"mappings": {name: entry}})
        except config.ConfigError as ex:
            messagebox.showerror("Invalid mapping", str(ex))
            return
        self.raw["mappings"][name] = entry
        self.refresh()

    def delete(self):
        for iid in self.tree.selection():
            self.raw["mappings"].pop(iid, None)
        self.refresh()

    def save(self):
        try:
            config.parse(self.raw)
        except config.ConfigError as ex:
            messagebox.showerror("Cannot save", str(ex))
            return
        config.save(self.raw)
        messagebox.showinfo("Saved", "Saved. The running daemon picks up changes automatically.")


def main():
    App().mainloop()
