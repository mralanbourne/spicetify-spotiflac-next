import os
import tkinter as tk

root = tk.Tk(className="SpotBye")
entry = tk.Entry(root)
entry.insert(0, "replace this")
entry.pack()
ready = False


def search(event):
    global ready
    entry.focus_set()
    ready = True
    return "break"


def submit(event):
    global ready
    if ready:
        with open(os.environ["SFN_RESULTS"], "a") as out:
            print(entry.get(), file=out)
    ready = False


root.bind("<Control-l>", search)
entry.bind("<Control-a>", lambda event: (entry.select_range(0, "end"), "break")[1])
entry.bind("<Return>", submit)
root.mainloop()
