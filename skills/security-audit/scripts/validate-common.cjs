const fs = require("node:fs");
const path = require("node:path");
const { TextDecoder } = require("node:util");

const SHARED_LIMITS = Object.freeze({
  inputBytes: 5 * 1024 * 1024,
  nestingDepth: 64,
  objectFields: 1000,
  preflightValues: 500000,
  validationErrors: 100,
});
const VISIBLE_CONTENT = /[^\p{White_Space}\p{Cc}\p{Cf}\p{Default_Ignorable_Code_Point}]/u;
const PATH_FORBIDDEN_CHARACTER = /[\p{Cc}\p{Cf}\p{Zl}\p{Zp}\p{Default_Ignorable_Code_Point}]/u;
const WINDOWS_RESERVED_COMPONENT = /^(?:con|prn|aux|nul|clock\$|conin\$|conout\$|com[1-9\u00b9\u00b2\u00b3]|lpt[1-9\u00b9\u00b2\u00b3])(?:\.|$)/iu;
const UTF8_DECODER = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });
const UNSAFE_DIAGNOSTIC_CHARACTER = /[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}\p{Default_Ignorable_Code_Point}]/gu;
const MAX_DIAGNOSTIC_STRING_LENGTH = 256;
const hasOwn = (value, key) => Object.prototype.hasOwnProperty.call(value, key);

class JsonStructureError extends Error {}
class SafeInputError extends Error {}

function escapeUnsafeDiagnosticCharacters(value) {
  return String(value).replace(UNSAFE_DIAGNOSTIC_CHARACTER, (ch) => {
    const cp = ch.codePointAt(0);
    return cp <= 0xffff ? `\\u${cp.toString(16).padStart(4, "0")}` : `\\u{${cp.toString(16)}}`;
  });
}

function safeQuote(value) {
  let serialized;
  if (typeof value === "string") {
    let clipped = value;
    if (value.length > MAX_DIAGNOSTIC_STRING_LENGTH) {
      let cut = MAX_DIAGNOSTIC_STRING_LENGTH;
      const last = value.charCodeAt(cut - 1);
      if (last >= 0xd800 && last <= 0xdbff) cut -= 1;
      clipped = `${value.slice(0, cut)}...`;
    }
    serialized = JSON.stringify(clipped);
  } else if (value === null || typeof value === "boolean" || (typeof value === "number" && Number.isFinite(value))) {
    serialized = String(value);
  } else {
    serialized = `"<${Array.isArray(value) ? "array" : typeof value}>"`;
  }
  return escapeUnsafeDiagnosticCharacters(serialized);
}

function createErrorList(maxErrors = SHARED_LIMITS.validationErrors) {
  const errors = [];
  Object.defineProperty(errors, "push", {
    value(...messages) {
      const remaining = maxErrors - this.length;
      if (remaining > 0) Array.prototype.push.apply(this, messages.slice(0, remaining).map(escapeUnsafeDiagnosticCharacters));
      return this.length;
    },
  });
  return errors;
}

function hasValidUnicodeScalarValues(value) {
  for (let i = 0; i < value.length; i++) {
    const first = value.charCodeAt(i);
    if (first >= 0xd800 && first <= 0xdbff) {
      const second = value.charCodeAt(++i);
      if (Number.isNaN(second) || second < 0xdc00 || second > 0xdfff) return false;
    } else if (first >= 0xdc00 && first <= 0xdfff) {
      return false;
    }
  }
  return true;
}

function hasVisibleProse(value) {
  return hasValidUnicodeScalarValues(value) && VISIBLE_CONTENT.test(value);
}

