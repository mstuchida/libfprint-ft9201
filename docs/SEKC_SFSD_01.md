# SEKC SFSD-01 on Ubuntu — experimental branch

This branch adds changes to support SEKC SFSD-01, which did not work with
the unmodified upstream driver. Use these instructions for SEKC SFSD-01 on Ubuntu 26.04.

## Device details and change

The upstream base is commit `858c9473a3040ebd0e1cdddf0cd35aa3c45d656a` from `destinqo/libfprint-ft9201`.

| Item | Tested configuration |
|---|---|
| Reader | SEKC SFSD-01 |
| USB ID | 2808:93a9 |
| AFE chip / sensor type | 0x95a8 / 14; warm start may report unknown 255 |
| Transfer geometry | 96×96, plus a two-byte header: 9218 bytes |
| Effective image | First 5120 pixels interpreted as 64×80 |
| Historical host | Mac mini 2018, Intel amd64, Ubuntu 26.04.1 LTS |
| Ubuntu source | 1:1.95.1+tod1-0ubuntu2 |

The driver keeps transfer and image dimensions separate.
It retains the original USB transfer size and uses the effective image dimensions for frames, templates, matching and capture.
The local layout rule checks the chip ID, transfer dimensions and sensor type.
The unknown-type warm-start condition remains broad and experimental.
Other products with the same USB ID have not been tested.

## Build steps

Do not use a host with working authentication as the build environment.
`prepare-source.py` stops if the output directory already exists.

```sh
sudo apt-get update
sudo apt-get install -y git build-essential dpkg-dev \
  gir1.2-gobject-2.0-dev gir1.2-gio-2.0-dev gobject-introspection \
  gtk-doc-tools libcairo-dev libglib2.0-dev libgudev-1.0-dev libgusb-dev \
  libpixman-1-dev libssl-dev meson ninja-build python3 python3-cairo \
  python3-gi python3-dbus systemd-dev umockdev libglib2.0-doc libgusb-doc \
  appstream libxml2-utils pkg-config patch

git clone --branch feature/sekc-sfsd-01 https://github.com/mstuchida/libfprint-ft9201.git
cd libfprint-ft9201

python3 packaging/ubuntu/scripts/check-source.py
python3 packaging/ubuntu/prepare-source.py work

meson setup work/source/build work/source --prefix=/usr --buildtype=release \
  -Ddoc=false -Ddrivers=all -Dudev_hwdb=enabled -Dudev_rules=enabled \
  -Dgtk-examples=false
meson compile -C work/source/build
meson test -C work/source/build --print-errorlogs --num-processes 1 --timeout-multiplier 5
sh packaging/ubuntu/scripts/test-synthetic.sh work/source work/source/build
```

## Firmware installation steps

Fingerprint reading requires an external firmware image at
`/lib/firmware/focaltech/ft9201.bin`. If a verified image is already installed and works on this unit, keep it.

Run the following commands in the directory containing
`ft9201-extract-firmware.py`.

The upstream download helper fetches a vendor driver and extracts its firmware image.

```sh
sudo apt-get install cabextract
python3 ft9201-extract-firmware.py --download -o ft9201.bin
sudo install -D -m 0644 ft9201.bin /lib/firmware/focaltech/ft9201.bin
```

Before `sudo install`, check the size and SHA-256 printed by the extractor.
The firmware recorded for the local ft9201.5 validation was 10368 bytes, with
SHA-256 `0999f2f41fda7f97bfaa7589b5ad6504c7ee068795aecd899f98f443e58342bb`.

Place the image before restarting fprintd or using the reader.
No firmware is bundled. Do not commit or redistribute the extracted `ft9201.bin` with this source project.
See [the upstream firmware methods](../README.md#the-mcu-firmware) for other extraction options.

## Driver installation steps

After the build succeeds and the firmware is in place, run the following commands from the repository root.
They use `work/source/build`, configured with `--prefix=/usr` in the build steps above.
These steps assume **fprintd** is already installed on the target Ubuntu system.

```sh
sudo meson install -C work/source/build
sudo ldconfig
sudo systemctl restart fprintd
systemctl --no-pager --full status fprintd
```

`meson install` installs the built libraries and the support files included in the build configuration.
`ldconfig` refreshes the shared-library cache.
Restarting fprintd lets it load the installed libraries.

These build and installation steps do not automatically enroll or delete fingerprints.
If fprintd recognizes the reader, you can enroll a fingerprint through
Ubuntu's standard **Settings → System → Users → Fingerprint Login** panel.
Whether the enrolled fingerprint can then be used for login or sudo depends on the existing authentication configuration of each service.
See [the GNOME fingerprint instructions](https://help.gnome.org/gnome-help/session-fingerprint.html) for the registration procedure.

## Authentication limitations

Always keep password authentication and recovery access.
Templates containing raw images are sensitive biometric data.
Old 96×96 templates are not compatible with the new effective layout.
Liveness or replay defenses have not been demonstrated, and population FAR or FRR for this device and image layout have not been evaluated.
Do not treat working verification as proof of safe OS authentication. USB fault, cancellation, multi-user, SSH and PAM fallback tests remain incomplete.

## License and reports

Original copyright notices and `COPYING` remain intact.
Driver changes and new preparation code retain LGPL-2.1-or-later; Ubuntu packaging retains its own existing terms.
This project is not endorsed by Ubuntu, libfprint or SEKC.
Report only sanitized errors and synthetic reproducers. Do not post templates, real images, features, USB serials, private logs, captures or credentials.
