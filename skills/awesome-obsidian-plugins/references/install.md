# Installing a plugin

Recommend the official path first; BRAT and manual install are fallbacks.

## 1. Community store (default)

1. Settings → Community plugins → turn off Restricted mode → Browse.
2. Search the plugin name from the index, install, then enable.
3. Direct link: `obsidian://show-plugin?id=<plugin_id>` (the `plugin_id` field
   in `plugins.json`). Only works for plugins that are in the marketplace
   (`in_registry: true`).

## 2. BRAT (plugins not yet in the store)

Use when `plugin_id` is empty, the entry is `in_registry: false`, or the user
needs a beta/nightly build.

In the README those rows carry a `[BRAT]` marker.

1. Install **BRAT** (Obsidian42 - BRAT) from the community store.
2. Command palette → "BRAT: Add a beta plugin for testing".
3. Paste the `owner/repo` from the index; confirm.
4. After the first install, update with "BRAT: Check for updates".

## 3. Manual install (offline / pinned version)

1. Download the latest release assets: `main.js`, `manifest.json`, and
   `styles.css` if present.
2. Create `<vault>/.obsidian/plugins/<plugin-id>/` and put the files there.
3. Restart Obsidian or reload the app; enable the plugin in
   Settings → Community plugins.

Warnings worth giving the user:

- Plugins run with full vault access in the desktop app; prefer maintained,
  popular ones for anything security-sensitive (sync, encryption, AI uploads).
- `archived` in the index means upstream is dead — the plugin may still work,
  but no fixes or compatibility updates are coming.
- Enabling community plugins on mobile requires the same folder sync; the
  mobile app cannot install plugins from the store as freely.

## Do not

- Do not tell the user to copy plugin folders by hand when the store or BRAT
  works.
- Do not invent `plugin_id` values; install by name search or BRAT repo path.
- Do not enable a plugin on the user's behalf; installation stays their action.
