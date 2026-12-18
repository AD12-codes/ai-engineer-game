#!/usr/bin/env bash
# Part 2 of the WSL terminal setup: dev plugins and tools.
# - antidote plugin manager + Oh My Zsh plugins (git, docker, compose, kubectl, helm,
#   rust, python, uv, node, npm, gh, aws, tmux, direnv, sudo, extract...) without the OMZ framework
# - fzf-tab, history-substring-search, you-should-use, autopair, fast-syntax-highlighting
# - CLI tools: kubectl, helm, k9s, kubectx/kubens, lazygit, lazydocker, direnv, delta, btop, tldr, pnpm
# - generated completions for rustup, cargo, uv, gh, kubectl, helm, k9s, fnm, docker, starship
# - tmux: resurrect + continuum (sessions survive restarts) + yank to the Windows clipboard
# Needs wsl-terminal-setup.sh to have run first. Safe to run more than once.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
STAMP=$(date +%Y%m%d-%H%M%S)
BIN="$HOME/.local/bin"; COMP="$HOME/.zsh/completions"; mkdir -p "$BIN" "$COMP"
say()  { printf '\n\033[1;35m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m!! %s\033[0m\n' "$*"; }
backup() { [ -e "$1" ] && cp -a "$1" "$1.bak.$STAMP" && echo "   backed up $1 -> $1.bak.$STAMP" || true; }
have() { command -v "$1" >/dev/null 2>&1; }
export PATH="$BIN:$HOME/.local/share/fnm:$HOME/.cargo/bin:$PATH"

# install the newest Linux x86_64 tarball of a GitHub release: gh_bin owner/repo 'regex' binary
gh_bin() {
  local repo=$1 re=$2 name=$3 url tmp
  url=$(curl -fsSL "https://api.github.com/repos/$repo/releases/latest" | grep -o '"browser_download_url": *"[^"]*"' | cut -d'"' -f4 | grep -E "$re" | head -1) || true
  [ -n "$url" ] || { warn "could not find a release asset for $repo"; return 0; }
  tmp=$(mktemp -d); curl -fsSL "$url" -o "$tmp/a.tgz"; tar -xzf "$tmp/a.tgz" -C "$tmp"
  install -m 755 "$(find "$tmp" -type f -name "$name" | head -1)" "$BIN/$name"; rm -rf "$tmp"
  echo "   $name $( "$BIN/$name" --version 2>/dev/null | head -1 || true)"
}

# ------------------------------------------------------------------ 1. apt tools
say "1/7 apt tools (sudo may ask for your Ubuntu password)"
sudo apt-get update -y >/dev/null
for p in direnv git-delta btop tealdeer jq kubectx lazygit; do
  sudo apt-get install -y "$p" >/dev/null 2>&1 && echo "   installed $p" || warn "$p not in apt, will try another way"
done

