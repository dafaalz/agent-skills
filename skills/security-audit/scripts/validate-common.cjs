const fs = require("node:fs");
const path = require("node:path");
const { TextDecoder } = require("node:util");

const SHARED_LIMITS = Object.freeze({
  inputBytes: 5 * 1024 * 1024,
  nestingDepth: 64,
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
    const clipped = value.length > MAX_DIAGNOSTIC_STRING_LENGTH ? `${value.slice(0, MAX_DIAGNOSTIC_STRING_LENGTH)}...` : value;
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
  if (typeof value !== "string" || value.length === 0 || !hasValidUnicodeScalarValues(value) || value.trim() !== value || PATH_FORBIDDEN_CHARACTER.test(value) || value.includes("\\") || value.includes(":")) return false;
  if (path.posix.isAbsolute(value) || path.win32.isAbsolute(value) || /^[A-Za-z]:/.test(value) || value.startsWith("~")) return false;
  return value.split("/").every((seg) => seg !== "" && seg !== "." && seg !== ".." && !/[ .]$/u.test(seg) && !WINDOWS_RESERVED_COMPONENT.test(seg));
}

function readFileWithinLimit(file, maxBytes = SHARED_LIMITS.inputBytes) {
  const { O_NOFOLLOW: noFollow, O_NONBLOCK: nonBlock, O_RDONLY: readOnly } = fs.constants;
  if (!Number.isInteger(noFollow) || noFollow === 0 || !Number.isInteger(nonBlock) || nonBlock === 0) {
    throw new SafeInputError("OS no-follow and nonblocking input protection is unavailable");
  }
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
    try { return UTF8_DECODER.decode(Buffer.concat(chunks, bytesRead)); } catch { throw new SafeInputError("input is not valid UTF-8"); }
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
  createErrorList,
  escapeUnsafeDiagnosticCharacters,
  hasOwn,
  hasValidUnicodeScalarValues,
  hasVisibleProse,
  isSafeRelativePath,
  readFileWithinLimit,
  safeQuote,
};
