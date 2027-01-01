# What leaves the app

Every outside address this app may ask by itself, why, and whether your own words may go there. A made-up day in each build
that staff may be offered is held against this list: an address that isn't here makes it fail, and so does a word of the
person's at an address that says "no".

| Address | When | Why | May your words go there? |
| --- | --- | --- | --- |
| your organisation's server | always | your chats, files and searches, and its tools | yes |
| the address you type, or your work e-mail's domain, and where it sends the app on to | when you set the app up | to find your organisation's server | no, and the part before the @ isn't sent |
| `github.com`, `release-assets.githubusercontent.com` | at each start | whether there is a new version | no |
| `mcp.notion.com`, `mcp.linear.app`, `api.githubcopilot.com`, `mcp.slack.com` | once you have signed in to that service | the service's tools, if your organisation lists it | yes, what you ask of it |
| `api.thunderbolt.io` | when you connect Google or Microsoft under Settings | the address their sign-in needs | no |
| `gmailmcp.googleapis.com`, `accounts.google.com`, `oauth2.googleapis.com` | when you connect Google under Settings | its sign-in and tools | yes, what you ask of it |
| `geocoding-api.open-meteo.com`, `api.open-meteo.com` | when an answer shows the weather | the forecast | yes, the name of the place |
| `*.basemaps.cartocdn.com` | when an answer shows a map | the map | no, but the place it shows |

If you connect an AI provider, a search provider or a tool server yourself, or sign in to a Thunderbolt account, what you
send goes there too. Nothing reports how you use the app, and no switch turns that on.
