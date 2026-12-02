// Capture an observed static evaluation page with the optional audit browser.
const fs = require("node:fs/promises");
const http = require("node:http");
const path = require("node:path");
const { createHash, randomUUID } = require("node:crypto");
const { createRequire } = require("node:module");
const { once } = require("node:events");
const { parseArgs } = require("node:util");
const { chromium } = createRequire(path.resolve(__dirname,
  "../plugins/genscaff/skills/genscaff-release-audit/scripts/package.json"))("playwright");

const contentTypes = {
  ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8",
  ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png",
  ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
  ".woff2": "font/woff2", ".woff": "font/woff", ".avif": "image/avif",
};

async function withSite(workspace, visit) {
  const root = await fs.realpath(workspace);
  const server = http.createServer(async (request, response) => {
    try {
      const url = new URL(request.url, "http://localhost");
      const parts = decodeURIComponent(url.pathname).split("/").filter(Boolean);
      if (parts.some(part => part.startsWith(".") || /[\\:]/.test(part))) throw Error("invalid path");
      const file = await fs.realpath(path.join(root, ...(parts.length ? parts : ["index.html"])));
      const relative = path.relative(root, file);
      if (!relative || relative.startsWith("..") || path.isAbsolute(relative)) throw Error("outside root");
      const body = await fs.readFile(file);
      response.writeHead(200, {"Content-Type": contentTypes[path.extname(file)] || "application/octet-stream"});
      response.end(body);
    } catch {
      response.writeHead(404).end();
    }
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  try {
    await visit(`http://127.0.0.1:${server.address().port}`);
  } finally {
    await new Promise(resolve => server.close(resolve));
  }
}

async function writeJson(file, data) {
  const temporary = file + "." + randomUUID() + ".tmp";
  await fs.writeFile(temporary, JSON.stringify(data, null, 2) + "\n");
  try { await fs.rename(temporary, file); }
  finally { await fs.rm(temporary, {force: true}); }
}

async function readJson(file, fallback) {
  try { return JSON.parse(await fs.readFile(file, "utf8")); }
  catch (error) {
    if (error.code === "ENOENT") return fallback;
    throw error;
  }
}

async function capture(runDir, entry, viewports) {
  const run = await fs.realpath(runDir);
  if (entry.split("/").some(part => !part || part.startsWith(".") || /[\\:?#]/.test(part))) {
    throw Error("The entry must be a relative page in the generated workspace.");
  }
  const captures = [];
  const observations = [];
  const folder = path.join(run, "parent-captures");
  await fs.mkdir(folder, {recursive: true});
  const browser = await chromium.launch({headless: true, executablePath: process.env.CHROME_PATH || undefined});
  try {
    await withSite(path.join(run, "workspace"), async origin => {
      for (const viewport of viewports) {
        const context = await browser.newContext({viewport, locale: "ko-KR", deviceScaleFactor: 1, serviceWorkers: "block"});
        try {
          await context.route("**/*", route => new URL(route.request().url()).origin === origin
            ? route.continue() : route.abort());
          await context.routeWebSocket("**/*", socket => socket.close());
          const page = await context.newPage();
          const errors = [];
          page.on("pageerror", error => errors.push(error.message));
          page.on("console", message => { if (message.type() === "error") errors.push(message.text()); });
          const response = await page.goto(origin + "/" + entry, {waitUntil: "load", timeout: 15000});
          if (!response?.ok()) throw Error(`Entry failed to load at ${entry}.`);
          const png = await page.screenshot({animations: "disabled", timeout: 10000});
          const sha256 = createHash("sha256").update(png).digest("hex");
          const name = `initial-${viewport.width}-${sha256.slice(0, 16)}.png`;
          await fs.writeFile(path.join(folder, name), png);
          captures.push({path: `parent-captures/${name}`, source: "browser", state: "initial", viewport, sha256});
          const pageWidth = await page.evaluate(() => document.documentElement.scrollWidth);
          observations.push({viewport, pageWidth, errors, title: await page.title()});
        } finally { await context.close(); }
      }
    });
  } finally { await browser.close(); }
  const manifestPath = path.join(run, "capture-manifest.json");
  const manifest = await readJson(manifestPath, {schema_version: 1, captures: []});
  if (manifest.schema_version !== 1 || !Array.isArray(manifest.captures)) throw Error("Invalid capture manifest.");
  const sameSize = viewport => viewports.some(size => size.width === viewport.width && size.height === viewport.height);
  const retained = manifest.captures.filter(item => item.state !== "initial" || !sameSize(item.viewport));
  const observationPath = path.join(folder, "initial-observations.json");
  const prior = await readJson(observationPath, []);
  await writeJson(observationPath, [...prior.filter(row => !sameSize(row.viewport)), ...observations]);
  await writeJson(manifestPath, {schema_version: 1, captures: [...retained, ...captures]});
  console.log(JSON.stringify(observations));
}

async function main() {
  const {values, positionals} = parseArgs({
    allowPositionals: true, options: {viewport: {type: "string", multiple: true}},
  });
  if (positionals.length < 1 || positionals.length > 2) {
    throw Error("Usage: node tools/capture_eval.cjs RUN_DIRECTORY [relative-entry.html] [--viewport WIDTHxHEIGHT]");
  }
  const sizes = values.viewport || ["1440x900", "390x844"];
  const viewports = Array.from(new Set(sizes), size => {
    const match = /^([1-9]\d{0,3})x([1-9]\d{0,3})$/.exec(size);
    if (!match) throw Error("A viewport requires WIDTHxHEIGHT in positive CSS pixels.");
    return {width: Number(match[1]), height: Number(match[2])};
  });
  await capture(positionals[0], positionals[1] || "index.html", viewports);
}

if (require.main === module) main().catch(error => { console.error(error.message); process.exitCode = 1; });

module.exports = {withSite};
