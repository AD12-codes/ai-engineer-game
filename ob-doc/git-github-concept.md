---
tags: [git, qa]
---
# Git and GitHub concepts

Part of [[git]].

## What does "Commits must have verified signatures" mean?

*Asked: 2026-12-25*

A **signed commit** carries a cryptographic signature made with a private key that only the author has. GitHub marks it **Verified** when the signature matches a public key registered on the author's GitHub account.

Why it exists: the author name and email on a commit are plain text that anyone can set with `git config`, so they prove nothing. A signature proves the commit really came from the holder of the key.

The rule "Commits must have verified signatures" is a GitHub branch rule that rejects a push if any commit in it is unsigned or signed with a key GitHub does not know.

Setup with an existing SSH key (simplest):

```bash
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
```

Then add the same public key on GitHub under Settings → SSH and GPG keys → New SSH key, with key type **Signing Key** (separate from the authentication key entry).

Key points:
- Only new commits get signed. To sign the latest existing commit: `git commit --amend --no-edit -S`.
- `git log --show-signature` shows signature status locally.
- Commits and merges made in the GitHub web UI are signed by GitHub automatically.
- Signing can use GPG, SSH or S/MIME keys. SSH is the least setup if a key already exists.

## What does "You have divergent branches and need to specify how to reconcile them" mean on `git pull`?

*Asked: 2026-12-25*

**Divergent** means the local branch and the remote branch each have commits the other does not. Git will not guess whether to merge or rebase, so the pull stops.

| Option | What it does |
| --- | --- |
| `git pull --rebase` | replays local commits on top of the remote ones, giving a straight history |
| `git pull --no-rebase` | creates a merge commit joining the two histories |
| `git pull --ff-only` | only works when local has no extra commits, otherwise refuses |

Set a default so the hint goes away:

```bash
git config --global pull.rebase true
```

How it happened here: a commit that was already pushed was changed with `git commit --amend`. Amend does not edit a commit, it replaces it with a new one (new hash), so local had the replacement while GitHub still had the original. `git pull --rebase` fixes it, and drops the duplicate because its content is already upstream.

Key points:
- Only amend (or rebase) commits that have not been pushed yet.
- `git status -sb` shows the state as `[ahead N, behind M]`. Both numbers non-zero means divergent.
- Related: signing an old commit with `--amend -S` is what triggers this, see the entry on verified signatures above.
