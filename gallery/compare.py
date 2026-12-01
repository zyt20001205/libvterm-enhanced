"""Generate the README gallery from upstream libvterm 0.3.3 and this fork."""

import argparse
import ctypes as c
from ctypes.util import find_library
from dataclasses import dataclass
from html import escape
import os
from pathlib import Path
import re
import subprocess
import sys


GALLERY = Path(__file__).resolve().parent
UNICODE = {
    "ASCII": ["AB|"],
    "Joined emoji": ["👩‍💻|"],
    "Family": ["👨‍👩‍👧‍👦|"],
    "Split writes": ["👩", "\u200d💻|"],
    "Combining marks": ["e" + "\u0301" * 10 + "|"],
}
STYLES = {
    "OSC 8 link": ["Build failed in \x1b]8;;https://example.org/src/parser.c#L42\x1b\\parser.c:42\x1b]8;;\x1b\\"],
    "Faint": ["Normal  \x1b[2mFaint\x1b[22m  Normal"],
    "Overline": ["Normal  \x1b[53mOverline\x1b[55m  Normal"],
}


@dataclass
class Cell:
    text: str
    dim: bool = False
    overline: bool = False
    uri: str = ""


class Rect(c.Structure):
    _fields_ = [(key, c.c_int) for key in ("start_row", "end_row", "start_col", "end_col")]


def original_cells(library, samples, columns):
    lib = c.CDLL(str(library))
    ptr, integer = c.c_void_p, c.c_int
    for name, result, arguments in [
        ("vterm_new", ptr, [integer, integer]),
        ("vterm_free", None, [ptr]),
        ("vterm_set_utf8", None, [ptr, integer]),
        ("vterm_obtain_screen", ptr, [ptr]),
        ("vterm_screen_reset", None, [ptr, integer]),
        ("vterm_input_write", c.c_size_t, [ptr, c.c_char_p, c.c_size_t]),
        ("vterm_screen_get_text", c.c_size_t, [ptr, ptr, c.c_size_t, Rect]),
    ]:
        function = getattr(lib, name)
        function.argtypes, function.restype = arguments, result
    vt = lib.vterm_new(25, 80)
    if not vt:
        raise MemoryError("vterm_new")
    try:
        lib.vterm_set_utf8(vt, 1)
        screen = lib.vterm_obtain_screen(vt)
        lib.vterm_screen_reset(screen, 1)
        rows = []
        for chunks in samples.values():
            lib.vterm_screen_reset(screen, 1)
            for chunk in chunks:
                payload = chunk.encode()
                lib.vterm_input_write(vt, payload, len(payload))
            cells = []
            for col in range(columns):
                rect = Rect(0, 1, col, col + 1)
                buffer = c.create_string_buffer(128)
                length = lib.vterm_screen_get_text(screen, buffer, len(buffer), rect)
                # Upstream 0.3.3 has no URI, dim or overline fields in its public cell.
                cells.append(Cell(buffer.raw[:length].decode()))
            rows.append(cells)
        return rows
    finally:
        lib.vterm_free(vt)


def enhanced_cells(harness, samples, columns, env):
    commands = ["INIT", "UTF8 1", "WANTSCREEN"]
    for chunks in samples.values():
        commands.append("RESET")
        commands.extend("PUSH " + chunk.encode().hex() for chunk in chunks)
        commands.extend(f"?screen_cell 0,{col}" for col in range(columns))
    output = subprocess.run([str(harness)], input="\n".join(commands) + "\n", text=True,
                            stdout=subprocess.PIPE, check=True, env=env)
    lines = [line for line in output.stdout.splitlines() if line != "DONE"]
    if len(lines) != len(samples) * columns:
        raise ValueError("Unexpected screen data from vterm-test-harness")
    cells = []
    for line in lines:
        match = re.fullmatch(r"\{([^}]*)\} width=\d+ attrs=\{([^}]*)\} .*?bg=\S+(?: uri=(.*))?", line)
        if not match:
            raise ValueError(f"Unexpected cell: {line}")
        codes, attrs, uri = match.groups()
        # Wide-character continuation cells use UINT32_MAX as a placeholder.
        value = "".join(chr(int(code, 16)) for code in codes.split(",") if code and code != "0xffffffff")
        cells.append(Cell(value, "D" in attrs, "O" in attrs, uri or ""))
    return [cells[i:i + columns] for i in range(0, len(cells), columns)]


