# Guide for coding agents

`AGENTS.md` is a symlink to this file. What this app changes in Thunderbolt, and how it is built and offered: [README.md](README.md).

- **This repository is public, and holds only the differences.** The app's code is Thunderbolt's; ours is `patches/`, applied by `prepare.sh`. Never commit the prepared source.
- Before you push: `./prepare.sh <a Thunderbolt release> src && ./test.sh src`. A patch can still apply and no longer do its work, so a patch that changes behaviour changes or adds a test inside the patch.
- Keep patches few and small. A new Thunderbolt release has to be taken within days.
- Before a patch touches how the app asks before a tool runs, which links or pages open by themselves, sign-in, or what is sent out, say in the pull request what a person could do before and after.
- Nobody gets a build until it is marked "latest" by hand. Don't change that, the update key or the signing steps in passing.
- Write commit messages and pull requests for a stranger: roles for people, no local paths, internal hosts or ticket ids.
