"""Print the same UTF-8 and ANSI sample in two terminal frontends for comparison."""

import os
import sys


def write_sample():
    esc = "\x1b"
    link = f"{esc}]8;;https://example.org/{esc}\\"
    end_link = f"{esc}]8;;{esc}\\"
    lines = [
        "libvterm rendering sample", "",
        f"OSC 8       {link}Open example.org{end_link}",
        f"Intensity   Normal  |  {esc}[2mFaint{esc}[22m  |  Normal",
        f"Overline    Normal  |  {esc}[53mOverlined{esc}[55m  |  Normal",
        "", "Cell width  The bars should line up",
        "Reference   AB|CD|",
        "ZWJ emoji   👩‍💻|👩‍💻|",
        "Flag        🇨🇳|🇨🇳|",
        "Keycap      1️⃣|2️⃣|",
        "Family      👨‍👩‍👧‍👦|👨‍👩‍👧‍👦|",
    ]
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    if os.name == "nt" and sys.stdout.isatty():
        import ctypes
        import msvcrt
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = wintypes.HANDLE(msvcrt.get_osfhandle(sys.stdout.fileno()))
        mode = wintypes.DWORD()
        if kernel.GetConsoleMode(handle, ctypes.byref(mode)):
            if not kernel.SetConsoleMode(handle, mode.value | 0x0004):  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                write_sample()
            finally:
                kernel.SetConsoleMode(handle, mode.value)
            sys.exit(0)
    write_sample()