# ------------------------------------------------------------------ 2. k8s + TUIs
say "2/7 kubectl, helm, k9s, lazygit, lazydocker"
if ! have kubectl || [ "$(command -v kubectl)" = "$BIN/kubectl" ]; then
  v=$(curl -fsSL https://dl.k8s.io/release/stable.txt)
  curl -fsSL -o "$BIN/kubectl" "https://dl.k8s.io/release/$v/bin/linux/amd64/kubectl" && chmod +x "$BIN/kubectl"
fi
echo "   kubectl $(kubectl version --client 2>/dev/null | head -1)"
if ! have helm; then
  (curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-4 2>/dev/null \
    || curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3) \
    | HELM_INSTALL_DIR="$BIN" USE_SUDO=false bash >/dev/null || warn "helm install failed"
fi
echo "   $(helm version --short 2>/dev/null || echo 'helm: not installed')"
have k9s        || gh_bin derailed/k9s 'k9s_Linux_amd64\.tar\.gz$' k9s || warn "k9s install failed"
have lazygit    || gh_bin jesseduffield/lazygit 'lazygit_.*_[Ll]inux_x86_64\.tar\.gz$' lazygit || warn "lazygit install failed"
have lazydocker || gh_bin jesseduffield/lazydocker 'lazydocker_.*_Linux_x86_64\.tar\.gz$' lazydocker || warn "lazydocker install failed"
have tldr && (tldr --update >/dev/null 2>&1 || true)
if have npm && ! have pnpm; then npm install -g pnpm >/dev/null 2>&1 && echo "   pnpm $(pnpm -v)"; fi

# ------------------------------------------------------------------ 3. completions
say "3/7 completions into ~/.zsh/completions"
gen() { local f=$1; shift; if have "$1"; then "$@" > "$COMP/$f" 2>/dev/null && echo "   $f" || rm -f "$COMP/$f"; fi; }
gen _rustup   rustup completions zsh
gen _cargo    rustup completions zsh cargo
gen _uv       uv generate-shell-completion zsh
gen _uvx      uvx --generate-shell-completion zsh
gen _gh       gh completion -s zsh
gen _kubectl  kubectl completion zsh
gen _helm     helm completion zsh
gen _k9s      k9s completion zsh
gen _fnm      fnm completions --shell zsh
gen _starship starship completions zsh
gen _docker   docker completion zsh
gen _pnpm     pnpm completion zsh

# ------------------------------------------------------------------ 4. antidote + zshrc
say "4/7 antidote and the new ~/.zshrc"
if [ -d "$HOME/.antidote/.git" ]; then git -C "$HOME/.antidote" pull -q --ff-only
else git clone -q --depth 1 https://github.com/mattmc3/antidote "$HOME/.antidote"; fi
backup "$HOME/.zshrc"; backup "$HOME/.zsh_plugins.txt"
cp "$HERE/dotfiles/zshrc" "$HOME/.zshrc"
cp "$HERE/dotfiles/zsh_plugins.txt" "$HOME/.zsh_plugins.txt"
[ -f "$HOME/.zshrc.local" ] || echo "# your own additions; sourced last by ~/.zshrc" > "$HOME/.zshrc.local"
rm -f "$HOME/.zsh_plugins.zsh" "$HOME"/.zcompdump*      # force a fresh bundle and completion cache
echo "   fetching plugins (first time takes ~30s)..."
TERM=xterm-256color zsh -i -c exit >/dev/null 2>&1 || true
echo "   $(ls "$HOME/.cache/antidote" 2>/dev/null | wc -l) plugin hosts cached"

# ------------------------------------------------------------------ 5. tmux plugins
say "5/7 tmux: resurrect, continuum, yank"
if [ -f "$HOME/.tmux.conf" ] && ! grep -q tmux-resurrect "$HOME/.tmux.conf"; then
  backup "$HOME/.tmux.conf"
  python3 - "$HOME/.tmux.conf" <<'PY'
import sys
p = sys.argv[1]; t = open(p).read()
extra = """set -g @plugin 'tmux-plugins/tmux-resurrect'    # prefix ctrl+s save, ctrl+r restore
set -g @plugin 'tmux-plugins/tmux-continuum'    # auto-save every 15 min, restore on start
set -g @plugin 'tmux-plugins/tmux-yank'         # y in copy mode copies to the Windows clipboard
set -g @continuum-restore 'on'
set -g @resurrect-capture-pane-contents 'on'
set -g @override_copy_command 'clip.exe'
"""
t = t.replace("run '~/.tmux/plugins/tpm/tpm'", extra + "run '~/.tmux/plugins/tpm/tpm'", 1)
open(p, "w").write(t)
PY
fi
"$HOME/.tmux/plugins/tpm/bin/install_plugins" >/dev/null 2>&1 && echo "   tmux plugins installed" || warn "inside tmux press prefix + I to install plugins"

# ------------------------------------------------------------------ 6. git + delta
say "6/7 git uses delta for diffs"
if have delta; then
  git config --global core.pager delta
  git config --global interactive.diffFilter 'delta --color-only'
  git config --global delta.navigate true
  git config --global delta.line-numbers true
  git config --global delta.syntax-theme 'Monokai Extended'
  git config --global merge.conflictStyle zdiff3
  echo "   done (n / N jump between files in a diff)"
fi

# ------------------------------------------------------------------ 7. check
say "7/7 check"
out=$(TERM=xterm-256color zsh -i -c 'echo ZSH_OK; alias gst k dco >/dev/null && echo ALIASES_OK; bindkey "^I"' 2>&1 | tail -5)
echo "$out" | sed 's/^/   /'
for t in kubectl helm k9s kubectx lazygit lazydocker direnv delta btop tldr pnpm; do
  have "$t" && printf '   ok  %s\n' "$t" || printf '   --  %s (missing)\n' "$t"
done
cat <<'END'

Done. Open a new tab (or type  exec zsh ) and try:
  Tab after  git checkout  /  docker  /  kubectl  /  cargo  →  fzf completion menu with previews
  gst, gco, gcb, gp      git        dps, dco up, dclf       docker
  k get po, kgp, kl      kubectl    k9s, lg, lzd             TUIs for k8s, git, docker
  Esc Esc                prefix the last command with sudo
  ctrl+r / ctrl+t / z    fuzzy history / file picker / jump to a folder
Edit plugins with  plugins  (opens ~/.zsh_plugins.txt), then  reload .
END
