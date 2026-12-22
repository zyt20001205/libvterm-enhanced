# libvterm-enhanced

A C terminal emulation library derived from [Neovim's libvterm fork](https://github.com/neovim/libvterm) of [libvterm](https://www.leonerd.org.uk/code/libvterm/).

- OSC 8 hyperlinks attach a URI to screen cells. Applications can retrieve the link with `vterm_screen_get_uri()`.
- ICU grapheme segmentation keeps combining marks and emoji sequences together, including across successive input writes. Cells store up to 32 code points and report the display width of the cluster.
- Faint (SGR 2/22) and overline (SGR 53/55) are available as cell attributes for renderers.

The public cell layout differs from upstream. Build consumers against the headers provided with this fork.

## Gallery

Both columns receive the same terminal input. The gallery compares the screen cells returned by upstream libvterm 0.3.3 and this fork.

### Links and text styles

The link target belongs to the cells containing `parser.c:42`. A renderer can use it to open the file or show a tooltip. Faint and overline apply to the middle word, then reset before the final word.

![The enhanced cells retain the target URI, faint intensity and overline.](gallery/terminal-styles.svg)

### Unicode cell width

The green bar marks the first column after each sample. “Split writes” sends the woman emoji first, then the joiner and laptop in a second write. The final row sends an `e` followed by ten combining accents.

![A family emoji occupies eight cells upstream and two in the enhanced library. The final cell retains six versus eleven code points.](gallery/unicode-cells.svg)

The fork also inherits Neovim's scrollback continuation flag. For example, when a long command wraps onto two rows and scrolls into history, a frontend can copy it as one line while preserving an explicit newline.

To preserve soft wraps when the screen grows, store the continuation flag from
`sb_pushline4` with each row. In `sb_popline4`, restore the newest row and its
flag through `bool *continuation`. Return 1 on success or 0 when history is empty.
Enable both callbacks after registering the table:

```c
vterm_screen_set_callbacks(screen, &callbacks, user);
vterm_screen_callbacks_has_pushline4(screen);
vterm_screen_callbacks_has_popline4(screen);
```

## Build and test

The library requires a C99 compiler, CMake 3.31 or later, and ICU (i18n and uc). The standalone test suite also uses Perl.

```sh
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build
ctest --test-dir build --output-on-failure
```

For a standalone library-only build, configure with `-DBUILD_TESTING=OFF`. When included with `add_subdirectory()`, link the `libvterm-enhanced` static target. Its include directory and link dependencies are supplied by CMake.

To regenerate the two gallery images, install upstream libvterm 0.3.3 and run `python gallery/compare.py` after the standalone build. For custom locations, pass `--original` and `--harness`. Run `python gallery/compare.py --sample` to print the ANSI sample in your current terminal.

## License

[MIT](LICENSE).
