#!/usr/bin/env bash
# WSL terminal setup for the AI engineer course.
# Installs zsh (+ autosuggestions, syntax highlighting, completions), Starship,
# tmux (+ Catppuccin theme), Node LTS via fnm, a few nicer CLI tools, the
# JetBrainsMono Nerd Font on Windows, and points Windows Terminal at it.
# Safe to run more than once. Backs up any file it replaces as <file>.bak.<time>.
set -euo pipefail

STAMP=$(date +%Y%m%d-%H%M%S)
say()  { printf '\n\033[1;35m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m!! %s\033[0m\n' "$*"; }
backup() { [ -e "$1" ] && cp -a "$1" "$1.bak.$STAMP" && echo "   backed up $1 -> $1.bak.$STAMP" || true; }

# ---------------------------------------------------------------- 1. apt
say "1/8 apt packages (sudo will ask for your Ubuntu password once)"
sudo apt-get update -y
sudo apt-get install -y zsh tmux git curl wget unzip fontconfig ca-certificates python3
for p in fzf zoxide eza bat ripgrep fd-find wslu; do
  sudo apt-get install -y "$p" >/dev/null 2>&1 && echo "   installed $p" || warn "skipped $p (not in this Ubuntu's repos)"
done
mkdir -p "$HOME/.local/bin"
command -v batcat >/dev/null && ln -sf "$(command -v batcat)" "$HOME/.local/bin/bat"
command -v fdfind >/dev/null && ln -sf "$(command -v fdfind)" "$HOME/.local/bin/fd"

# ---------------------------------------------------------------- 2. zsh plugins
say "2/8 zsh plugins"
PLUG="$HOME/.zsh/plugins"; mkdir -p "$PLUG"
for repo in zsh-users/zsh-autosuggestions zsh-users/zsh-syntax-highlighting zsh-users/zsh-completions; do
  d="$PLUG/${repo#*/}"
  if [ -d "$d/.git" ]; then git -C "$d" pull -q --ff-only; else git clone -q --depth 1 "https://github.com/$repo" "$d"; fi
  echo "   $repo"
done

# ---------------------------------------------------------------- 3. starship
say "3/8 Starship prompt"
curl -fsSL https://starship.rs/install.sh | sh -s -- -y -b "$HOME/.local/bin" >/dev/null
mkdir -p "$HOME/.config"
backup "$HOME/.config/starship.toml"
"$HOME/.local/bin/starship" preset catppuccin-powerline -o "$HOME/.config/starship.toml" 2>/dev/null \
  || "$HOME/.local/bin/starship" preset tokyo-night -o "$HOME/.config/starship.toml"
"$HOME/.local/bin/starship" --version | head -1

# ---------------------------------------------------------------- 4. node
say "4/8 Node LTS via fnm"
if [ ! -x "$HOME/.local/share/fnm/fnm" ]; then
  curl -fsSL https://fnm.vercel.app/install | bash -s -- --install-dir "$HOME/.local/share/fnm" --skip-shell
fi
export PATH="$HOME/.local/share/fnm:$PATH"
eval "$(fnm env --shell bash)"
fnm install --lts
fnm default lts-latest
fnm use lts-latest
echo "   node $(node -v), npm $(npm -v)"

# ---------------------------------------------------------------- 5. .zshrc
say "5/8 ~/.zshrc"
backup "$HOME/.zshrc"
cat > "$HOME/.zshrc" <<'ZSHRC'
# ~/.zshrc  (written by wsl-terminal-setup.sh; edit freely)

# --- PATH: the same tools the course installs into bash ---------------------
export PATH="$HOME/.local/bin:$HOME/.local/share/fnm:$PATH"
[ -f "$HOME/.cargo/env" ] && . "$HOME/.cargo/env"                       # Rust
[ -x /home/linuxbrew/.linuxbrew/bin/brew ] && eval "$(/home/linuxbrew/.linuxbrew/bin/brew shellenv)"
command -v wslview >/dev/null && export BROWSER=wslview                 # open links in Windows
export EDITOR="${EDITOR:-code --wait}"

# --- history ------------------------------------------------------------------
HISTFILE=~/.zsh_history; HISTSIZE=50000; SAVEHIST=50000
setopt share_history hist_ignore_all_dups hist_ignore_space hist_reduce_blanks
setopt auto_cd interactive_comments no_beep

# --- completion -----------------------------------------------------------------
fpath=(~/.zsh/plugins/zsh-completions/src $fpath)
autoload -Uz compinit && compinit -C
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Za-z}'                  # case-insensitive
zstyle ':completion:*' list-colors "${(s.:.)LS_COLORS}"

# --- keys: emacs style, up/down search history by prefix ------------------------
bindkey -e
autoload -Uz up-line-or-beginning-search down-line-or-beginning-search
zle -N up-line-or-beginning-search; zle -N down-line-or-beginning-search
bindkey '^[[A' up-line-or-beginning-search; bindkey '^[[B' down-line-or-beginning-search
bindkey '^[[1;5C' forward-word; bindkey '^[[1;5D' backward-word         # ctrl+arrows

