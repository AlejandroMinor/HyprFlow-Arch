-- windowrules.lua
-- Migrated from windowrules.conf + layer rules from hyprland.conf
-- See https://wiki.hypr.land/Configuring/Basics/Window-Rules/

-- =======================================================
--  SMART GAPS (no borders/gaps when only one window)
-- =======================================================

hl.workspace_rule({ workspace = "w[tv1]", gaps_out = 0, gaps_in = 0 })
hl.workspace_rule({ workspace = "f[1]",   gaps_out = 0, gaps_in = 0 })

hl.window_rule({ name = "smart-borders-tiled",      match = { float = false, workspace = "w[tv1]" }, border_size = 0, rounding = 0 })
hl.window_rule({ name = "smart-borders-fullscreen", match = { float = false, workspace = "f[1]"   }, border_size = 0, rounding = 0 })
-- The shadow is for floating windows; tiled ones sit flat between the gaps.
hl.window_rule({ name = "no-shadow-tiled",          match = { float = false }, no_shadow = true })


-- =======================================================
--  GLOBAL RULES
-- =======================================================

-- Ignore maximize requests from all apps
hl.window_rule({
    name          = "global-suppress-maximize",
    match         = { class = ".*" },
    suppress_event = "maximize",
})

-- Fix dragging issues with XWayland tooltips
hl.window_rule({
    name       = "no-focus-xwayland-tooltips",
    match      = { class = "^$", title = "^$", xwayland = true, float = true, fullscreen = false, pin = false },
    no_focus   = true,
})


-- =======================================================
--  APP-SPECIFIC RULES
-- =======================================================

-- Edge (Wayland) opens these two as windows with no class. Given focus, Edge
-- closed them at once (a black flash), and they draw their own look, so both
-- get no focus and no frame, shadow, dimming or glass. Keep the pair in step.

-- Hover cards and tooltips: next to the pointer, not centred.
hl.window_rule({
    name             = "untitled-popups-no-focus",
    match            = { class = "^$", title = "^$", xwayland = false },
    move             = {"cursor_x+16", "cursor_y+16"},
    float            = true,
    no_initial_focus = true,
    border_size      = 0,
    rounding         = 0,
    no_shadow        = true,
    no_blur          = true,
    opaque           = true,
    tag              = "+hyprglass_disabled",
})

-- The "is sharing your screen" bar: stays where Edge puts it.
hl.window_rule({
    name             = "screen-share-bar",
    match            = { class = "^$", title = ".*(compartiendo tu pantalla|is sharing your screen).*" },
    float            = true,
    no_initial_focus = true,
    border_size      = 0,
    rounding         = 0,
    no_shadow        = true,
    no_blur          = true,
    opaque           = true,
    tag              = "+hyprglass_disabled",
})

-- OnlyOffice's context menus: given focus, OnlyOffice closes them at once.
-- They draw their own frame.
hl.window_rule({
    name         = "onlyoffice-menus",
    match        = { class = "^ONLYOFFICE$", title = "^ONLYOFFICE$", xwayland = true, float = true },
    no_focus     = true,
    border_size  = 0,
    rounding     = 0,
    no_shadow    = true,
    no_blur      = true,
    opaque       = true,
    tag          = "+hyprglass_disabled",
})

hl.window_rule({
    name       = "center-vscode-dialogs",
    match      = { class = "^(Code|code-url-handler)$", fullscreen = false },
    center     = true,
})

hl.window_rule({
    name       = "center-rofi",
    match      = { class = "^(Rofi|rofi)$", fullscreen = false },
    center     = true,
})

hl.window_rule({
    name    = "waypaper-minimal",
    match   = { class = "^(waypaper)$" },
    float   = true,
    size    = {800, 540},
    center  = true,
    opacity = "1.0 override 0.92 override",
})

-- Size comes from the app itself (a share of the focused monitor), so the
-- window also fits the 1080-wide portrait screens.
hl.window_rule({
    name   = "wallframe",
    match  = { class = "^(io.github.AlejandroMinor.wallframe)$" },
    float  = true,
    center = true,
})

-- The scratchpad (special workspace "magic"): Spotify lands there on spawn
-- instead of on the focused workspace, so it only shows with Super + Z.
hl.window_rule({
    name      = "spotify-mini",
    match     = { class = "^(Spotify)$" },
    float     = true,
    size      = {900, 600},
    center    = true,
    workspace = "special:magic",
})

