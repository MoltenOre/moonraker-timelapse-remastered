# Installation

This guide explains how to install the Moonraker-timelapse component.
Moonraker and Klipper must already be installed.

## Installing the component

Connect to your printer host via SSH and run:

```bash
cd ~
git clone https://github.com/MoltenOre/moonraker-timelapse-remastered.git
cd ~/moonraker-timelapse-remastered
make install
```

The installer requires sudo access, installs `wget`, and may offer to install
`ffmpeg`. It stops and restarts Moonraker and Klipper and links the component and
macro files into their respective directories. **Do not install while printing.**
Back up any existing timelapse component or macro files before running it: the
installer may replace them.

> **NOTE:** The script assumes that Klipper and Moonraker are installed at
> `${HOME}/klipper` and `${HOME}/moonraker`.

> **NOTE:** Render functionality depends on ffmpeg in '/usr/bin/ffmpeg'.
> MainsailOS and fluiddPi have it installed there already. If you setup your OS
> manually you need to install ffmpeg manually too, to use the render function!
> To do so run: `sudo apt install ffmpeg`. If you have installed ffmpeg in a different
> directory you can specify the 'ffmpeg_binary_path' in moonraker.conf in the
> [timelapse] section

## Enable updating with moonraker update manager

To enable updates for this checkout, add the following to `moonraker.conf` and
restart Moonraker. If an `[update_manager timelapse]` section already exists,
replace it rather than adding a second section.

```ini
# moonraker.conf

[update_manager timelapse]
type: git_repo
primary_branch: main
path: ~/moonraker-timelapse-remastered
origin: https://github.com/MoltenOre/moonraker-timelapse-remastered.git
managed_services: klipper moonraker
```

## Migrating from the original repository

1. Stop printing and back up your Moonraker and Klipper configuration, any
   customized timelapse macro or component, and any local changes in the old
   checkout. The installer replaces the links or files used by the active
   component and macro.
2. Follow [Installing the component](#installing-the-component). This creates
   a separate `~/moonraker-timelapse-remastered` checkout; it does not remove
   the original `~/moonraker-timelapse` checkout.
3. Keep your existing `[timelapse]` settings in `moonraker.conf` and the
   `[include timelapse.cfg]` line in `printer.cfg`. Review any customizations
   before applying them to the new component or macro.
4. Replace the old `[update_manager timelapse]` section with the remastered
   configuration above, or remove the old section if you do not want update
   manager integration. Restart Moonraker after changing its configuration.
5. Verify the component and macros work before removing the old checkout or
   its backups.

# Configuration

Please see [configuration.md](configuration.md) for details on how to
configure the timelapse component.


# Install gphoto2 if an External camara is to be used like a Nikon D40

```bash
# Debian/Ubuntu/Raspbian
sudo apt-get update
sudo apt-get install gphoto2
```

## Support for gphoto2

For issues:
1. Check `moonraker.log` for errors
2. Test gphoto2 manually: `gphoto2 --camera '{Model}' --capture-image-and-download --filename '/tmp/test_Image000001.jpg'`
3. Verify camera compatibility at: http://gphoto.org/proj/libgphoto2/support.php