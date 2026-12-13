# Accessibility

SMACLE's screens are web pages that SMACLE serves on your own PC (127.0.0.1) and that you open in your browser. This
page says what has been done for accessibility, and, as plainly, what has not been checked. It was written from the
source code (`smacle_pages.py`); none of it has been tested with assistive technology.

## Flashing images: the live preview

While SMACLE Generate makes an image, it can show a live preview that keeps changing. Images that change fast with
strong contrast can bother people who are sensitive to flashing, so:

- **Calm is the default:** at most one picture a second, with a soft change from one to the next. This is aimed at the
  guideline of no more than three flashes a second (WCAG 2.3.1). It has not been measured or certified.
- **Off** shows only the finished image. You choose it with **Live preview** under the image.
- **Fast** shows every update as it arrives. It is a choice you make yourself and is not meant for people who are
  sensitive to flashing.
- When your system is set to reduce motion (in Windows: Accessibility, Visual effects, Animation effects off; the
  browser reads it as "prefers reduced motion"), the preview starts **off**; if you switch it on anyway, the soft change between pictures is skipped.
- Your own choice is remembered in the browser you made it in. The notice at first start also mentions the switch.

## Other things that are in

- The pages follow the light or dark setting of your system.
- The pages state their language (English); the texts are written for people who are not programmers.

## What has not been checked

- Use with a screen reader, and use with the keyboard alone (apart from the comparison's full-size view, which has its
  own keys). SMACLE uses very few explicit accessibility labels, so a screen reader may well not do well.
- Colour contrast, zooming and text size, and use on a phone or tablet.
- Which browsers work well; that has not been recorded.

## Barriers: please tell us

If something in SMACLE gets in your way, please open an *Issue* (the form "Bug or question") and say what you were
trying to do, what happened, and what would have helped; no technical knowledge is needed. Reports of this kind are
welcome and will be taken seriously, but this is a hobby project with no fixed reply time. Never put an API key, token
or prompt in an Issue.