-- A window in a scratchpad leaves no trace on screen, so launching Spotify
-- looks like it failed. This is what makes the rule above discoverable.
hl.on("window.open", function (w)
    if w and w.class == "Spotify" then
        hl.exec_cmd([[notify-send -u low -i spotify "Spotify" "In the scratchpad: Super + Z shows it"]])
    end
end)

-- Steam never requests fullscreen for Big Picture under XWayland
hl.window_rule({
    name       = "steam-big-picture-fullscreen",
    match      = { class = "^(steam)$", title = "^(Steam Big Picture Mode)$" },
    fullscreen = true,
})

-- Steam's dialogs (friends, settings, login) open floating wherever XWayland
-- puts them. Only floating ones match, so the tiled client and the fullscreen
-- Big Picture window are left alone.
hl.window_rule({
    name   = "steam-dialogs-center",
    match  = { class = "^(steam)$", float = true },
    center = true,
})

hl.window_rule({
    name   = "xdg-file-picker",
    match  = { class = "^(xdg-desktop-portal-gtk)$" },
    float  = true,
    size   = {1000, 600},
    center = true,
})

hl.window_rule({
    name      = "cal-popup",
    match     = { class = "^(cal-popup)$" },
    float     = true,
    size      = {200, 200},
    center    = true,
    pin       = true,
    animation = "slide",
})

hl.window_rule({
    name      = "theme-picker",
    match     = { class = "^(kitty-theme-picker)$" },
    float     = true,
    size      = {420, 260},
    center    = true,
    pin       = true,
    animation = "popin",
    opacity   = "0.7 override 0.7 override",
})

-- Any app's dialogs (modal windows), centred instead of wherever they land.
hl.window_rule({
    name   = "center-dialogs",
    match  = { modal = true },
    center = true,
})

hl.window_rule({
    name    = "kitty-transparent",
    match   = { class = "^(kitty)$" },
    opacity = "0.70 override 0.70 override",
})

hl.window_rule({
    name    = "btop-float",
    match   = { class = "^(btop-float)$" },
    float   = true,
    size    = {900, 600},
    center  = true,
    pin     = true,
    opacity = "0.85 override 0.85 override",
})

hl.window_rule({
    name   = "satty-float",
    match  = { class = "^(com\\.gabm\\.satty)$" },
    float  = true,
    center = true,
})

hl.window_rule({
    name    = "yazi-float",
    match   = { class = "^(yazi-kitty)$" },
    opacity = "0.85 override 0.85 override",
})

hl.window_rule({
    name  = "move-hyprland-run",
    match = { class = "hyprland-run" },
    move  = {20, "monitor_h-120"},
    float = true,
})


-- =======================================================
--  DYNAMIC TAG RULES
-- =======================================================

-- Used by Super+O keybind to toggle opacity on any window
hl.window_rule({ match = { tag = "opaque" }, opaque = true })


-- =======================================================
--  LAYER RULES
-- =======================================================

-- See https://wiki.hypr.land/Configuring/Basics/Window-Rules/#layer-rules

hl.layer_rule({ name = "rofi-blur",    match = { namespace = "^(rofi)$" }, blur = true, ignore_alpha = 0.01 })
hl.layer_rule({ name = "quickshell-blur", match = { namespace = "hyprflow-.*" }, blur = true, ignore_alpha = 0.01 })
-- Quickshell folds its panels itself; Hyprland only fades them in and out.
hl.layer_rule({ name = "quickshell-anim", match = { namespace = "hyprflow-.*" }, animation = "fade" })
hl.layer_rule({ name = "swaync-blur",  match = { namespace = "swaync-.*" }, blur = true, ignore_alpha = 0.01 })
-- The panel drops in from the top; popups only fade, swaync slides them from the right.
hl.layer_rule({ name = "swaync-panel-anim", match = { namespace = "swaync-control-center" }, animation = "slide top" })
hl.layer_rule({ name = "swaync-popup-anim", match = { namespace = "swaync-notification-window" }, animation = "fade" })
hl.layer_rule({ name = "waybar-blur",  match = { namespace = "waybar" },   blur = true, ignore_alpha = 0.01 })
-- No blur: GTK 4.24's empty background-effect region blocks it (master-pick.py).
-- Fade because the global layersIn slide has no sensible edge to come from
-- on a surface anchored to all four.
hl.layer_rule({ name = "master-pick-anim", match = { namespace = "master-pick" }, animation = "fade" })


-- =======================================================
--  HYPRGLASS
-- =======================================================

-- The plugin is on everywhere; these are the exceptions, where the glass ends up
-- invisible but still costs GPU.
hl.window_rule({ name = "glass-off-video",      match = { class = "^(mpv|vlc)$" }, tag = "+hyprglass_disabled" })
