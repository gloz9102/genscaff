// Run with the repository's optional release-audit browser tools installed.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("../../plugins/genscaff/skills/genscaff-release-audit/scripts/node_modules/playwright");

const base = pathToFileURL(path.join(__dirname, "index.html"));
const output = path.resolve(__dirname, "../../plugins/genscaff/skills/genscaff/assets/calibration");
const variants = ["before", "after"];
const studies = [
  {
    view: "seat-pricing", title: "Choose a seat for two", width: 360, height: 478,
    task: "Compare the three hourly rates and review the Duo estimate.",
    captions: [
      ["A higher crop spends space on the ceiling.", "Inline capacity labels shift the starting point of each price."],
      ["A lower crop keeps chairs and screens in view.", "Rates share a right edge. The selected row ties ₩5,000 to two people."],
    ],
  },
  {
    view: "exception-triage", title: "Clear a shipping exception", width: 560, height: 485,
    task: "Find the oldest open shipment and act on its dock conflict.",
    captions: [
      ["The card keeps one shipment together.", "Comparing five ages means tracking across two columns and three levels."],
      ["A shared age column reveals the 42-minute wait.", "Follow EX-184 across one row to its issue and “Use dock B” action."],
    ],
  },
  {
    view: "reservation-review", title: "Change a reservation", width: 360, height: 328,
    task: "Extend a two-person booking from two hours to three and check the revised total.",
    captions: [
      ["The booking details remain easy to read individually.", "The longer summary pushes the revised price and save action below the visible area."],
      ["Two short detail rows retain the booking context.", "The active field, ₩15,000 estimate and Save duration fit together."],
    ],
    boundary: "Reduced viewport · keyboard space reserved",
  },
];

function url(study, variant) {
  const target = new URL(base);
  target.searchParams.set("view", study.view);
  target.searchParams.set("variant", variant);
  return target.href;
}

async function checkActions(page, study) {
  if (study.view === "seat-pricing") {
    const seats = page.locator(".seat");
    for (const [i, amount] of ["₩2,000", "₩2,500", "₩5,000"].entries()) {
      assert.match(await seats.nth(i).innerText(), new RegExp(amount));
    }
    assert.match(await seats.last().innerText(), /2 people/);
    for (const [name, total] of [["Standard","₩4,000"],["Wide","₩5,000"],["Duo","₩10,000"]]) {
      await page.getByRole("radio", { name: new RegExp(name) }).check();
      await page.getByRole("button", { name: "Review seat" }).click();
      assert.equal(await page.locator("#seat-total").textContent(), total);
      if (name === "Duo") {
        await page.locator("#seat-hours").fill("3");
        assert.equal(await page.locator("#seat-total").textContent(), "₩15,000");
      }
      await page.getByRole("button", { name: "Change seat" }).click();
      assert.equal(await page.locator("input:focus").inputValue(), name);
    }
  } else if (study.view === "exception-triage") {
    const open = page.locator("tbody tr");
    const action = page.getByRole("button", { name: "Use dock B for EX-184" });
    assert.equal(await open.count(), 5);
    await action.focus();
    await page.keyboard.press("Enter");
    assert.equal(await open.count(), 4);
    assert.equal(await page.locator("#shipment-feedback").textContent(), "EX-184 · Dock B assigned");
    assert.equal(await page.locator("#undo").evaluate(el => el === document.activeElement), true);
    await page.keyboard.press("Enter");
    assert.equal(await open.count(), 5);
    assert.equal(await page.locator("#filter").isChecked(), true);
    assert.equal(await action.evaluate(el => el === document.activeElement), true);
    await page.locator("#filter").uncheck();
    assert.equal(await open.count(), 6);
    await action.click();
    assert.equal(await page.locator('[data-shipment="EX-184"] .issue').textContent(), "Dock B assigned");
    await page.locator("#undo").click();
    assert.equal(await page.locator("#filter").isChecked(), false);
  } else {
    const hours = page.locator("#duration");
    const summary = page.locator("#summary");
    await page.locator("#edit").focus();
    await page.keyboard.press("Enter");
    assert.equal(await hours.evaluate(el => el === document.activeElement), true);
    await hours.fill("3");
    assert.equal(await page.locator("#draft-price").textContent(), "₩15,000");
    await page.locator("#cancel").click();
    assert.equal(await page.locator("#saved-price").textContent(), "₩10,000");
    await page.locator("#edit").click();
    assert.equal(await hours.inputValue(), "2");
    await hours.fill("0");
    await page.keyboard.press("Enter");
    assert.match(await page.locator("#duration-error").textContent(), /1 to 12/);
    await hours.fill("3");
    await page.keyboard.press("Tab");
    assert.equal(await page.locator("button:focus").innerText(), "Save duration");
    await page.keyboard.press("Enter");
    assert.equal(await page.locator("#edit").evaluate(el => el === document.activeElement), true);
    for (const value of ["Duo · 2 people", "18 Sep · 19:00", "3 hours", "₩15,000"]) {
      assert.ok((await summary.innerText()).includes(value));
    }
  }
}