def svg_text(x, y, value, size=15, color="#e3e9ee", font="system-ui, sans-serif"):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{color}">{escape(value)}</text>'


def draw(path, samples, original, enhanced):
    grid = samples is UNICODE
    height = 56 + 64 * len(samples)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 {height}" width="860" height="{height}">',
           f'<rect width="860" height="{height}" rx="10" fill="#202428"/>']
    for label, rows, left in [("Upstream libvterm 0.3.3", original, 158), ("libvterm-enhanced", enhanced, 515)]:
        svg.append(svg_text(left, 31, label, 18))
        for i, (name, cells) in enumerate(zip(samples, rows)):
            y = 77 + 64 * i
            if left == 158:
                svg.append(f'<path d="M16 {y - 27} H844" stroke="#39424a"/>')
                svg.append(svg_text(16, y, name, 15, "#b5c2cc"))
            for col, cell in enumerate(cells):
                x = left + col * (31 if grid else 10)
                if grid:
                    svg.append(f'<rect x="{x}" y="{y - 20}" width="31" height="27" fill="none" stroke="#424c55"/>')
                if not cell.text.strip():
                    continue
                color = "#e3e9ee"
                if cell.uri or cell.text == "|":
                    color = "#7dddc2"
                elif cell.dim:
                    color = "#8b9095"
                svg.append(svg_text(x + (3 if grid else 0), y, cell.text, 16, color, "monospace"))
                if cell.uri or cell.overline:
                    line_y = y + 2 if cell.uri else y - 14
                    svg.append(f'<path d="M{x} {line_y} h10" stroke="{color}"/>')
            if grid:
                width = next(col for col, cell in enumerate(cells) if cell.text == "|")
                caption = f"{width} cell" + ("s" if width != 1 else "")
                if name == "Combining marks":
                    caption += f" · {len(cells[0].text)} code points retained"
                svg.append(svg_text(left, y + 24, caption, 13, "#acbac6"))
            elif name == "OSC 8 link":
                uri = next((cell.uri for cell in cells if cell.uri), "")
                svg.append(svg_text(left, y + 22, uri or "No link target", 13, "#acbac6"))
    path.write_text("\n".join([*svg, "</svg>", ""]), encoding="utf-8")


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


def print_sample():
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="print the live ANSI sample")
    parser.add_argument("--original", help="path to the upstream shared library")
    root = Path(__file__).resolve().parents[1]
    binary = "vterm-test-harness" + (".exe" if os.name == "nt" else "")
    parser.add_argument("--harness", type=Path)
    args = parser.parse_args()
    if args.sample:
        print_sample()
    else:
        library = args.original or find_library("vterm") or find_library("libvterm-0")
        ucrt = Path("C:/msys64/ucrt64/bin")
        if not library and os.name == "nt" and (ucrt / "libvterm-0.dll").is_file():
            library = ucrt / "libvterm-0.dll"
        if not library:
            parser.error("supply --original or put upstream libvterm on PATH")
        harness = args.harness or next((p / binary for p in [root / "build", root / "cmake-build-debug"]
                                        if (p / binary).is_file()), None)
        if not harness or not harness.is_file():
            parser.error("build the standalone test harness first or supply --harness")
        env = os.environ.copy()
        if os.name == "nt" and Path(library).is_file():
            env["PATH"] = str(Path(library).resolve().parent) + os.pathsep + env["PATH"]
        for filename, samples, columns in [("terminal-styles.svg", STYLES, 28), ("unicode-cells.svg", UNICODE, 10)]:
            original = original_cells(library, samples, columns)
            enhanced = enhanced_cells(harness.resolve(), samples, columns, env)
            if samples is STYLES and not any(cell.uri for cell in enhanced[0]):
                parser.error("rebuild vterm-test-harness to include the gallery cell attributes")
            draw(GALLERY / filename, samples, original, enhanced)
            print(GALLERY / filename)
