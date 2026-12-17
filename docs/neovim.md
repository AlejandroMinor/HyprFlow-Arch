# Neovim keys

This config is built on [NvChad](https://nvchad.com) v2.5: most keys below are
NvChad's or Vim's own. The ones added here are in
`dotconfig/nvim/lua/mappings.lua`: `Alt` with the arrows, `Space g s` and
`Space y p`.

`install.sh nvim` installs it ([setup](optional-setup.md#neovim)).
`Space c h` shows every shortcut. `;` works as `:`, and `jk` as `Esc`.

## Git

| Keys | Action |
|------|--------|
| `Space g t` | Changed files; `Enter` opens one, `Tab` stages or unstages it |
| `Alt+Down` / `Alt+Up` | Next / previous change |
| `Alt+Right` | Preview the change; again to enter the preview, `:q` to leave it |
| `Space g s` | Stage the change or the selected lines; again to unstage |
| `:Gitsigns reset_hunk` | Discard the change (`u` brings it back) |
| `:Gitsigns diffthis` | Diff side by side |

## Copy and paste

Copying goes to the system clipboard, and so does deleting.

| Keys | Action |
|------|--------|
| `yy` | Copy the line |
| `V`, `j`/`k`, `y` | Copy several lines |
| `yiw` | Copy the word |
| `yi"` / `yi(` | Copy what is inside the quotes / parentheses |
| `Ctrl+C` | Copy the whole file |
| `Space y p` | Copy the file's relative path |
| `p` | Paste |
| `"0p` | Paste the last copy, even after deleting something |
| `"_dd` | Delete the line and keep the clipboard |

## Moving around

| Keys | Action |
|------|--------|
| `Ctrl+D` / `Ctrl+U` | Half a page down / up |
| `}` / `{` | Next / previous blank line |
| `gg` / `G` / `43G` | Top / bottom / line 43 |
| `%` | Matching bracket |
| `/text`, then `n` / `N` | Search, then next / previous match |
| `Ctrl+O` / `Ctrl+I` | Back / forward through your jumps |

## Files and windows

| Keys | Action |
|------|--------|
| `Space f f` / `Space f w` | Find a file / find text |
| `Space e` / `Ctrl+N` | Go to the file tree / show or hide it |
| `Y` / `gy` (in the tree) | Copy the relative / full path |
| `Tab` / `Shift+Tab` | Next / previous open file |
| `Ctrl+H` `J` `K` `L` | Move between windows |
| `Alt+I` / `Alt+H` / `Alt+V` | Terminal: floating / below / at the side; again to hide it |
| `Ctrl+X` | Leave terminal typing mode |

## Saving and quitting

| Keys | Action |
|------|--------|
| `Ctrl+S` | Save |
| `u` / `Ctrl+R` | Undo / redo |
| `:wq` / `:q!` | Save and quit / quit without saving |
| `:checktime` | Reload files changed outside Neovim |
| `q` | Stops a macro when it says `recording` |
