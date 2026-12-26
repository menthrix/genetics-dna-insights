// Finds English sentences in the app that have no German version. Run: node tests/check_i18n.js
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const app = path.join(__dirname, "..", "dna");
const read = (name) => fs.readFileSync(path.join(app, name), "utf8");

global.window = global;
global.Node = { TEXT_NODE: 3, ELEMENT_NODE: 1 };
global.NodeFilter = { SHOW_ELEMENT: 1, SHOW_TEXT: 4 };
global.Event = class {};
global.MutationObserver = class { observe() {} };
global.localStorage = { getItem: () => "en", setItem() {} };
global.document = { documentElement: {}, querySelectorAll: () => [], createTreeWalker: () => ({ nextNode: () => null }), dispatchEvent() {} };
(0, eval)(read("static/i18n.js"));

// String and template literals, with every inserted value replaced by the sample "7".
function literals(source) {
  const found = [];
  const scan = (index, stop) => {
    while (index < source.length) {
      const char = source[index];
      if (char === stop) return index;
      if (source.startsWith("//", index) && source[index - 1] !== ":") { index = source.indexOf("\n", index); if (index < 0) return source.length; continue; }
      if (char === "/" && /[(,=:[!&|?{};\n]\s*$/.test(source.slice(Math.max(0, index - 20), index))) {
        let inClass = false;
        for (index += 1; source[index] !== "/" || inClass; index += 1) {
          if (source[index] === "\\") index += 1;
          else if (source[index] === "[") inClass = true;
          else if (source[index] === "]") inClass = false;
        }
      } else if (char === "{") index = scan(index + 1, "}");
      else if (char === '"' || char === "`") {
        let value = "";
        for (index += 1; source[index] !== char; index += 1) {
          if (source[index] === "\\") { index += 1; value += source[index]; }
          else if (char === "`" && source.startsWith("${", index)) { index = scan(index + 2, "}"); value += "7"; }
          else value += source[index];
        }
        found.push(value);
      }
      index += 1;
    }
    return index;
  };
  scan(0);
  return found;
}

const candidates = [...literals(read("static/app.js")), ...literals(read("static/login.js"))];
for (const page of ["static/index.html", "static/login.html"]) {
  const html = read(page);
  candidates.push(...[...html.matchAll(/>([^<>]+)</g)].map((match) => match[1].trim()));
  candidates.push(...[...html.matchAll(/(?:aria-label|placeholder)="([^"]+)"/g)].map((match) => match[1]));
}
for (const name of ["population.py", "analysis.py"]) {
  candidates.push(...[...read(name).matchAll(/(?<!")"([A-Z][^"\n]{30,}\.)"(?!")/g)].map((match) => match[1]));
}
candidates.push(...[...read("estimates.py").matchAll(/"([A-Z][^"\n]{5,})"/g)].map((match) => match[1]));
for (const value of candidates) {
  if (/[a-z]{2,} [a-z]{2,}/i.test(value)) global.dnaLanguage.german(value);
}
const allowed = fs.readFileSync(path.join(__dirname, "i18n_allowed.txt"), "utf8").split("\n").filter(Boolean);
const open = [...global.dnaLanguage.missing].filter((value) => !allowed.includes(value));
for (const value of open) console.log(value);
process.exitCode = open.length ? 1 : 0;

if (process.argv[2]) for (const line of fs.readFileSync(process.argv[2], "utf8").split("\n")) if (line) console.log(`${line}\n   → ${global.dnaLanguage.german(line)}`);
