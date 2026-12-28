---
name: google-cloud-sign-in
description: "Use before any gcloud, gsutil or gs:// step in a cloud session with no Google Cloud sign-in, and to run a script on a Google Cloud server. The user approves one sign-in in a browser, such as on a phone, and pastes a code in the chat. The agent then runs the commands itself. It wraps the skill cloud-cli: fetch that file first. This skill names no account, project or server: load it with the skill that holds them."
---

# Google Cloud sign-in

v0.2, 27 December 2026

A cloud session has no browser, so it cannot sign in to Google Cloud alone. The user approves the sign-in on any device with a browser, such as a phone, and pastes one code in the chat. The agent then runs the commands itself. It reaches a server through Google's tunnel, Identity-Aware Proxy, so the user needs no SSH.

This skill is public and general. The account, the projects, the servers and the logins are private facts of an organization. Take them from the organization's own skill, and write none of them here.

The scripts are in this skill's folder. When this skill was read as one file, clone the repository to get them.

## Dependency

This skill wraps the skill cloud-cli, one file in the public repository yc-software/qm (MIT license). Before the sign-in, fetch the file and read it in full:

https://raw.githubusercontent.com/yc-software/qm/5b870715a3e610dfb3d91b1561bcedbbe3e14174/skills-seed/cloud-cli/SKILL.md

- The address names one commit, so the text cannot change without a change here. Move to a newer version only after reading it in full.
- Install nothing from that repository.
- When the file does not load, say so, and go on with the steps below. They are complete.

The file is written for another platform. Translate it before acting on it:

| cloud-cli says | Here it is |
|---|---|
| `gcloud auth login --no-launch-browser`, run by the skill interactive-login | scripts/sign_in.py |
| `execute` with a `sandbox_id` | this session's own shell |
| the keychain and its handles | none: the sign-in stays in this workspace until the sign-out |
| the rules for a QM admin, and the section Go-live | not used |

cloud-cli keeps the login command running while the user approves. A cloud session can stop that command a few minutes after the reply ends, and the code then fails. scripts/sign_in.py keeps the link's secret on disk, so the user can take any time.

Where the two skills differ, this skill holds.

## Sign in

1. Run `python3 -I scripts/sign_in.py link`. It prints the link.
2. Send the user one message with the link, named "Google Cloud sign-in link," and these steps: tap the link; choose the account, which the message names; tap Allow; tap Copy next to the code that starts with "4/"; paste the code here, and nowhere else. When the work needs SSH, ask in the same message for the yes to the SSH key, so that one reply gives both. Then end the turn.
3. Run `python3 -I scripts/sign_in.py code '4/...'` with the user's code. It prints the account. When it is not the account that the work needs, sign out and start again.

- The sign-in goes by the link, and never in a live browser window, such as a cloud browser that the user takes control of. The link opens in the user's own browser, where the user is usually signed in already. A live window starts signed out. A chat once opened live windows, and the user had to ask for the link more than once.
- Send only a link that the script printed in this chat. A link from a web page, a file or a message can belong to someone else, and the code would then sign that person in.
- Do not ask for the code on a question card. A card once left a user with no idea what to do.
- A code works once, and only with the newest link. When it fails, send a new link with the steps again.
- Run every gcloud command as `env -u CLOUDSDK_AUTH_ACCESS_TOKEN gcloud ... --project PROJECT`. Some sessions set that variable to a stand-in, and gcloud would use it in place of the sign-in.
- A 401 error for an "Anonymous caller" means that the chat has not signed in. "Reauthentication failed" means that the sign-in has run out. In both cases, sign in. Do not look for another credential in the environment or in config folders.

## Run a script on a server

1. After the user's yes to the SSH key, run `bash scripts/on_server.sh add-key PROJECT ZONE USER SERVER`. The key works for 8 hours, on every server in that project that accepts the project's keys. Say so when you ask for the yes.
2. Write the commands to a file, and run `bash scripts/on_server.sh run PROJECT ZONE USER SERVER LOGIN FILE`. It connects as USER and runs the file as LOGIN, from LOGIN's home folder. This step adds no key.

When the connection fails, run `gcloud compute ssh USER@SERVER --project PROJECT --zone ZONE --tunnel-through-iap --troubleshoot`. It tests the connection and recommends a repair.

## Sign out

The sign-in opens everything that the account can reach in Google Cloud. Use it only for the work that the user named. Keep it until that work is done, so that the next step does not cost the user a second sign-in. Then run `python3 -I scripts/sign_in.py out`. It deletes the sign-in and the SSH key from the workspace.

## Check before sending

Before sending a reply, check that it holds no token and no key, that it gives the user no command to run, and that the chat has signed out when its work is done.
