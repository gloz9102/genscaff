"use strict";

const fs = require("fs");
const path = require("path");

function playwrightChromiumPath() {
  try {
    return require("playwright").chromium.executablePath();
  } catch (_) {
    return null;
  }
}

function resolveChromiumPath(config, configDir, explicitOption) {
  const alternateOption = explicitOption === "executable_path" ? "chrome_path" : "executable_path";
  const explicit = config[explicitOption] || config[alternateOption];
  if (explicit) return path.resolve(configDir, explicit);

  const windowsChrome = [process.env.ProgramFiles, process.env["ProgramFiles(x86)"], process.env.LOCALAPPDATA]
    .filter(Boolean)
    .map((directory) => path.join(directory, "Google", "Chrome", "Application", "chrome.exe"));
  const candidates = [
    process.env.CHROME_PATH,
    playwrightChromiumPath(),
    ...windowsChrome,
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
  ];
  for (const candidate of candidates) {
    if (!candidate) continue;
    try {
      if (fs.statSync(candidate).isFile()) return fs.realpathSync(candidate);
    } catch (_) {
      // The next candidate may be available on this host.
    }
  }
  return null;
}

module.exports = { resolveChromiumPath };
