"""Tests for install.sh. It runs for real, but against a throwaway $HOME and a
PATH whose first entry holds fake pacman, sudo, yay, hyprctl, killall...
Each fake logs how it was called, so the tests check what the installer
asked for without installing, reloading or killing anything."""

import os
import pty
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
INSTALL = REPO / "install.sh"

# Every fake appends "name args" to $FAKE_LOG. $FAKE_MISSING lists the packages
# pacman -T reports as missing; installing one removes it from that file.
FAKES = {
    "pacman": """
        if [ "$1" = -T ]; then
            shift
            for p in "$@"; do grep -qx -- "$p" "$FAKE_MISSING" && echo "$p"; done
            exit 0
        fi
        if [ "$1" = -S ]; then
            shift 2
            for p in "$@"; do sed -i "/^$p\\$/d" "$FAKE_MISSING"; done
        fi
    """,
    "yay": """
        [ -n "${FAKE_AUR_FAIL:-}" ] && exit 1
        shift 2
        for p in "$@"; do sed -i "/^$p\\$/d" "$FAKE_MISSING"; done
    """,
    "sudo": 'exec "$@"',
    # No `version` answer: Hyprland "not running", so the plugin check skips.
    # FAKE_RELOAD_FAIL: Hyprland refuses the reload.
    # Queries with -j get an empty JSON list: no monitors, no windows.
    "hyprctl": '[ "$1" = dispatch ] && echo ok; [ "$1" = version ] && exit 1; '
               '[ "$1" = reload ] && [ -n "${FAKE_RELOAD_FAIL:-}" ] && { echo "no socket" >&2; exit 1; }; '
               'case " $* " in *" -j "*) echo "[]" ;; esac; exit 0',
    "hyprpm": "",
    "killall": "",
    "pgrep": "",      # Waybar "up" at once: bar-restart.sh skips its 3 s wait
    "qs": "exit 1",   # Quickshell "not running": install.sh writes the flag itself
    "fc-cache": "",
    "notify-send": "",
    "rgb-sync.sh": "",
    "gsettings": "",
    # Writes one of the cached palette files, as a real run writes them all.
    "wallust": 'mkdir -p "$HOME/.cache/wallust/colors"; echo fresh > "$HOME/.cache/wallust/colors/colors-waybar.css"',
}


@pytest.fixture
def env(tmp_path):
    fakes = tmp_path / "fakebin"
    fakes.mkdir()
    for name, body in FAKES.items():
        script = fakes / name
        script.write_text(f'#!/bin/bash\necho "{name} $*" >> "$FAKE_LOG"\n{body}\n')
        script.chmod(0o755)
    home = tmp_path / "home"
    home.mkdir()
    (tmp_path / "missing").write_text("")
    (tmp_path / "log").write_text("")
    environ = {k: v for k, v in os.environ.items()
               if not k.startswith(("XDG_CONFIG", "HYPRLAND_"))}
    environ.update(HOME=str(home), PATH=f"{fakes}:{os.environ['PATH']}",
                   FAKE_LOG=str(tmp_path / "log"), FAKE_MISSING=str(tmp_path / "missing"))
    return environ


def missing(env, *pkgs):
    Path(env["FAKE_MISSING"]).write_text("".join(f"{p}\n" for p in pkgs))


def log(env):
    return Path(env["FAKE_LOG"]).read_text().splitlines()


def run(env, *args):
    """Without a terminal on stdin, as from a pipe."""
    return subprocess.run(["bash", str(INSTALL), *args], env=env, text=True,
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=60)


def run_tty(env, *args, answers):
    """With a terminal on stdin, answering the prompts in order."""
    master, slave = pty.openpty()
    try:
        os.write(master, "".join(f"{a}\n" for a in answers).encode())
        return subprocess.run(["bash", str(INSTALL), *args], env=env, text=True,
                              stdin=slave, capture_output=True, timeout=60)
    finally:
        os.close(master)
        os.close(slave)


def test_check_with_everything_installed(env):
    result = run(env, "check")
    assert result.returncode == 0
    assert "All packages installed" in result.stdout
    assert "MISSING PACKAGES" not in result.stdout


