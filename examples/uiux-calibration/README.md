# Rendered calibration pairs

These three fictional tasks use one DOM fixture per pair. The `variant` query parameter changes presentation. Both sides have the same records, initial state, labels and working local actions. Captions and viewport labels belong to the teaching board.

The separate [item thumbnail study](../../plugins/genscaff/skills/genscaff/assets/calibration/item-thumbnails.webp) shows original artwork from the fictional Jangwang Cinema, Heukgyeol glaze catalogue and nocturnal bookplate exercises. The browser rendered the posters at 54 × 64 CSS pixels and the swatches at 83 × 55. Two approximately 51 × 64 bookplates show how wing outlines can obscure or reveal the cut dots in the same subject. The three paired layouts below have their own interaction checks.

| View | Inspect in the fixture | Packaged comparison |
| --- | --- | --- |
| Seat pricing | Pick a seat, review it and change the duration. Duo costs ₩5,000 per hour for the pair. Two hours cost ₩10,000 and three cost ₩15,000. | [Seat pricing](../../plugins/genscaff/skills/genscaff/assets/calibration/seat-pricing.webp) |
| Exception triage | Compare five open shipments by age. Assign dock B to EX-184 and undo the assignment with the exception filter still on. | [Exception triage](../../plugins/genscaff/skills/genscaff/assets/calibration/exception-triage.webp) |
| Reservation review | Change the duration of NS-418, try an invalid value, cancel or save. The seat and arrival stay visible while the amount changes. | [Reservation review](../../plugins/genscaff/skills/genscaff/assets/calibration/reservation-review.webp) |

Open `index.html?view=seat-pricing&variant=before` from this directory in a browser. Substitute `exception-triage` or `reservation-review` for the view and `after` for the variant. The fixture runs from a local file, with all controls confined to the open document. The PC lounge image is the repository's earlier generated concept image. Both variants reference the same file. [Image provenance](../v2.2.5-pccafe-comparison/assets/provenance.md)

Run `node examples/uiux-calibration/render.cjs` from the repository root with the release-audit skill's local Playwright and Chromium installed. The script captures both variants at matching CSS viewport sizes, checks the actions and horizontal reflow at 320 px, the capture width and 1024 px, compares the text, assets and controls, then writes the three WebP boards. The reservation capture uses a 360 × 328 px viewport to illustrate the space remaining above an open keyboard. The keyboard boundary is an annotation. Physical keyboard focus, invalid input, saving, cancellation and focus restoration are exercised by the script.
