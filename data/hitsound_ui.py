# -*- coding: utf-8 -*-
"""Hitsound manager dialog: inspect, replace, audition and restore game audio files."""
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from data.i18n import t
from data import hitsounds as hs
from data.autohide import AutoHideScrollbar


class HitsoundEditor:
    def __init__(self, app):
        self.app = app
        self.win = tk.Toplevel(app)
        self.win.title(t("Hitsound editor"))
        self.win.geometry("860x560")
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        top = tk.Frame(self.win)
        top.pack(fill="x", padx=14, pady=(12, 6))
        tk.Label(top, text=t("Hitsound editor"), font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(top, text=t("Replace WAV / OGG / MP3 hitsounds. Originals are kept once in Custom/orig/hitsounds; every change is snapshot-backed and appears in Operation log."),
                 fg="#555", anchor="w", justify="left").pack(anchor="w", pady=(3, 0))
        table = tk.Frame(self.win)
        table.pack(fill="both", expand=True, padx=14, pady=4)
        cols = ("group", "file", "format", "size", "status")
        self.tree = ttk.Treeview(table, columns=cols, show="headings", selectmode="browse", height=12)
        headings = {"group": t("Group"), "file": t("Current file"), "format": t("Format"),
                    "size": t("Size"), "status": t("Status")}
        widths = {"group": 90, "file": 280, "format": 80, "size": 110, "status": 150}
        for c in cols:
            self.tree.heading(c, text=headings[c])
            self.tree.column(c, width=widths[c], anchor="w" if c in ("group", "file", "status") else "center")
        sb = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self._table_scroll = AutoHideScrollbar(sb)
        self.tree.configure(yscrollcommand=self._table_scroll.set)
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._selection_changed())
        self.tree.bind("<Double-Button-1>", lambda _e: self.preview())
        self.detail_var = tk.StringVar(value=t("Select a hitsound."))
        tk.Label(self.win, textvariable=self.detail_var, anchor="w", justify="left", fg="#555",
                 wraplength=730).pack(fill="x", padx=14, pady=(4, 2))
        bar = tk.Frame(self.win)
        bar.pack(fill="x", padx=14, pady=(4, 12))
        self.replace_btn = tk.Button(bar, text=t("Replace audio…"), command=self.replace,
                                     bg="#2e7d32", fg="white", state="disabled")
        self.replace_btn.pack(side="left")
        self.restore_btn = tk.Button(bar, text=t("Restore this hitsound"), command=self.restore, state="disabled")
        self.restore_btn.pack(side="left", padx=(6, 0))
        self.play_btn = tk.Button(bar, text=t("Play"), command=self.preview, state="disabled")
        self.play_btn.pack(side="left", padx=(18, 0))
        self.stop_btn = tk.Button(bar, text=t("Stop"), command=self.stop)
        self.stop_btn.pack(side="left", padx=(6, 0))
        tk.Button(bar, text=t("Restore all hitsounds"), command=self.restore_all).pack(side="right")
        tk.Button(bar, text=t("Close"), command=self.close).pack(side="right", padx=(0, 6))
        self.refresh()
        self.win.update_idletasks()
        self.win.minsize(max(760, self.win.winfo_reqwidth()), max(460, self.win.winfo_reqheight()))

    def _entries(self):
        return {e["key"]: e for e in hs.list_hitsounds(self.app.output_root)}

    def _selected(self):
        sel = self.tree.selection()
        return sel[0] if sel else None

    def refresh(self, keep=None):
        keep = keep or self._selected()
        self.entries = self._entries()
        self.tree.delete(*self.tree.get_children())
        for key, e in self.entries.items():
            size = e.get("size")
            size_txt = "—" if size is None else ("%.1f KB" % (size / 1024.0) if size >= 1024 else "%d B" % size)
            status = t("Replaced") if e.get("replaced") else (t("Missing") if e.get("missing") else t("Original / present"))
            self.tree.insert("", "end", iid=key, values=(e.get("group", ""), e.get("filename") or "—",
                                                          (e.get("format") or "—").upper(), size_txt, status))
        if keep in self.entries:
            self.tree.selection_set(keep)
            self.tree.see(keep)
        self._selection_changed()

    def _selection_changed(self):
        key = self._selected()
        e = self.entries.get(key) if key else None
        for b in (self.replace_btn, self.restore_btn, self.play_btn):
            b.configure(state="normal" if e else "disabled")
        self.restore_btn.configure(state="normal" if e and (e.get("replaced") or e.get("files")) else "disabled")
        if not e:
            self.detail_var.set(t("Select a hitsound."))
            return
        self.detail_var.set(t("Key: %s   |   Files: %s") % (e["key"], ", ".join(f["name"] for f in e.get("files") or []) or t("none")))

    def _run(self, tag, label, func):
        info = self.app.run_apply(func, self.app.output_root, tag=tag, label=label)
        if info:
            self.refresh()
        return info

    def replace(self):
        key = self._selected()
        if not key:
            return
        path = filedialog.askopenfilename(title=t("Choose replacement audio"),
                                          filetypes=[(t("Audio files"), "*.wav *.ogg *.mp3"), (t("All files"), "*.*")])
        if not path:
            return
        check = hs.validate_import(path)
        if not check.get("ok"):
            messagebox.showerror(t("Replace audio…"), check.get("error") or t("Unsupported audio file."))
            return
        label = ("Replace hitsound: %s" % key, "替换音效：%s" % key)
        self._run("hitsound.replace", label, lambda root, dry_run=False: hs.replace_hitsound(root, key, path))

    def restore(self):
        key = self._selected()
        if key:
            self._run("hitsound.restore", ("Restore hitsound: %s" % key, "还原音效：%s" % key),
                      lambda root, dry_run=False: hs.restore_hitsound(root, key))

    def restore_all(self):
        self._run("hitsound.restore_all", ("Restore all hitsounds", "还原全部音效"),
                  lambda root, dry_run=False: hs.restore_all_hitsounds(root))

    def preview(self):
        key = self._selected()
        e = self.entries.get(key) if key else None
        if not e or not e.get("files"):
            return
        path = os.path.join(self.app.output_root, e["files"][0]["name"])
        result = hs.preview_audio(path)
        if not result.get("ok"):
            messagebox.showinfo(t("Play"), result.get("error") or t("No audio backend available."))

    def stop(self):
        hs.stop_preview()

    def close(self):
        try:
            hs.stop_preview()
        except Exception:
            pass
        try:
            self.app._hitsound_editor = None
        except Exception:
            pass
        self.win.destroy()