def test_check_alone_reports_without_asking(env):
    missing(env, "jq", "wallust")
    result = run(env, "check")
    assert result.returncode == 0
    assert "MISSING PACKAGES" in result.stdout
    assert "jq" in result.stdout and "wallust" in result.stdout
    assert "Install them now?" not in result.stdout + result.stderr
    assert not any(line.startswith(("sudo", "yay")) for line in log(env))


def test_stops_without_a_terminal_before_copying(env):
    missing(env, "jq")
    result = run(env, "check", "config")
    assert result.returncode == 1
    assert "Install stopped" in result.stdout
    assert not (Path(env["HOME"]) / ".config" / "hypr").exists()


def test_installs_then_asks_to_continue_with_what_failed(env):
    env["FAKE_AUR_FAIL"] = "1"
    missing(env, "jq", "wallust")
    result = run_tty(env, "check", "config", answers=["y", "n"])
    assert result.returncode == 1
    assert "sudo pacman -S --needed jq" in log(env)
    assert "yay -S --needed wallust" in log(env)
    # jq went in, wallust did not: only wallust is left to ask about.
    assert "Continue the install without them?" in result.stderr
    assert Path(env["FAKE_MISSING"]).read_text() == "wallust\n"
    assert not (Path(env["HOME"]) / ".config" / "hypr").exists()


def test_declining_both_prompts_installs_nothing(env):
    missing(env, "jq")
    result = run_tty(env, "check", "config", answers=["n", "n"])
    assert result.returncode == 1
    assert not any(line.startswith("sudo") for line in log(env))


def test_with_deps_installs_without_asking_and_goes_on(env):
    missing(env, "jq")
    result = run(env, "check", "config", "--with-deps")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Install them now?" not in result.stdout + result.stderr
    assert "sudo pacman -S --needed jq" in log(env)
    assert (Path(env["HOME"]) / ".config" / "hypr" / "hyprland.lua").exists()


def test_check_alone_with_deps_installs(env):
    missing(env, "jq")
    result = run(env, "check", "--with-deps")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "sudo pacman -S --needed jq" in log(env)
    assert "Re-run with --with-deps" not in result.stdout


def test_a_failed_step_is_reported_not_passed_over(env):
    # geometry.sh finds no monitor through the fake hyprctl and gives up.
    result = run(env, "config", "lockscreen")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "geometry.sh failed:" in result.stdout
    assert "Installation complete" not in result.stdout and "Done." not in result.stdout
    assert "~/.config/hypr/hyprlock/geometry.sh" in result.stdout.split("things left to do")[1]


def test_a_failed_reload_is_reported(env):
    env["FAKE_RELOAD_FAIL"] = "1"
    result = run(env, "config")
    assert "hyprctl failed: no socket" in result.stdout
    assert "hyprctl reload" in result.stdout.split("things left to do")[1]


def test_config_regenerates_the_bars_and_says_so(env):
    # The Waybar config is built from bars.json, which config just copied.
    result = run(env, "config")
    assert "monitors:" in result.stdout                     # monitors.sh apply ran and spoke
    assert "monitors.sh failed" not in result.stdout
    assert (Path(env["HOME"]) / ".config" / "waybar" / "config").exists()


def test_config_links_bin_on_path_and_lib_off_it(env):
    result = run(env, "config")
    assert result.returncode == 0, result.stdout + result.stderr
    home = Path(env["HOME"])
    bin_links = {p.name for p in (home / ".local" / "bin").iterdir()}
    lib_links = {p.name for p in (home / ".local" / "lib" / "hyprflow").iterdir()}
    assert "monitors.sh" in bin_links
    assert "battery-hub.py" in lib_links and "session-manager.py" in lib_links
    assert "battery-hub.py" not in bin_links
    assert "__pycache__" not in lib_links