async function frame(page, study, variant) {
  await page.goto(url(study, variant));
  if (study.view === "reservation-review") {
    await page.locator("#edit").focus();
    await page.keyboard.press("Enter");
    await page.locator("#duration").fill("3");
  }
  await page.evaluate(async () => {
    await Promise.all(Array.from(document.images, img => img.decode()));
    await document.fonts.ready;
  });
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  if (study.view === "seat-pricing") {
    const bounds = await page.locator(".seats button").boundingBox();
    assert.ok(bounds.y + bounds.height <= study.height, "Review seat must fit in the capture");
  }
  if (study.view === "reservation-review") {
    const save = await page.locator("#edit-duration .primary").boundingBox();
    const estimate = await page.locator("#draft-price").boundingBox();
    assert.equal(save.y + save.height <= study.height, variant === "after");
    assert.equal(estimate.y + estimate.height <= study.height, variant === "after");
  }
  return page.screenshot({ animations: "disabled", caret: "hide" });
}

async function board(browser, study, frames) {
  const width = study.width * 2 + 80;
  const page = await browser.newPage({ viewport: { width, height: 1000 }, deviceScaleFactor: 1.25 });
  // All teaching annotations sit outside the captured product viewports.
  const panels = frames.map((capture, i) => `<section>
    <h2>${i ? "After" : "Before"} <span>${study.width} × ${study.height}</span></h2>
    <img alt="" src="data:image/png;base64,${capture.toString("base64")}">
    ${study.boundary ? `<aside>${study.boundary}</aside>` : ""}
    <p><b>${study.captions[i][0]}</b> ${study.captions[i][1]}</p></section>`).join("");
  await page.setContent(`<style>
    * { box-sizing:border-box; } body { margin:0; background:#e8ece9; color:#202a2b; font:16px/1.4 'Segoe UI',Arial,sans-serif; }
    article { padding:19px 24px 22px; } h1 { margin:0; font:500 32px/1.2 Georgia,serif; letter-spacing:-1.2px; }
    header p { margin:5px 0 16px; color:#405355; }
    .pair { display:grid; grid-template-columns:1fr 1fr; gap:32px; }
    section { min-width:0; } h2 { display:flex; align-items:baseline; justify-content:space-between; margin:0 0 7px; font-size:17px; }
    h2 span { color:#4f6262; font:12px Consolas,monospace; }
    img { width:100%; height:auto; display:block; outline:1px solid #a6b3b0; background:white; }
    section p { margin:10px 0 0; font-size:15px; line-height:1.42; }
    aside { position:relative; padding:7px 5px; background:#d3dbd8; color:#394c4f; text-align:center; font-size:12px; border-top:2px dashed #778d8b; }
  </style><article><header><h1>${study.title}</h1><p>${study.task}</p></header><div class="pair">${panels}</div></article>`);
  const png = await page.locator("article").screenshot({ animations: "disabled" });
  const webp = await page.evaluate(async (data) => {
    const image = new Image();
    image.src = "data:image/png;base64," + data;
    await image.decode();
    const canvas = document.createElement("canvas");
    canvas.width = image.width;
    canvas.height = image.height;
    canvas.getContext("2d").drawImage(image, 0, 0);
    return canvas.toDataURL("image/webp", 0.92).split(",")[1];
  }, png.toString("base64"));
  const file = path.join(output, study.view + ".webp");
  fs.writeFileSync(file, Buffer.from(webp, "base64"));
  console.log(`${study.view}: ${fs.statSync(file).size} bytes`);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  const errors = [];
  try {
    fs.mkdirSync(output, { recursive: true });
    for (const study of studies) {
      const frames = [];
      const fixtureSnapshots = [];
      for (const variant of variants) {
        const page = await browser.newPage({ viewport: { width: study.width, height: study.height }, deviceScaleFactor: 1.5 });
        page.on("pageerror", error => errors.push(error.message));
        page.on("console", msg => { if (msg.type() === "error") errors.push(msg.text()); });
        frames.push(await frame(page, study, variant));
        fixtureSnapshots.push(await page.locator("main").evaluate(el => ({
          content: el.textContent.replace(/\s+/g, " ").trim(),
          controls: Array.from(el.querySelectorAll("input, button"), control =>
            [control.id, control.type, control.value, control.checked, control.getAttribute("aria-label")]),
          image: el.querySelector("img")?.getAttribute("src"),
        })));
        for (const width of [320, study.width, 1024]) {
          await page.setViewportSize({ width, height: study.height });
          await page.goto(url(study, variant));
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
          await checkActions(page, study);
        }
        await page.close();
      }
      assert.deepEqual(fixtureSnapshots[0], fixtureSnapshots[1], "Fixtures must use the same copy, data, assets and controls");
      await board(browser, study, frames);
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
