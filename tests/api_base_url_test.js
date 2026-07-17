#!/usr/bin/env node
const fs = require("fs");
const vm = require("vm");
const path = require("path");

const appPath = path.resolve(__dirname, "../static/app.js");
const source = fs.readFileSync(appPath, "utf8");

function resolveFor(location, configured = "") {
  const sandbox = {
    window: { location, JATI_API_BASE_URL: configured },
    localStorage: {
      getItem() { return null; },
      setItem() {},
      removeItem() {},
    },
    document: {
      querySelector() { return null; },
      querySelectorAll() { return []; },
      addEventListener() {},
    },
    console,
    Date,
    Intl,
    Set,
    String,
    JSON,
    Math,
    Number,
    Boolean,
    Array,
    Object,
    Promise,
    URL,
    Blob,
    setTimeout() {},
    clearTimeout() {},
    setInterval() {},
    clearInterval() {},
  };
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(`${source}\n;globalThis.__resolvedApiBase = API_BASE_URL;`, sandbox);
  return sandbox.__resolvedApiBase;
}

const cases = [
  [
    { protocol: "http:", hostname: "127.0.0.1", port: "5500", origin: "http://127.0.0.1:5500" },
    "",
    "http://127.0.0.1:8000",
  ],
  [
    { protocol: "http:", hostname: "localhost", port: "5500", origin: "http://localhost:5500" },
    "",
    "http://localhost:8000",
  ],
  [
    { protocol: "http:", hostname: "127.0.0.1", port: "8000", origin: "http://127.0.0.1:8000" },
    "",
    "",
  ],
  [
    { protocol: "http:", hostname: "127.0.0.1", port: "9000", origin: "http://127.0.0.1:9000" },
    "",
    "",
  ],
  [
    { protocol: "file:", hostname: "", port: "", origin: "null" },
    "",
    "http://127.0.0.1:8000",
  ],
  [
    { protocol: "http:", hostname: "127.0.0.1", port: "5500", origin: "http://127.0.0.1:5500" },
    "http://127.0.0.1:9100/",
    "http://127.0.0.1:9100",
  ],
];

for (const [location, configured, expected] of cases) {
  const actual = resolveFor(location, configured);
  if (actual !== expected) {
    throw new Error(`API base mismatch for ${JSON.stringify(location)}: expected ${expected}, got ${actual}`);
  }
}

console.log("PASS: resolver API Live Server 5500 menuju backend 8000 dan override port khusus");