# --- tools ----------------------------------------------------------------------
command -v fnm    >/dev/null && eval "$(fnm env --use-on-cd --version-file-strategy=recursive --shell zsh)"
command -v zoxide >/dev/null && eval "$(zoxide init zsh)"               # z <dir>
if command -v fzf >/dev/null; then                                       # ctrl+r, ctrl+t
  source <(fzf --zsh 2>/dev/null) 2>/dev/null || source /usr/share/doc/fzf/examples/key-bindings.zsh 2>/dev/null
fi

# --- aliases --------------------------------------------------------------------
if command -v eza >/dev/null; then
  alias ls='eza --icons --group-directories-first'
  alias ll='eza -lah --icons --git --group-directories-first'
  alias tree='eza --tree --icons'
else
  alias ll='ls -lah --color=auto'
fi
command -v bat >/dev/null && alias cat='bat --paging=never --style=plain'
alias gs='git status -sb' gl='git log --oneline --graph -20' gd='git diff'
alias ta='tmux new -A -s main'                                           # attach or create "main"
alias reload='exec zsh'

# --- plugins (syntax highlighting must be last) ---------------------------------
ZSH_AUTOSUGGEST_STRATEGY=(history completion)
source ~/.zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
command -v starship >/dev/null && eval "$(starship init zsh)"
source ~/.zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
ZSHRC
# carry over anything you added to .bashrc by hand that zsh should also see
[ -f "$HOME/.zshrc.local" ] || echo "# your own additions; sourced last by ~/.zshrc" > "$HOME/.zshrc.local"
grep -q zshrc.local "$HOME/.zshrc" || echo '[ -f ~/.zshrc.local ] && source ~/.zshrc.local' >> "$HOME/.zshrc"

# ---------------------------------------------------------------- 6. tmux
say "6/8 tmux config + Catppuccin theme"
TPM="$HOME/.tmux/plugins/tpm"
[ -d "$TPM/.git" ] || git clone -q --depth 1 https://github.com/tmux-plugins/tpm "$TPM"
backup "$HOME/.tmux.conf"
cat > "$HOME/.tmux.conf" <<'TMUX'
# ~/.tmux.conf  (written by wsl-terminal-setup.sh)
set -g default-shell /usr/bin/zsh
set -g default-terminal "tmux-256color"
set -ag terminal-overrides ",xterm-256color:RGB"
set -g mouse on
set -g history-limit 50000
set -g base-index 1
setw -g pane-base-index 1
set -g renumber-windows on
set -sg escape-time 10
set -g focus-events on
set -g status-position top
setw -g mode-keys vi

# prefix: ctrl+a (easier than ctrl+b); ctrl+b still works as a fallback
set -g prefix C-a
set -g prefix2 C-b
bind C-a send-prefix

# split with | and -, keep the current directory
bind | split-window -h -c "#{pane_current_path}"
bind - split-window -v -c "#{pane_current_path}"
bind c new-window -c "#{pane_current_path}"
# move between panes with prefix + h j k l
bind h select-pane -L
bind j select-pane -D
bind k select-pane -U
bind l select-pane -R
bind r source-file ~/.tmux.conf \; display "tmux.conf reloaded"

# theme
set -g @catppuccin_flavor "mocha"
set -g @catppuccin_window_status_style "rounded"
set -g @catppuccin_window_text " #W"
set -g @catppuccin_window_current_text " #W"
set -g @plugin 'tmux-plugins/tpm'
set -g @plugin 'tmux-plugins/tmux-sensible'
set -g @plugin 'catppuccin/tmux'
run '~/.tmux/plugins/tpm/tpm'

set -g status-left-length 100
set -g status-right-length 100
set -g status-left "#{E:@catppuccin_status_session}"
set -g status-right "#{E:@catppuccin_status_directory}#{E:@catppuccin_status_date_time}"
TMUX
"$TPM/bin/install_plugins" >/dev/null 2>&1 && echo "   tmux plugins installed" || warn "tmux plugins: run prefix + I inside tmux"

# ---------------------------------------------------------------- 7. default shell
say "7/8 make zsh your default shell"
if [ "$(getent passwd "$USER" | cut -d: -f7)" != "$(command -v zsh)" ]; then
  sudo chsh -s "$(command -v zsh)" "$USER"
fi
echo "   login shell: $(getent passwd "$USER" | cut -d: -f7)"

