# -*- coding: utf-8 -*-
"""Small ttk/Tk scrollbar adapter: visible only while its content overflows."""


def needs_scrollbar(first, last):
    """True when the view does not show the whole scrollable range."""
    try:
        return not (float(first) <= 1e-6 and float(last) >= 0.9995)
    except (TypeError, ValueError):
        return False


class AutoHideScrollbar:
    """Forward set(first,last) to a scrollbar, packing/unpacking it on overflow changes."""

    def __init__(self, bar):
        self.bar = bar
        self._manager = bar.winfo_manager()
        self._visible = bool(self._manager)
        self._options = {}
        self._order = []
        if self._manager == "pack":
            info = bar.pack_info()
            self._order = [str(w) for w in bar.master.pack_slaves()]
            info.pop("in", None)
            info.pop("before", None)
            info.pop("after", None)
            self._options = info

    def set(self, first, last):
        self.bar.set(first, last)
        self._sync(needs_scrollbar(first, last))

    def _sync(self, need):
        if need == self._visible:
            return
        if self._manager == "grid":
            if need:
                self.bar.grid()
            else:
                self.bar.grid_remove()
            self._visible = need
            return
        if self._manager != "pack":
            return
        if not need:
            self.bar.pack_forget()
            self._visible = False
            return
        opts = dict(self._options)
        later = self._order[self._order.index(str(self.bar)) + 1:] if str(self.bar) in self._order else []
        for path in later:
            try:
                sibling = self.bar.nametowidget(path)
            except Exception:
                continue
            if sibling.winfo_exists() and sibling.winfo_manager() == "pack":
                opts["before"] = sibling
                break
        self.bar.pack(**opts)
        self._visible = True
