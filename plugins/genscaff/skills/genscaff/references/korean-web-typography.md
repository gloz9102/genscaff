# Korean web typography

Start with the product’s existing type tokens, font files, locale and supported weights. Keep a specified or established face when it covers the task. If the direction is open, compare the current stack and a plausible alternative on the same Korean content, at the same size, weight, line height and available width. For a Quick change, use the affected component as the specimen.

## Choose for the reading task

| Where the user reads | Candidates worth comparing | What decides |
| --- | --- | --- |
| Booking, commerce, forms, dense operational UI | Existing system sans, Pretendard or SUIT. Pretendard has a variable, dynamically subsetted web distribution. SUIT was designed for UI body text. | Read a short label with a final consonant, a long control label, an ID and two prices at the smallest supported size. Look for open counters, distinct digits, legible secondary text and a unit that stays with its value. [Pretendard](https://github.com/orioncactus/pretendard) · [SUIT](https://github.com/sun-typeface/SUIT) |
| Government service using KRDS | Use the project’s KRDS tokens and **Pretendard GOV** when adopting its standard style. | Test the form’s label, hint and error together. KRDS uses a 17px base in its standard style to suit this face. Other products can set their own scale. [KRDS typography](https://www.krds.go.kr/html/site/style/style_03.html) |
| Essays, culture, a publication or a campaign lead | Try Maru Buri or Noto Serif KR on a headline and a real paragraph. Keep the established UI face for navigation and actions where it reads better. | Check fine strokes and final consonants across several lines on a phone. Adopt the serif for the roles where its rhythm suits the material. [Maru Buri](https://hangeul.naver.com/font/maru) · [Noto Serif KR](https://fonts.google.com/noto/specimen/Noto+Serif+KR) |

Kyobo’s daily bestseller list rendered a price in Pretendard Bold at 16px and its cart button in Medium at 14px in the December 2026 sample. The weight change gives the price emphasis within one family. [Kyobo bestseller list](https://store.kyobobook.co.kr/bestseller/online/daily)

For a bilingual identity, compare the Hangul block, Latin capitals and numerals on a single baseline. The Woowacon designers adjusted the relative size and weight of the Hangul and Latin glyphs in Interop for their event site. Use a brand face only where the project holds the corresponding web rights. [Woowacon’s account](https://techblog.woowahan.com/20142/)

## Set the type in context

- Try actual product strings first. A useful substitute is `읽은 책 12권`, `18,900원`, `A-108 / 11:40` and `수령 일정 변경`. Look at the lower strokes of 읽, the baseline of the amount and its unit, and the prominence of the action. For booking or stock IDs, check whether a reader can distinguish `O0` and `I1l`. A Latin display face with a Hangul fallback can give a single heading two visibly different weights. [Compare the same Korean specimen in three faces](../assets/calibration/korean-type-specimen.webp)
- Give title, reading text, label and quantitative value distinct roles. In a new system, try a 1rem body with unitless line height around 1.5–1.65, normal tracking and a supported medium or semibold emphasis. Give long reading passages more leading if adjacent lines crowd the 받침. Adjust display tracking on the actual title. Compare aligned price columns with `font-variant-numeric: tabular-nums` where the face supports it.
- Set the document or content language to `ko`. Compare normal Hangul line breaks with `word-break: keep-all` on a short heading or action where preserving phrases helps. Give long names and IDs an escape such as `overflow-wrap: anywhere` in their wrapping container. Allow a row to reflow before shrinking essential text or clipping the price. [CSS Text line breaking](https://www.w3.org/TR/css-text-3/#word-break-property)

## Deliver and verify

This example assumes the project serves the licensed SUIT variable file at the indicated path. If the framework already registers the font, reuse its family or CSS variable.

```css
@font-face {
  font-family: "SUIT Variable";
  src: url("/fonts/SUIT-Variable.woff2") format("woff2");
  font-weight: 100 900;
  font-style: normal;
  font-display: swap;
}
:root {
  --font-ui: "SUIT Variable", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif;
}
body { font-family: var(--font-ui); }
button, input, select, textarea { font-family: inherit; }
```

Use the family name and weight range in the chosen distribution. A stack only names candidates. Load authorized WOFF2 assets through the project’s font loader or stylesheet, retain the release’s license and notices when bundling, and use the project’s system stack when remote fonts are unavailable. For a new Korean web font, compare bytes and requests on a cold visit. A publisher’s Unicode subsets or just the required static weights can reduce transfer. Preload only a measured critical resource. Choose the font-display policy with the fallback layout in view. [SEED font loading](https://seed-design.io/react/getting-started/styling/fonts) · [Web font delivery](https://web.dev/learn/performance/optimize-web-fonts)

Inspect a Hangul text node and a separate Latin or numeric run. Computed CSS lists candidates. The browser’s rendered-font inspector identifies the face that painted the glyphs. At the narrowest supported width, compare the same data with the web font loaded and with its requests blocked on a fresh visit. Check the amount, full action label, line endings and focus at enlarged text size. Record the face actually observed, one tradeoff and any fallback failure in the existing verification notes. If the runtime exposes only the declared stack, label it as such.
