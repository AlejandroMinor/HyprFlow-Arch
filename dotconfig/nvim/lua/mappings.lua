require "nvchad.mappings"

-- add yours here

local map = vim.keymap.set

map("n", ";", ":", { desc = "CMD enter command mode" })
map("i", "jk", "<ESC>")

-- map({ "n", "i", "v" }, "<C-s>", "<cmd> w <cr>")

-- git: move between changes, staged ones too. In a diff, use Vim's own jumps.
local function hunk(key, direction)
  return function()
    if vim.wo.diff then
      vim.cmd.normal { key, bang = true }
    else
      require("gitsigns").nav_hunk(direction, { target = "all" })
    end
  end
end

map("n", "<A-Down>", hunk("]c", "next"), { desc = "git next change" })
map("n", "<A-Up>", hunk("[c", "prev"), { desc = "git previous change" })
map("n", "<A-Right>", "<cmd>Gitsigns preview_hunk<CR>", { desc = "git preview change" })
-- On a staged change, stage_hunk unstages it.
map("n", "<leader>gs", "<cmd>Gitsigns stage_hunk<CR>", { desc = "git stage change" })
map("x", "<leader>gs", ":Gitsigns stage_hunk<CR>", { desc = "git stage selection" })

map("n", "<leader>yp", "<cmd>let @+ = expand('%:.')<CR>", { desc = "copy relative path" })