# ---------------------------------------------------------------- 8. windows side
say "8/8 Nerd Font + Windows Terminal (Windows side)"
if command -v cmd.exe >/dev/null 2>&1 || [ -x /mnt/c/Windows/System32/cmd.exe ]; then
  CMD=$(command -v cmd.exe || echo /mnt/c/Windows/System32/cmd.exe)
  REG=$(command -v reg.exe || echo /mnt/c/Windows/System32/reg.exe)
  LAD_WIN=$(cd /mnt/c && "$CMD" /c 'echo %LOCALAPPDATA%' 2>/dev/null | tr -d '\r')
  LAD=$(wslpath "$LAD_WIN")
  FONTDIR="$LAD/Microsoft/Windows/Fonts"; mkdir -p "$FONTDIR"
  TMP=$(mktemp -d)
  curl -fsSL -o "$TMP/JetBrainsMono.zip" https://github.com/ryanoasis/nerd-fonts/releases/latest/download/JetBrainsMono.zip
  unzip -q -o "$TMP/JetBrainsMono.zip" 'JetBrainsMonoNerdFont-*.ttf' -d "$TMP/f"
  n=0
  for f in "$TMP"/f/*.ttf; do
    b=$(basename "$f"); cp -f "$f" "$FONTDIR/$b"
    name="${b%.ttf}"; name="${name/JetBrainsMonoNerdFont-/JetBrainsMono Nerd Font }"
    (cd /mnt/c && "$REG" add 'HKCU\Software\Microsoft\Windows NT\CurrentVersion\Fonts' /v "$name (TrueType)" /t REG_SZ /d "$LAD_WIN\\Microsoft\\Windows\\Fonts\\$b" /f >/dev/null)
    n=$((n+1))
  done
  rm -rf "$TMP"; echo "   installed $n JetBrainsMono Nerd Font files for your Windows user"

  WT=""
  for c in "$LAD/Packages/Microsoft.WindowsTerminal_8wekyb3d8bbwe/LocalState/settings.json" \
           "$LAD/Packages/Microsoft.WindowsTerminalPreview_8wekyb3d8bbwe/LocalState/settings.json" \
           "$LAD/Microsoft/Windows Terminal/settings.json"; do
    [ -f "$c" ] && WT="$c" && break
  done
  if [ -n "$WT" ]; then
    backup "$WT"
    python3 - "$WT" <<'PY' || warn "Could not edit Windows Terminal settings (it has comments?). Set the font by hand: Settings > Profiles > Defaults > Appearance > Font face: JetBrainsMono Nerd Font"
import json, sys, re
p = sys.argv[1]
raw = open(p, encoding="utf-8-sig").read()
try:
    s = json.loads(raw)
except json.JSONDecodeError:
    # strip // and /* */ comments and trailing commas, the usual WT extras
    raw2 = re.sub(r'//[^\n"]*$', '', raw, flags=re.M)
    raw2 = re.sub(r'/\*.*?\*/', '', raw2, flags=re.S)
    raw2 = re.sub(r',(\s*[}\]])', r'\1', raw2)
    s = json.loads(raw2)
mocha = {"name": "Catppuccin Mocha", "cursorColor": "#F5E0DC", "selectionBackground": "#585B70",
  "background": "#1E1E2E", "foreground": "#CDD6F4",
  "black": "#45475A", "red": "#F38BA8", "green": "#A6E3A1", "yellow": "#F9E2AF",
  "blue": "#89B4FA", "purple": "#F5C2E7", "cyan": "#94E2D5", "white": "#BAC2DE",
  "brightBlack": "#585B70", "brightRed": "#F38BA8", "brightGreen": "#A6E3A1", "brightYellow": "#F9E2AF",
  "brightBlue": "#89B4FA", "brightPurple": "#F5C2E7", "brightCyan": "#94E2D5", "brightWhite": "#A6ADC8"}
s["schemes"] = [x for x in s.get("schemes", []) if x.get("name") != mocha["name"]] + [mocha]
profiles = s.setdefault("profiles", {})
if isinstance(profiles, list):
    profiles = s["profiles"] = {"defaults": {}, "list": profiles}
d = profiles.setdefault("defaults", {})
d["font"] = {**d.get("font", {}), "face": "JetBrainsMono Nerd Font", "size": 12}
d["colorScheme"] = "Catppuccin Mocha"
d["padding"] = "10"
d["cursorShape"] = "bar"
d.setdefault("opacity", 95)
d.setdefault("useAcrylic", False)
d.setdefault("antialiasingMode", "cleartype")
# per-profile font/colour overrides would beat the defaults, so drop them on the Ubuntu profiles
for prof in profiles.get("list", []):
    if "ubuntu" in (prof.get("name", "") + prof.get("source", "")).lower():
        for k in ("font", "fontFace", "fontSize", "colorScheme"):
            prof.pop(k, None)
json.dump(s, open(p, "w", encoding="utf-8"), indent=4)
print("   Windows Terminal: font JetBrainsMono Nerd Font 12, Catppuccin Mocha, padding 10")
PY
  else
    warn "Windows Terminal settings.json not found; set the font by hand."
  fi
else
  warn "Cannot reach Windows from this shell (interop off?). Install the font by hand from nerdfonts.com."
fi

say "Done. Versions:"
echo "   $(zsh --version)"; echo "   $(tmux -V)"; echo "   $("$HOME/.local/bin/starship" --version | head -1)"
echo "   node $(node -v), npm $(npm -v)"
cat <<'END'

Next:
  1. Close ALL Windows Terminal windows and open it again (so it sees the new font).
  2. Open an Ubuntu tab: you land in zsh with the Starship prompt.
  3. Type  ta  to start tmux (prefix is ctrl+a;  ctrl+a |  splits,  ctrl+a -  splits down).
Your old files were kept as *.bak.<time> next to the originals.
END
