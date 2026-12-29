# Accessibility: WCAG 2.1 AA

The page aims at WCAG 2.1 level AA. `a11y.mjs` tests what a program can test, in a real browser, on every view in light and dark, wide and at 320 px:

```bash
node site/a11y.mjs              # the built page
node site/a11y.mjs --full       # the same, with every test card opened
node site/a11y.mjs --self-test  # plants one fault of each kind and makes sure each is caught
```

To have git run it on every commit that touches the page: `git config core.hooksPath .githooks`, once per clone. It needs Node and a headless Chromium (`npx playwright install chromium-headless-shell`, or set `CHROMIUM`).

## Known gap

The half-hour film has no spoken picture descriptions yet (1.2.5). They come with its redrawn version. Until then the page offers the film as text. The gap is named in `KNOWN` in `a11y.mjs`; take the line out when the descriptions are in, and the check holds them from then on.

## What a person still checks

A program finds only part of the faults. After a change to these, look by hand:

- **Text over pictures, and text inside charts (SVG):** contrast is not measured there. Text needs 4.5:1, large text and chart shapes 3:1 (1.4.3, 1.4.11).
- **Color:** nothing is told by color alone (1.4.1).
- **Keyboard:** go through the changed part with Tab, Enter, Space, the arrow keys and Escape. The order makes sense, and nothing traps you (2.1.1, 2.1.2, 2.4.3).
- **Names and descriptions:** the check sees that a name exists, not that it is right (1.1.1, 2.4.6).
- **Changes on screen:** a screen reader is told about results and counts (4.1.3). Listen once with VoiceOver.
- **Zoom and spacing:** 200% zoom, and wider text spacing, lose nothing (1.4.4, 1.4.12).
- **Films:** captions and descriptions match the new cut, and nothing flashes more than three times in a second (1.2.2, 1.2.5, 2.3.1).
