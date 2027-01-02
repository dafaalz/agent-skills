const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const CLI_TIMEOUT_MS = 5000;
const HOSTILE_CLI_TIMEOUT_MS = 15000;
const HAS_SAFE_INPUT_OPEN =
  Number.isInteger(fs.constants.O_NOFOLLOW) &&
  fs.constants.O_NOFOLLOW !== 0 &&
  Number.isInteger(fs.constants.O_NONBLOCK) &&
  fs.constants.O_NONBLOCK !== 0;

const TERMINAL_CONTROL_PAYLOAD = "\u001b\u0007\u0085\u202e\u034f\ufe0f";
const TERMINAL_CONTROL_BYTES = [
  Buffer.from([0x1b]),
  Buffer.from([0x07]),
  Buffer.from("\u0085"),
  Buffer.from("\u202e"),
  Buffer.from("\u034f"),
  Buffer.from("\ufe0f"),
];

function createRunCli(validatorPath, tmpPrefix, fileName) {
  return function runCli(contents, options = {}) {
    const { nodeArgs = [], extraArgs = [], timeout = CLI_TIMEOUT_MS } = options;
    const directory = fs.mkdtempSync(path.join(os.tmpdir(), tmpPrefix));
    const filePath = path.join(directory, fileName);
    try {
      fs.writeFileSync(filePath, contents);
      return spawnSync(process.execPath, [...nodeArgs, validatorPath, filePath, ...extraArgs], {
        encoding: "utf8",
        timeout,
      });
    } finally {
      fs.rmSync(directory, { recursive: true, force: true });
    }
  };
}

function cliOutput(result) {
  return `${result.stdout}${result.stderr}`;
}

function assertNoInjectedControlBytes(output) {
  const bytes = Buffer.isBuffer(output) ? output : Buffer.from(output, "utf8");
  for (const marker of TERMINAL_CONTROL_BYTES) {
    assert.equal(bytes.indexOf(marker), -1, `found raw control bytes ${marker.toString("hex")}`);
  }
}

module.exports = {
  CLI_TIMEOUT_MS,
  HOSTILE_CLI_TIMEOUT_MS,
  HAS_SAFE_INPUT_OPEN,
  TERMINAL_CONTROL_PAYLOAD,
  TERMINAL_CONTROL_BYTES,
  assertNoInjectedControlBytes,
  cliOutput,
  createRunCli,
};
