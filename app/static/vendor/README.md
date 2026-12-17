# Vendored libraries

The page has no build step and loads nothing from the network, so the two small libraries it uses are kept here as they
were published on npm.

| File | Package | Licence | Change |
| --- | --- | --- | --- |
| `preact.js` | `preact@11.3.0`, `dist/preact.mjs` | MIT, `preact.LICENSE.txt` | source map line removed |
| `hooks.js` | `preact@11.3.0`, `hooks/dist/hooks.mjs` | MIT, `preact.LICENSE.txt` | source map line removed; imports `./preact.js` |
| `htm.js` | `htm@3.1.1`, `dist/htm.mjs` | Apache-2.0, `htm.LICENSE.txt` | none |

To update: `npm pack preact@<version>`, unpack it, and copy the same files with the same two changes.
