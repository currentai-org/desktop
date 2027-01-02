# Potluck Desktop

A desktop app for an organisation's own AI assistant, for Linux and Windows, with a trial for Mac. It is a changed build of
[Thunderbolt](https://github.com/thunderbird/thunderbolt), published by [Current AI](https://www.currentai.org).

Thunderbolt is made by Thunderbird Technologies Corporation. Potluck Desktop isn't made, checked or supported by them,
or by Mozilla. Thunderbolt and Thunderbird are their names; this app uses its own name and icon for that reason.

## What is different

This repository holds only the differences. `prepare.sh` takes one Thunderbolt release and applies them:

- `admin/` is left out: it is the one part of Thunderbolt that has no licence.
- The app has its own name, icon and update address. Texts about Thunderbolt's own command line, servers and accounts
  keep Thunderbolt's name.
- It sends no usage data to Thunderbolt's servers.
- Help and privacy links lead here.
- It sets itself up. On its first screen you type your work email and sign in, and your models, tools and skills are
  there. Without an organisation, you set it up yourself, as in Thunderbolt.
- Before a connected tool server runs a tool that changes something, the app shows what it would send and asks you. It
  believes a server that marks its own tool as read-only, unless the tool's name says it writes, as in `update_page`. It
  leaves the question to a server your organisation says asks you itself.
- Before the assistant saves, changes or removes something it remembers about you, or adds or changes a skill, the app shows
  the exact words and asks you.
- It reads only web pages whose address you typed or a search in that chat returned.
- A link opens with one press when you typed its address, a search returned it, or a tool did at a place your organisation
  lists for that tool. So does your organisation's own page for signing in to a service. Otherwise the app shows the
  address first.
- When one of your organisation's tools needs you to sign in or allow something on a page, the app offers to open it, and the answer
  goes on once you are back. If several tools wait for the same sign-in, it asks you once. After **Allow once** on your
  organisation's page the app comes to the front by itself; if you take longer than two minutes, go back to it yourself.
- Once your organisation has set the app up, the assistant doesn't offer Thunderbolt's own Google and Microsoft sign-in. It is
  still under Settings.
- Your organisation's tools, such as Drive, work only with your organisation's models. With a model you connect yourself they
  aren't there. It gets the text of the chat, answers included, but not what those tools returned. Your own connections work
  with both.
- An answer from a model you connect yourself may be twice as long, and the app says when one was cut.
- When no web search worked, a line under the answer says that nothing in it was checked on the web.
- A source button shows, beside the page's title, what the search returned of that page.
- Copying an answer keeps the titles and addresses of the pages it cites, in a list under the text.
- When a connection refused something an answer tried to do, or reports that it used shared access instead of your own account, a
  line under the answer says so and names it.
- When a question fails, the line that says why comes into view, and a spending limit that is used up is named as that.
- When a tool server's sign-in runs out during a long reply, the app renews it and sends the refused call once more.
- A tool server that was down is tried again at your next question, and when your sign-in to one has ended, the chat says so and
  has a button to sign in again. The same goes for the sign-in to your organisation's models. A question that had to do without is
  then asked again.
- When a question names one of your organisation's services that you have never signed in to, the chat offers the sign-in and
  then asks the question again. **Not now** puts that offer away until the app is opened again; Settings keeps it.
- After an answer that may have changed something, such as a new file, the app doesn't ask again by itself: a button does.
- A question keeps three web calls for opening pages, so that searching can't use them all up.
- A check for a new version that can't get through shows only under Settings.

Each file in `patches/` starts with why it is there and when it can go. The aim is to own as little as possible.

## Install

Take the newest release marked **Latest** from [Releases](../../releases).

- **Windows 10 and 11** on an Intel or AMD processor: `currentai-desktop-setup.exe`. No certificate signs it, so Windows can't say who
  made it and warns: "Windows protected your PC". Go on only if the file came from this repository's Releases: click **More info**,
  then **Run anyway**. A computer with **Smart App Control** on blocks the file, and Windows
  [can't let a single app through](https://support.microsoft.com/en-us/windows/security/threat-malware-protection/smart-app-control-frequently-asked-questions).
  Updating asks for no password.
- **Debian and Ubuntu:** the `.deb`. Updating asks for the computer's password.
- **Other Linux:** the `.AppImage`. Make it executable and open it. It updates in place, with no password.

- **Mac with an Apple chip (M1 or later), a trial:** `currentai-desktop.dmg`. It doesn't run on an Intel Mac. No Apple certificate
  signs it, so macOS can't say who made it. Go on only if the file came from this repository's Releases:
  1. Open the file and drag Potluck Desktop to Applications. Open it there. macOS says: "'Potluck Desktop' Not Opened. Apple could
     not verify 'Potluck Desktop' is free of malware that may harm your Mac or compromise your privacy." Press the grey
     **Done**. The blue button, **Move to Trash**, throws the app away.
  2. Open **System Settings**, then **Privacy & Security**. Near the bottom, beside Potluck Desktop, press **Open Anyway**. The
     button is there for about an hour after you tried to open the app. If it is gone, open the app again first.
  3. macOS asks once more: "Open 'Potluck Desktop'?" Press the grey **Open Anyway**, not the blue **Move to Trash**. Confirm
     with the password of an administrator of the Mac. On a Mac that your organisation manages, this may be switched off.

  When the release marked Latest holds `currentai-desktop.app.tar.gz`, the app offers it as an update. This is new on a Mac.
  Until then its check for a new version, under Settings, says that it failed. If an update doesn't work, take the new `.dmg`
  from Releases and replace the app in Applications. macOS may ask again.

The app offers a new version when there is one.

## Set up an organisation

The app needs the address of the organisation's [Otari](https://github.com/mozilla-ai/otari) server, which answers for its
models. It gets it in one of three ways:

- **People type their work email.** The app asks the website of the email's domain for `/.well-known/ai-organisation`. Have
  that website redirect this one path to the same path on the Otari server, such as
  `https://example.org/.well-known/ai-organisation` to `https://ai.example.org/.well-known/ai-organisation`. The app follows
  up to three redirects, over https and to that path only. It sends the domain's website nothing of the email.
- **People type the address itself**, such as `ai.example.org`.
- **Nobody types anything**, on a computer you manage: put the address on one line in `/etc/currentai-desktop/organisation`.

In each case the app shows the organisation, its address and the company that runs the model, and waits for **Sign in**.

The Otari server serves two files, and the app sets itself up from them.

Anyone can read `https://<address>/.well-known/ai-organisation`. `model` is what a new person starts with, and `company` is
who runs it: the app names them before the sign-in.

```json
{ "schemaVersion": 1, "name": "Example Shelter", "model": "mistral-large", "company": "Mistral" }
```

After the sign-in the app reads `https://<address>/.well-known/ai-organisation-members` with the person's key in the
`Otari-Key` header. Refuse a request without a good key: a tool's address or a skill can be private.

```json
{
  "schemaVersion": 1,
  "mcpServers": [{ "name": "org-tools", "url": "https://tools.example.org/mcp" }],
  "signInTo": "org-tools",
  "skills": [{ "name": "grant-report", "description": "How we write a grant report", "instruction": "Start with…" }],
  "settings": { "memory_enabled": false }
}
```

- `mcpServers` are the tool servers people get, and `signInTo` names the one they sign in to during setup.
  With `"asksItself": true` on a server, the app runs its tools without asking. Set it only on a server that asks the person
  itself before it changes something.
  `linksTo` lists where links in that server's answers may lead and open with one press: a host, or a host and the start of a
  path, such as `["linear.app", "docs.google.com/document"]`. List only the service's own pages, never a place where a stranger
  can put up a form or a site.
  One of these servers can send a person to a page before a tool runs. It answers the call with a JSON-RPC error whose
  `data` is MCP's `{"elicitations": [{"mode": "url", "elicitationId": "…", "url": "…", "message": "…"}]}`, for as long as
  the call waits for the person. The app repeats the call only after that answer, so send it only when nothing has run.
  It shows `message` as plain text, cut at 300 characters.
- `skills` are instructions everyone can use. `settings` are starting values that people can change.
- `"readsPictures": false` tells the app that the model can't read pictures. Leave it out when the model can.

The app reads the second file at each start and every five minutes while it is open, so whoever can change it can add a tool
to everyone's app. A file it can't read changes nothing. The address, and with it who gets what people type, stays the
one the person signed in to.

## Privacy

Chats are kept on your computer. What you type goes to the AI provider you connect, and to the tools you turn on; what they
keep is up to them. Your name goes to the AI provider with each chat, if the app has it: you typed it, or it came with your
organisation's or Google's sign-in. You can change or clear it under **Settings**, **Preferences**. The app asks GitHub
whether there is a new version. If you type a work email, it asks the website of the email's domain where your organisation's
server is, and sends it only that domain. It asks that server what is in its two files.

If you connect the app to a Thunderbolt server that your organisation runs, that server can receive chats you choose to
sync. It gets no usage data from this app. A service your organisation lists, such as Notion, hears from the app only once
you have signed in to it.

## Help

If your organisation set the app up for you, ask the people who did. For a fault in the app itself, open an
[issue](../../issues). Leave out passwords, keys and anything private from your chats: issues are public.

To report a security problem, use **Report a vulnerability** on the [Security](../../security) page, not an issue.

## Licence

Mozilla Public License 2.0, like Thunderbolt: see `LICENSE` and `NOTICE.md`. The source of each release is the
Thunderbolt tag it names plus this repository at the commit it names; `prepare.sh` puts the two together.

## Build it yourself

You need what [Thunderbolt's own build](https://github.com/thunderbird/thunderbolt) needs, plus `jq` and `perl`. The
steps are in `.github/workflows/app.yml`.

```bash
export APP_REPO=currentai-org/desktop
./prepare.sh v0.1.182 src
UPDATE_URL="https://github.com/$APP_REPO/releases/latest/download/latest.json" ./build.sh src 0.1.182+1 update.pub
```

## For maintainers

**Following Thunderbolt.** Twice a day a workflow looks for a new Thunderbolt release, builds it with the patches, opens
the result, and publishes it as a prerelease. If a patch no longer applies, or its tests fail, the run is red, says which,
and opens an issue. It also tries the patches and their tests on Thunderbolt's main, so a clash shows before the release.

**A sentence the app shows.** Mark it with `<Trans>` or `t`, as Thunderbolt does, and add it to `translations.json` in every
language there. `translate.ts` stops the build when one is missing. It can't see a sentence that nobody marked.

**Windows and macOS.** The Windows and Linux files are built from the same prepared source and go out in one release, or not at
all: one bad entry in `latest.json` stops updates for everybody. The macOS file
is a trial. It joins the release, and `latest.json`, when it was built and opened. Without it the others still go out, and the
run ends red. No certificate signs either. After a release the job `update-macos` takes the Mac app from the release marked
Latest to the new one, and shows that it refuses a changed file. Look at it before you mark a release: it stops nothing.

**Trial builds.** A pull request compiles for speed and reuses the dependencies that main's last build compiled, so don't
judge the app's size or speed by its files. Their version says `-trial`. A build to publish starts from nothing, and stops if
it finds anything compiled or downloaded earlier.

**Offering a build.** Installed apps are offered only the release marked **Latest**. After trying a prerelease, mark it:

```bash
gh release edit v0.1.182-1 --prerelease=false --latest
```

Do this about once a week, and at once for a security fix. There must always be a release marked Latest: without one,
no app hears of a new version, and only Settings says that the check failed.

**Renaming.** The name people see is `brand/name`, and the icon is `brand/icon.svg`. Changing them is an ordinary
update. Never change `currentai-desktop` or `org.currentai.desktop` in `build.sh`: installed apps and people's chats
are filed under those.

**The update key.** Installed apps accept only updates signed with the key whose public half is `update.pub`. The secret
half is `UPDATE_KEY` in the `app-release` environment, open to `main` only, with a copy in the organisation's password
store. If it is lost, everyone has to install the app again by hand.

```bash
minisign -G -W -p update.pub -s update.key # minisign 2 and later: add -E. The app reads no other kind of key
```