def test_config_removes_only_dangling_links_into_the_repo(env):
    bin_dir = Path(env["HOME"]) / ".local" / "bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "moved.sh").symlink_to(REPO / "bin" / "moved.sh")
    (bin_dir / "someone-else").symlink_to("/nonexistent/tool")
    run(env, "config")
    lib_dir = Path(env["HOME"]) / ".local" / "lib" / "hyprflow"
    (lib_dir / "gone.py").symlink_to(REPO / "lib" / "gone.py")
    run(env, "config")
    assert not (bin_dir / "moved.sh").is_symlink()
    assert not (lib_dir / "gone.py").is_symlink()
    assert (bin_dir / "someone-else").is_symlink()


def test_config_never_touches_the_real_session(env):
    run(env, "config")
    calls = log(env)
    assert "hyprctl reload" in calls
    assert "killall -w waybar" in calls
    assert "hyprctl dispatch hl.dsp.exec_cmd(\"waybar\")" in calls


# Generated on the machine, so config never copies the repo's starting copy over
# them. The palette is left alone; the layout and bars are rebuilt from the
# saved monitor profile by monitors.sh apply, which config now runs.
PALETTE = ["hypr/colors.lua", "cava/themes/wallust"]
LAYOUT = ["hypr/monitors_active.lua", "waybar/config"]


def seed(env, paths):
    config = Path(env["HOME"]) / ".config"
    for path in paths:
        (config / path).parent.mkdir(parents=True, exist_ok=True)
        (config / path).write_text("mine\n")
        os.utime(config / path, ns=(1_000_000_000, 1_000_000_000))
    return config


def test_config_never_touches_the_palette(env):
    config = seed(env, PALETTE)
    run(env, "config")
    assert {p: (config / p).read_text() for p in PALETTE} == {p: "mine\n" for p in PALETTE}
    assert {p: (config / p).stat().st_mtime_ns for p in PALETTE} == {p: 1_000_000_000 for p in PALETTE}


def test_config_never_puts_the_generic_layout_over_a_machine_one(env):
    # Hyprland reloads on every config change: a moment with the repo's generic
    # monitors_active.lua in place switched every screen to it and back. The
    # layout may be rebuilt from the profile, never replaced by that copy.
    config = seed(env, LAYOUT)
    run(env, "config")
    for path in LAYOUT:
        assert (config / path).read_bytes() != (REPO / "dotconfig" / path).read_bytes(), path


def test_a_fresh_config_gets_the_starting_palette_and_a_layout(env):
    run(env, "config")
    config = Path(env["HOME"]) / ".config"
    for path in PALETTE:
        assert (config / path).read_bytes() == (REPO / "dotconfig" / path).read_bytes(), path
    for path in LAYOUT:
        assert (config / path).exists(), path


def test_theme_keeps_the_palette_wallust_just_wrote(env):
    result = run(env, "config", "theme")
    assert result.returncode == 0, result.stdout + result.stderr
    cache = Path(env["HOME"]) / ".cache" / "wallust" / "colors"
    assert (cache / "colors-waybar.css").read_text() == "fresh\n"
    # What wallust did not write is filled in from the repo.
    assert (cache / "colors-rofi-sh.conf").read_bytes() == \
        (REPO / "dotconfig" / "wallust" / "colors" / "colors-rofi-sh.conf").read_bytes()


def test_theme_turns_gtk_apps_dark(env):
    run(env, "config", "theme")
    calls = log(env)
    assert "gsettings set org.gnome.desktop.interface color-scheme prefer-dark" in calls
    assert "gsettings set org.gnome.desktop.interface gtk-theme Adwaita-dark" in calls


def test_theme_sets_the_default_cursor_from_env_lua(env):
    run(env, "config", "theme")
    index = Path(env["HOME"]) / ".icons" / "default" / "index.theme"
    assert index.read_text() == "[Icon Theme]\nInherits=Bibata-Modern-Classic\n"


def test_config_ships_dark_qt_and_the_pinentry_choice(env):
    run(env, "config")
    config = Path(env["HOME"]) / ".config"
    for version in (5, 6):
        text = (config / f"qt{version}ct" / f"qt{version}ct.conf").read_text()
        assert "style=Fusion" in text and "colors/darker.conf" in text
        # qt*ct needs the stylesheet path absolute; the repo writes it with ~.
        sheet = f"{env['HOME']}/.config/qt{version}ct/qss/hyprflow.qss"
        assert f"stylesheets={sheet}" in text
        assert Path(sheet).exists()
    assert (config / "pinentry" / "preexec").exists()


