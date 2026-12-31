# The Coal OS

A small system with windows, written in Coal from the first instruction after the firmware to the browser. No Linux inside,
no C, no library from anywhere else.

![Three windows, 884 KB of memory](screenshot.png)

```
os/build.sh --open        # in a window (QEMU)
os/build.sh stick.img     # an image for a USB stick or a disk
```

| | |
|---|---|
| Memory | 588 KB with one window, 844 KB with editor, file manager and shell. It starts with 2 MB (BIOS); UEFI firmware needs 64 MB itself |
| Starts | from USB stick, NVMe, SATA and IDE, with BIOS and UEFI (Secure Boot off) |
| Windows | up to 8, mouse or keyboard, half or full screen |
| Files | FAT32, so other systems can read the stick |
| Network | Intel cards (e1000, e1000e): DHCP, DNS, TCP, UDP, ping |
| USB | xHCI: sticks, keyboards, mice, plugged in and out while it runs |
| Programs | static Linux programs for x86-64, each in memory of its own. `programs/` has some, written in Coal |

## Keys

`Alt+Enter` new window, `Alt+Tab` next, `Alt+Q` close, `Alt+arrows` left, right, big, small, `Alt+Space` menu.
In the shell: `help`, Tab completes names, `keys us` or `keys de`.

## What is not there

- No Wi-Fi, no sound, no Bluetooth, no touchpads that are connected by I2C (most new laptops), no USB hubs.
- No https, so most of today's web is out of reach.
- One processor core, no fork and exec, no shared libraries, so big Linux programs don't run.
- It only uses a disk that `coal image` made, and never writes to any other.
- One user, no passwords.
- Tested in QEMU only. Nobody has started it on a real computer yet.

## How it is built

`main.coal` creates everything, from the bottom to the top. `ram`, `pci`, `usb`, `disk`, `fat`, `card` and `net` come from the
library, where every kernel can use them. `files`,
`screen`, `terminal`, `process`, `programs`, `shell`, `desk`. Each file only gets what it is handed there.
`test.py` starts five kinds of computers and uses them with keys and mouse.