function isSafeRelativePath(value) {
  if (typeof value !== "string" || value.length === 0 || !hasValidUnicodeScalarValues(value) || value.trim() !== value || PATH_FORBIDDEN_CHARACTER.test(value) || /[\\:"<>|?*]/.test(value)) return false;
  if (path.posix.isAbsolute(value) || path.win32.isAbsolute(value) || /^[A-Za-z]:/.test(value) || value.startsWith("~")) return false;
  return value.split("/").every((seg) => seg !== "" && seg !== "." && seg !== ".." && !/^[ ]|[ .]$/u.test(seg) && !WINDOWS_RESERVED_COMPONENT.test(seg));
}

function assertNoParentSymlink(file) {
  const abs = path.resolve(file);
  const root = path.parse(abs).root;
  const relParts = abs.slice(root.length).split(path.sep).filter(Boolean);
  const darwinCompat = process.platform === "darwin" ? new Set(["/var", "/tmp", "/etc"]) : new Set();
  let cur = root;
  for (let i = 0; i < relParts.length - 1; i++) {
    cur = path.join(cur, relParts[i]);
    if (darwinCompat.has(cur)) continue;
    let lst;
    try {
      lst = fs.lstatSync(cur);
    } catch (error) {
      if (error && (error.code === "ENOENT" || error.code === "ENOTDIR")) return;
      throw error;
    }
    if (lst.isSymbolicLink()) throw new SafeInputError("input parent directory must not be a symlink");
  }
}

function preflightJsonText(contents, limits) {
  const {
    topLevelMax,
    arrayItems,
    objectFields = SHARED_LIMITS.objectFields,
    preflightValues = SHARED_LIMITS.preflightValues,
    nestingDepth = SHARED_LIMITS.nestingDepth,
    topLevelLabel = "top-level unit",
  } = limits;
  const containers = [];
  let rootState = "value";
  let inString = false;
  let escaped = false;
  let totalValues = 0;

  function fail(message) {
    throw new JsonStructureError(`input ${message}`);
  }

  function currentContainer() {
    return containers[containers.length - 1];
  }

  function countValue() {
    totalValues++;
    if (totalValues > preflightValues) {
      fail(`exceeds ${preflightValues} total value limit`);
    }
  }

  function beginValue() {
    const container = currentContainer();
    if (!container) {
      if (rootState !== "value") fail("has malformed JSON structure");
      rootState = "end";
    } else if (container.type === "array") {
      if (container.state !== "firstValueOrEnd" && container.state !== "value") {
        fail("has malformed JSON array structure");
      }
      container.items++;
      const limit = container.topLevel ? topLevelMax : arrayItems;
      if (container.items > limit) {
        fail(container.topLevel && topLevelMax !== arrayItems
          ? `exceeds ${limit} ${topLevelLabel} limit`
          : `exceeds ${limit} item array limit`);
      }
      container.state = "commaOrEnd";
    } else {
      if (container.state !== "value") fail("has malformed JSON object structure");
      container.state = "commaOrEnd";
    }
    countValue();
  }

  function beginString() {
    const container = currentContainer();
    if (container && container.type === "object" &&
        (container.state === "firstKeyOrEnd" || container.state === "key")) {
      container.fields++;
      if (container.fields > objectFields) {
        fail(`exceeds ${objectFields} field object limit`);
      }
      container.state = "colon";
    } else {
      beginValue();
    }
    inString = true;
  }

  function beginContainer(type) {
    beginValue();
    if (containers.length >= nestingDepth) {
      fail(`exceeds ${nestingDepth} level nesting depth limit`);
    }
    containers.push(type === "array"
      ? { type, state: "firstValueOrEnd", items: 0, topLevel: containers.length === 0 }
      : { type, state: "firstKeyOrEnd", fields: 0 });
  }

  function closeContainer(type) {
    const container = currentContainer();
    if (!container || container.type !== type) fail("has mismatched JSON containers");
    const canClose = type === "array"
      ? container.state === "firstValueOrEnd" || container.state === "commaOrEnd"
      : container.state === "firstKeyOrEnd" || container.state === "commaOrEnd";
    if (!canClose) fail(`has malformed JSON ${type} structure`);
    containers.pop();
  }

  function isWhitespace(character) {
    return character === " " || character === "\t" || character === "\r" || character === "\n";
  }

  function isTokenDelimiter(character) {
    return isWhitespace(character) || character === "," || character === ":" ||
      character === "[" || character === "]" || character === "{" ||
      character === "}" || character === "\"";
  }

  for (let index = 0; index < contents.length; index++) {
    const character = contents[index];
    if (inString) {
      if (escaped) {
        escaped = false;
      } else if (character === "\\") {
        escaped = true;
      } else if (character === "\"") {
        inString = false;
      }
      continue;
    }
    if (isWhitespace(character)) continue;

    if (character === "\"") {
      beginString();
    } else if (character === "[") {
      beginContainer("array");
    } else if (character === "{") {
      beginContainer("object");
    } else if (character === "]") {
      closeContainer("array");
    } else if (character === "}") {
      closeContainer("object");
    } else if (character === ":") {
      const container = currentContainer();
      if (!container || container.type !== "object" || container.state !== "colon") {
        fail("has malformed JSON object structure");
      }
      container.state = "value";
    } else if (character === ",") {
      const container = currentContainer();
      if (!container || container.state !== "commaOrEnd") fail("has malformed JSON collection structure");
      container.state = container.type === "array" ? "value" : "key";
    } else {
      beginValue();
      while (index + 1 < contents.length && !isTokenDelimiter(contents[index + 1])) index++;
    }
  }

  if (inString) fail("has an unterminated JSON string");
  if (containers.length > 0) fail("has truncated JSON structure");
  if (rootState !== "end") fail("has no JSON value");
}

function readFileWithinLimit(file, maxBytes = SHARED_LIMITS.inputBytes, options = {}) {
  const { checkParentSymlinks = true } = options;
  const { O_NOFOLLOW: noFollow, O_NONBLOCK: nonBlock, O_RDONLY: readOnly } = fs.constants;
  if (!Number.isInteger(noFollow) || noFollow === 0 || !Number.isInteger(nonBlock) || nonBlock === 0) {
    throw new SafeInputError("OS no-follow and nonblocking input protection is unavailable");
  }
  if (checkParentSymlinks) assertNoParentSymlink(file);
  let fd;
  try {
    fd = fs.openSync(file, readOnly | noFollow | nonBlock);
  } catch (error) {
    if (error && (error.code === "ELOOP" || error.code === "EMLINK")) throw new SafeInputError("input must not be a symlink");
    throw error;
  }
  try {
    const stat = fs.fstatSync(fd);
    if (!stat.isFile()) throw new SafeInputError("input must be a regular file");
    if (stat.size > maxBytes) throw new SafeInputError(`input exceeds ${maxBytes} byte limit`);
    const chunks = [];
    const buf = Buffer.allocUnsafe(64 * 1024);
    let bytesRead = 0;
    while (true) {
      const count = fs.readSync(fd, buf, 0, buf.length, null);
      if (count === 0) break;
      bytesRead += count;
      if (bytesRead > maxBytes) throw new SafeInputError(`input exceeds ${maxBytes} byte limit`);
      chunks.push(Buffer.from(buf.subarray(0, count)));
    }
    const raw = Buffer.concat(chunks, bytesRead);
    if (raw.length >= 3 && raw[0] === 0xef && raw[1] === 0xbb && raw[2] === 0xbf) {
      throw new SafeInputError("input must not start with a UTF-8 BOM");
    }
    try { return UTF8_DECODER.decode(raw); } catch { throw new SafeInputError("input is not valid UTF-8"); }
  } finally {
    fs.closeSync(fd);
  }
}

module.exports = {
  JsonStructureError,
  MAX_DIAGNOSTIC_STRING_LENGTH,
  PATH_FORBIDDEN_CHARACTER,
  SHARED_LIMITS,
  SafeInputError,
  UNSAFE_DIAGNOSTIC_CHARACTER,
  UTF8_DECODER,
  VISIBLE_CONTENT,
  WINDOWS_RESERVED_COMPONENT,
  assertNoParentSymlink,
  createErrorList,
  escapeUnsafeDiagnosticCharacters,
  hasOwn,
  hasValidUnicodeScalarValues,
  hasVisibleProse,
  isSafeRelativePath,
  preflightJsonText,
  readFileWithinLimit,
  safeQuote,
};