def test_the_package_files_are_the_list_install_sh_checks(env):
    """install.sh reads packages/*.txt, comments and blank lines aside."""
    missing(env, "wallust", "qt6ct")
    result = run(env, "check")
    assert "qt6ct" in result.stdout and "wallust" in result.stdout
    calls = [line for line in log(env) if line.startswith("pacman -T")]
    listed = set(calls[0].split()[2:]) | set(calls[1].split()[2:])
    for name in ("pacman.txt", "aur.txt"):
        for line in (REPO / "packages" / name).read_text().splitlines():
            package = line.split("#")[0].strip()
            if package:
                assert package in listed, package


def test_the_readme_copy_and_paste_lines_match_the_package_files():
    """The README lists the packages in full, to copy and paste from anywhere;
    this keeps that copy in step with packages/*.txt."""
    readme = (REPO / "README.md").read_text()
    for name, command in (("pacman.txt", "sudo pacman -S --needed "), ("aur.txt", "yay -S --needed ")):
        wanted = [line.split("#")[0].strip() for line in (REPO / "packages" / name).read_text().splitlines()]
        wanted = [package for package in wanted if package]
        line = next(line for line in readme.splitlines() if line.startswith(command))
        assert line[len(command):].split() == wanted, f"README out of step with packages/{name}"


def test_bar_quickshell_sets_the_flag_and_tells_quickshell(env):
    flag = Path(env["HOME"]) / ".local" / "state" / "hyprflow" / "qs-bar"
    result = run(env, "config", "--bar=quickshell")
    assert result.returncode == 0
    assert flag.exists()
    assert "qs -c hyprflow ipc call bar enable" in log(env)
    assert "Bar: Quickshell" in result.stdout


def test_bar_waybar_removes_the_flag(env):
    flag = Path(env["HOME"]) / ".local" / "state" / "hyprflow" / "qs-bar"
    flag.parent.mkdir(parents=True)
    flag.touch()
    run(env, "config", "--bar=waybar")
    assert not flag.exists()
    assert "qs -c hyprflow ipc call bar disable" in log(env)


def test_config_alone_leaves_the_bar_as_it_is(env):
    flag = Path(env["HOME"]) / ".local" / "state" / "hyprflow" / "qs-bar"
    flag.parent.mkdir(parents=True)
    flag.touch()
    run(env, "config")
    assert flag.exists()
    assert not any(line.startswith("qs ") for line in log(env))


def test_an_unknown_bar_is_refused(env):
    assert run(env, "config", "--bar=polybar").returncode == 1


def test_config_leaves_nvim_alone(env):
    result = run(env, "config")
    assert result.returncode == 0, result.stdout + result.stderr
    assert not (Path(env["HOME"]) / ".config" / "nvim").exists()


def test_nvim_installs_on_a_fresh_machine(env):
    result = run(env, "nvim")
    assert result.returncode == 0, result.stdout + result.stderr
    nvim = Path(env["HOME"]) / ".config" / "nvim"
    for path in ("init.lua", "lazy-lock.json", "lua/mappings.lua"):
        assert (nvim / path).read_bytes() == (REPO / "dotconfig" / "nvim" / path).read_bytes()


def test_nvim_keeps_an_existing_config_unless_told(env):
    config = seed(env, ["nvim/init.lua"])
    assert "Skipped" in run(env, "nvim").stdout
    assert "Skipped" in run_tty(env, "nvim", answers=["n"]).stdout
    assert (config / "nvim" / "init.lua").read_text() == "mine\n"
    assert not list(config.glob("nvim.bak-*"))


def test_nvim_moves_an_existing_config_to_a_backup(env):
    config = seed(env, ["nvim/init.lua", "nvim/lua/plugins/old.lua"])
    run_tty(env, "nvim", answers=["y"])
    (backup,) = config.glob("nvim.bak-*")
    assert (backup / "init.lua").read_text() == "mine\n"
    assert (config / "nvim" / "lua" / "mappings.lua").exists()
    assert not (config / "nvim" / "lua" / "plugins" / "old.lua").exists()
