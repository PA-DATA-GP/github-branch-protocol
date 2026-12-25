---
name: github-branch-protocol
description: "Use before any branch work in a GitHub repository with dev, alpha and production branches: a push, pull request, merge, new dev, archive, release to main or master, or deleting a branch. It depends on apply-gitlab-flow: fetch that file first."
---

# GitHub branch protocol

v0.2, 24 December 2026

This skill holds the branch protocol for a GitHub repository that takes its work through dev, alpha and production. Alpha and production are permanent branches, and production is the branch named main or master. A dev is temporary: it is a copy of alpha with its own name, and it merges into alpha once.

## The protocol

1. **New dev.** Copy alpha to a new branch with its own name, such as sprint_report_export. That branch is dev, and the work is committed there.
2. **Test.** Put dev on the dev server, and test it there.
3. **Archive.** Copy alpha to the next numbered archive, such as archive-1.5 after archive-1.4.
4. **Alpha.** Merge dev into alpha, once, and then delete dev. A fault found on alpha afterward is fixed in a new dev.
5. **Production.** Later, merge alpha into main or master. A dev never merges there.

Only step 4 changes alpha. Push nothing to alpha, and open no pull request into it from a branch that is not dev. The one exception is an urgent fix to production, which has its own section below.

## Dependency

This skill depends on the skill apply-gitlab-flow, one file in the public repository jeffreytse/grimoire-core (MIT license). Before any branch work, fetch the file and read it in full:

https://raw.githubusercontent.com/jeffreytse/grimoire-core/5a114c6746d2c17223f21e431c6236af50134b3e/skills/engineering/development/skills/apply-gitlab-flow/SKILL.md

- The address names one commit, so the text cannot change without a change here. Move to a newer version only after reading it in full.
- Install nothing from that repository, and do not run its installer, grimoire, which adds instructions and hooks of its own to the agent.
- When the file does not load, say so and do no branch work.

Translate its branch names before acting on them. Its main is the development branch. Here main is production, so an agent that follows its words as written merges untested work into production.

| apply-gitlab-flow says | Here it is |
|---|---|
| main | dev |
| staging | alpha |
| production | main or master |

List the repository's branches first, and say whether main or master is production before any merge.

Where the two skills differ, this skill holds. The permanent development branch and the feature branches of apply-gitlab-flow have no place here, because a dev is cut from alpha, holds the work and is deleted. Do not repeat the claims in its section "Why This Is Best Practice": no source was found for its figure of 60 percent fewer incidents.

## The default branch

Alpha has to be the repository's default branch on GitHub. This setting stops two things that GitHub offers by itself and that break the protocol:

- After a merge, GitHub offers to delete the source branch. In step 4 that is dev, as the protocol says. In step 5 it is alpha. GitHub does not delete a default branch.
- GitHub aims a new pull request at the default branch unless another branch is named. When the default is main or master, it offers to merge alpha or a dev into production.

Before step 5, this must print `alpha`:

```bash
gh api repos/OWNER/REPO --jq .default_branch
```

When it prints another name, do not merge alpha. Say that an administrator first has to make alpha the default branch in the repository's settings.

## How to do the steps

Work in a clone that has every branch and the full history. A shallow clone, made with `--depth 1`, has one branch and one commit, so the checks fail in it. This clone has the history and leaves out old file contents:

```bash
git clone --filter=blob:none https://github.com/OWNER/REPO
```

Run `git fetch --prune origin` before each step, because someone else may have moved a branch.

**Copy alpha, in steps 1 and 3.** The push runs only when the new name is free:

```bash
git ls-remote --exit-code --heads origin NEW || git push origin origin/alpha:refs/heads/NEW
```

Never push to an archive that exists. Each archive is a past state of alpha, so Git moves the archive to today's alpha without an error, and the past state is lost.

**Number the archive, in step 3.** This prints the newest archive:

```bash
git for-each-ref --count=1 --sort=-committerdate --format='%(refname:lstrip=3)' 'refs/remotes/origin/archive-*'
```

Take the number after it. The newest archive is not always the one with the largest number: archive-1.11 can be older than archive-1.4.

**Merge, in steps 4 and 5.** Open a pull request, and run the checks below before it is merged. The `gh pr` commands in apply-gitlab-flow use GitHub's GraphQL interface, which is closed in Claude cloud sessions, so these commands use its REST interface. The second one is the merge, and GitHub refuses it when the source has moved past the tested commit:

```bash
gh api repos/OWNER/REPO/pulls -f head=SOURCE -f base=TARGET -f title='TITLE' -f body='BODY'
gh api -X PUT repos/OWNER/REPO/pulls/NUMBER/merge -f merge_method=merge -f sha=TESTED_COMMIT
```

**Delete dev, in step 4.** This deletes dev only when alpha holds dev's last commit:

```bash
git fetch origin && git merge-base --is-ancestor origin/DEV origin/alpha && git push origin --delete DEV
```

## Checks before a merge

The source is the branch that merges, and the target is the branch it merges into: dev into alpha in step 4, and alpha into main or master in step 5.

1. **The source holds all of the target's work.** This must print nothing:

   ```bash
   git log --oneline --no-merges origin/SOURCE..origin/TARGET
   ```

   A line that it prints is work that the tests on the source did not cover, such as an urgent fix. Bring that work into the source, and test the source again before the merge.

2. **The merge keeps the commits.** Merge with a merge commit, never with a squash or a rebase. Those two give the same work new commits, and check 1 then reports the work as missing.

3. **A person has accepted alpha, before step 5.** Put the person's name, the date and the commit that the person tested in the pull request. The acceptance comes from the person's own words, so do not write one that no person gave. When alpha has moved past that commit, the new commits need an acceptance too.

## Urgent fix to production

The five steps do not cover a fix that cannot wait for them. Make such a fix by section 6 of apply-gitlab-flow, which calls it a hotfix, with the names in the table. Cut the fix's branch from main or master, and merge it there first. Then merge the same branch into alpha and into each open dev, because every new dev is a copy of alpha and would carry the fault. Keep the branch until all of them have the fix.

## What this skill leaves open

This skill does not say who merges a pull request or how a release is tagged. Follow the repository's own rules, and say which of the two they leave open.

## Sources

- apply-gitlab-flow, in jeffreytse/grimoire-core at commit 5a114c6. Read in full on 24 December 2026.
- GitLab docs, version 16.2, "Introduction to Git workflows," section "Environment branches with GitLab Flow": work moves one way through the environments, and an urgent fix goes into production first. GitLab dropped the page after this version. Read on 24 December 2026. https://github.com/gitlabhq/gitlabhq/blob/v16.2.0/doc/topics/gitlab_flow.md
- The promote skill, in earhackerdem/harness at commit 963c771 (MIT license): checks 1, 2 and 3, restated here in other words. Read on 24 December 2026. https://github.com/earhackerdem/harness/blob/963c771c1a078d8d06b21858b02563fb9aad3d4b/.agents/skills/promote/SKILL.md
- GitHub Docs, "Managing branches within your repository": a default branch can be deleted only after another branch is made the default. Read on 24 December 2026. https://docs.github.com/en/pull-requests/how-tos/commit-changes/managing-branches-within-your-repository
- GitHub Docs, "Branches": the default branch is the base of a new pull request unless another branch is named. Read in a search excerpt on 24 December 2026. https://docs.github.com/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-branches
