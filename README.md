
## Snap of the Emulator for the Commander X16 8-bit computer

[![x16emu](https://github.com/popey/x16emu-snap/actions/workflows/test-snap-can-build.yml/badge.svg)](https://github.com/popey/x16emu-snap/actions)
[![x16emu](https://snapcraft.io/x16emu/badge.svg)](https://snapcraft.io/x16emu)
[![x16emu](https://snapcraft.io/x16emu/trending.svg?name=0)](https://snapcraft.io/x16emu)

This repo contains the build recipe to compile [x16-emulator](https://github.com/X16Community/x16-emulator) and [x16-roms](https://github.com/X16Community/x16-rom). It uses [cc65](https://github.com/cc65/cc65) to build the x16-rom bundle.

The recipe pins a matching r49 emulator and ROM pair, plus the lzsa build helper,
by full Git commit. Update the recipe version, both source commits and the ROM's
`RELEASE_VERSION` together in a reviewed PR after checking upstream compatibility.
Builds do not query Store channels or select moving branches. Edge publication
requires validation; stable promotion remains manual.

CI builds with LXD, runs the official snap review, installs strictly, and checks
installed source receipts, ROM hash, emulator version, a computed BASIC result,
rendered startup, clean close and reopening. The disposable test account owns all
fixtures. Runtime coverage excludes audio, SD-card images and game compatibility.

[![Get it from the Snap Store](https://snapcraft.io/static/images/badges/en/snap-store-black.svg)](https://snapcraft.io/x16emu)

Install on any [supported Linux](https://snapcraft.io/docs/installing-snapd) distribution easily via:-

`snap install x16emu`
