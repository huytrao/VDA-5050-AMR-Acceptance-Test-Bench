# BUG-001: slide deck cannot scroll

Status: `Confirmed`

## Actual behavior

`slide.html` rendered the first slide taller than the viewport but locked the page with
`body { overflow: hidden; }` and absolute-positioned slides. The user reported the page could not
be scrolled and provided a screenshot showing the first slide clipped at the bottom.

## Expected behavior

The slide deck should allow vertical mouse-wheel/trackpad scrolling through all slides. Keyboard
and button navigation may remain available, but they must not be the only way to navigate the
content.

## Evidence

- User-provided screenshot in the current conversation showed the first slide clipped and no way to
  scroll down.
- Static inspection found `body { overflow: hidden; }`, `.deck { overflow: hidden; }`, and
  absolute-positioned `.slide` sections in `slide.html`.

## Impact

The presentation artifact is difficult to review because content below the visible viewport is
inaccessible by normal scrolling. This directly affects the project portfolio/demo experience.

## Related context

- Artifact: `slide.html`
- Task/PR: current Codex fix for scrollable slide deck and viewport-triggered animations

## Validation

Code was changed to use document-flow slide sections, vertical scrolling, scroll-snap proximity,
`scrollIntoView` button/keyboard navigation, and viewport-triggered reveal animations. Static
validation confirmed the new scroll and animation hooks exist. Browser visual QA is still pending
because the in-app browser backend was unavailable in this turn.
