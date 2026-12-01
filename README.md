# libvterm-enhanced

A C terminal emulation library derived from [Neovim's libvterm fork](https://github.com/neovim/libvterm) of [libvterm](https://www.leonerd.org.uk/code/libvterm/).

- OSC 8 hyperlinks attach a URI to screen cells. Applications can retrieve the link with `vterm_screen_get_uri()`.
- ICU grapheme segmentation keeps combining marks and emoji sequences together, including across successive input writes. Cells store up to 32 code points and report the display width of the cluster.
- Faint (SGR 2/22) and overline (SGR 53/55) are available as cell attributes for renderers.

The public cell layout differs from upstream. Build consumers against the headers provided with this fork.

## Build and test

The library requires a C99 compiler, CMake 3.31 or later, and ICU (i18n and uc). The standalone test suite also uses Perl.

```sh
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build
ctest --test-dir build --output-on-failure
```

For a standalone library-only build, configure with `-DBUILD_TESTING=OFF`. When included with `add_subdirectory()`, link the `libvterm-enhanced` static target. Its include directory and link dependencies are supplied by CMake.

## Visual comparison

Run `python examples/compare.py` in each terminal, using the same frontend, font, size, and theme for both builds. The sample prints identical OSC 8, SGR, and Unicode input. Hover over the link to check its target and compare the position of the bars after each emoji. The script also writes raw UTF-8 and escape sequences when redirected to a file.

## License

[MIT](LICENSE).
