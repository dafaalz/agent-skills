#!/usr/bin/env node

/**
 * Validates findings.json against report-schema.json.
 * Usage: node validate-findings.cjs <path-to-findings.json> [--ledger <path-to-coverage-ledger.json>]
 *
 * This is a dependency-free interpreter for the JSON Schema keywords used by
 * report-schema.json, plus finding-specific checks that are clearer in code.
 */

const path = require("path");
const {
  JsonStructureError,
  PATH_FORBIDDEN_CHARACTER,
  SHARED_LIMITS,
  SafeInputError,
  UNSAFE_DIAGNOSTIC_CHARACTER,
  VISIBLE_CONTENT,
  WINDOWS_RESERVED_COMPONENT,
  createErrorList: createBoundedErrorList,
  escapeUnsafeDiagnosticCharacters,
  hasOwn,
  hasValidUnicodeScalarValues,
  hasVisibleProse,
  isSafeRelativePath: isSafeRelativeSourcePath,
  preflightJsonText: sharedPreflightJsonText,
  readFileWithinLimit: readBoundedFile,
  safeQuote,
} = require("./validate-common.cjs");
const SUPPORTED_TYPES = new Set(["object", "array", "string", "integer", "number", "boolean", "null"]);
const SUPPORTED_KEYWORDS = new Set([
  "$comment",
  "$schema",
  "additionalProperties",
  "const",
  "description",
  "enum",
  "items",
  "maximum",
  "minimum",
  "minItems",
  "minLength",
  "minProperties",
  "oneOf",
  "pattern",
  "properties",
  "required",
  "type",
  "uniqueItems",
  "visibleContent",
]);
const SEVERITY_RANK = new Map([
  ["informational", 0],
  ["low", 1],
  ["medium", 2],
  ["high", 3],
  ["critical", 4],
]);
const LIMITS = Object.freeze({
  ...SHARED_LIMITS,
  arrayItems: 1000,
  canonicalKeyBytes: 1024 * 1024,
  uniqueSetBytes: 5 * 1024 * 1024,
});
const REGEX_CACHE = new Map();
const createErrorList = () => createBoundedErrorList(LIMITS.validationErrors);
const readFileWithinLimit = (file, options) => readBoundedFile(file, LIMITS.inputBytes, options);

function getCachedRegExp(pattern) {
  let compiled = REGEX_CACHE.get(pattern);
  if (!compiled) {
    compiled = new RegExp(pattern, "u");
    REGEX_CACHE.set(pattern, compiled);
  }
  return compiled;
}

function ownProp(obj, key) {
  return obj !== null && typeof obj === "object" && hasOwn(obj, key) ? obj[key] : undefined;
}

function propertyPath(base, key) {
  return /^[A-Za-z_][A-Za-z0-9_]*$/.test(key)
    ? `${base}.${key}`
    : `${base}[${safeQuote(key)}]`;
}

function typeOf(value) {
  if (Array.isArray(value)) return "array";
  if (value === null) return "null";
  return typeof value;
}

function deepEqual(left, right) {
  if (left === right) return true;
  if (typeOf(left) !== typeOf(right)) return false;
  if (Array.isArray(left)) {
    return left.length === right.length && left.every((value, index) => deepEqual(value, right[index]));
  }
  if (left !== null && typeof left === "object") {
    const leftKeys = Object.keys(left);
    const rightKeys = Object.keys(right);
    return leftKeys.length === rightKeys.length &&
      leftKeys.every((key) => hasOwn(right, key) && deepEqual(left[key], right[key]));
  }
  return false;
}

function codePointLength(value) {
  let length = 0;
  let index = 0;
  while (index < value.length) {
    const first = value.charCodeAt(index++);
    if (first >= 0xd800 && first <= 0xdbff && index < value.length) {
      const second = value.charCodeAt(index);
      if (second >= 0xdc00 && second <= 0xdfff) index++;
    }
    length++;
  }
  return length;
}

function canonicalKey(value) {
  const chunks = [];
  let bytes = 0;

  function append(chunk) {
    bytes += Buffer.byteLength(chunk);
    if (bytes > LIMITS.canonicalKeyBytes) {
      throw new Error(`canonical key exceeds ${LIMITS.canonicalKeyBytes} byte limit`);
    }
    chunks.push(chunk);
  }

  function encode(item) {
    const type = typeOf(item);
    if (type === "null") {
      append("null");
    } else if (type === "string") {
      append(`string:${JSON.stringify(item)}`);
    } else if (type === "number") {
      append(`number:${Number.isNaN(item) ? "NaN" : Object.is(item, -0) ? "0" : String(item)}`);
    } else if (type === "boolean") {
      append(`boolean:${item ? "true" : "false"}`);
    } else if (type === "array") {
      append("array:[");
      item.forEach((entry, index) => {
        if (index > 0) append(",");
        encode(entry);
      });
      append("]");
    } else if (type === "object") {
      append("object:{");
      Object.keys(item).sort().forEach((key, index) => {
        if (index > 0) append(",");
        append(JSON.stringify(key));
        append(":");
        encode(item[key]);
      });
      append("}");
    } else {
      append(`${type}:${String(item)}`);
    }
  }

  encode(value);
  return { key: chunks.join(""), bytes };
}

function collectDataLimitErrors(value, location = "$data") {
  const stack = [{ value, location, depth: value !== null && typeof value === "object" ? 1 : 0 }];
  const seen = new WeakSet();
  let visited = 0;

  while (stack.length > 0) {
    const current = stack.pop();
    visited++;
    if (visited > LIMITS.preflightValues) {
      return [escapeUnsafeDiagnosticCharacters(`${location}: exceeds ${LIMITS.preflightValues} total value limit`)];
    }
    if (current.value === null || typeof current.value !== "object") continue;
    if (current.depth > LIMITS.nestingDepth) {
      return [escapeUnsafeDiagnosticCharacters(`${current.location}: exceeds ${LIMITS.nestingDepth} level nesting depth limit`)];
    }
    if (seen.has(current.value)) {
      return [escapeUnsafeDiagnosticCharacters(`${current.location}: input must not contain repeated or cyclic object references`)];
    }
    seen.add(current.value);

    if (Array.isArray(current.value)) {
      if (current.value.length > LIMITS.arrayItems) {
        return [escapeUnsafeDiagnosticCharacters(`${current.location}: exceeds ${LIMITS.arrayItems} item array limit`)];
      }
      for (let index = current.value.length - 1; index >= 0; index--) {
        const child = current.value[index];
        if (child !== null && typeof child === "object") {
          stack.push({ value: child, location: `${current.location}[${index}]`, depth: current.depth + 1 });
        } else {
          visited++;
          if (visited > LIMITS.preflightValues) {
            return [escapeUnsafeDiagnosticCharacters(`${location}: exceeds ${LIMITS.preflightValues} total value limit`)];
          }
        }
      }
    } else {
      const keys = Object.keys(current.value);
      if (keys.length > LIMITS.objectFields) {
        return [escapeUnsafeDiagnosticCharacters(`${current.location}: exceeds ${LIMITS.objectFields} field object limit`)];
      }
      for (let index = keys.length - 1; index >= 0; index--) {
        const key = keys[index];
        const child = current.value[key];
        if (child !== null && typeof child === "object") {
          stack.push({ value: child, location: propertyPath(current.location, key), depth: current.depth + 1 });
        } else {
          visited++;
          if (visited > LIMITS.preflightValues) {
            return [escapeUnsafeDiagnosticCharacters(`${location}: exceeds ${LIMITS.preflightValues} total value limit`)];
          }
        }
      }
    }
  }

  return [];
}

function collectSchemaErrors(schema, location = "schema") {
  const errors = createErrorList();

  function check(node, p) {
    if (node === null || typeof node !== "object" || Array.isArray(node)) {
      errors.push(`${p}: schema must be an object`);
      return;
    }

    for (const key of Object.keys(node)) {
      if (!SUPPORTED_KEYWORDS.has(key)) errors.push(`${p}: unsupported schema keyword ${safeQuote(key)}`);
    }

    if (hasOwn(node, "$comment") && typeof node.$comment !== "string") {
      errors.push(`${p}.$comment: expected string`);
    }
    if (hasOwn(node, "$schema") && typeof node.$schema !== "string") {
      errors.push(`${p}.$schema: expected string`);
    }
    if (hasOwn(node, "description") && typeof node.description !== "string") {
      errors.push(`${p}.description: expected string`);
    }
    if (hasOwn(node, "type") && (!SUPPORTED_TYPES.has(node.type))) {
      errors.push(`${p}.type: unsupported type ${safeQuote(node.type)}`);
    }
    if (hasOwn(node, "properties")) {
      if (node.properties === null || typeof node.properties !== "object" || Array.isArray(node.properties)) {
        errors.push(`${p}.properties: expected object`);
      } else {
        for (const key of Object.keys(node.properties)) check(node.properties[key], propertyPath(`${p}.properties`, key));
      }
    }
    if (hasOwn(node, "required")) {
      if (!Array.isArray(node.required) || node.required.some((key) => typeof key !== "string")) {
        errors.push(`${p}.required: expected an array of strings`);
      } else if (new Set(node.required).size !== node.required.length) {
        errors.push(`${p}.required: entries must be unique`);
      }
    }
    if (hasOwn(node, "additionalProperties") && typeof node.additionalProperties !== "boolean") {
      errors.push(`${p}.additionalProperties: only boolean values are supported`);
    }
    if (hasOwn(node, "enum")) {
      if (!Array.isArray(node.enum) || node.enum.length === 0) {
        errors.push(`${p}.enum: expected a non-empty array`);
      } else {
        const seen = new Set();
        for (const value of node.enum) {
          let key;
          try {
            key = canonicalKey(value).key;
          } catch (error) {
            errors.push(`${p}.enum: ${error.message}`);
            break;
          }
          if (seen.has(key)) {
            errors.push(`${p}.enum: entries must be unique`);
            break;
          }
          seen.add(key);
        }
      }
    }
    if (hasOwn(node, "items")) check(node.items, `${p}.items`);
    for (const keyword of ["minItems", "minLength", "minProperties"]) {
      if (hasOwn(node, keyword) && (!Number.isInteger(node[keyword]) || node[keyword] < 0)) {
        errors.push(`${p}.${keyword}: expected a non-negative integer`);
      }
    }
    for (const keyword of ["minimum", "maximum"]) {
      if (hasOwn(node, keyword) && (typeof node[keyword] !== "number" || !Number.isFinite(node[keyword]))) {
        errors.push(`${p}.${keyword}: expected a finite number`);
      }
    }
    if (hasOwn(node, "pattern")) {
      if (typeof node.pattern !== "string") {
        errors.push(`${p}.pattern: expected string`);
      } else {
        try {
          new RegExp(node.pattern, "u");
        } catch (error) {
          errors.push(`${p}.pattern: invalid regular expression`);
        }
      }
    }
    if (hasOwn(node, "uniqueItems") && typeof node.uniqueItems !== "boolean") {
      errors.push(`${p}.uniqueItems: expected boolean`);
    }
    if (hasOwn(node, "visibleContent")) {
      if (typeof node.visibleContent !== "boolean") {
        errors.push(`${p}.visibleContent: expected boolean`);
      } else if (node.visibleContent === true && node.type !== "string") {
        errors.push(`${p}.visibleContent: requires type "string"`);
      }
    }
    if (hasOwn(node, "oneOf")) {
      if (!Array.isArray(node.oneOf) || node.oneOf.length === 0) {
        errors.push(`${p}.oneOf: expected a non-empty array`);
      } else {
        node.oneOf.forEach((branch, index) => check(branch, `${p}.oneOf[${index}]`));
      }
    }
  }

  check(schema, location);
  return errors;
}

function findDiscriminator(schema) {
  if (!hasOwn(schema, "properties") || typeof schema.properties !== "object") return null;
  for (const key of Object.keys(schema.properties)) {
    const subSchema = schema.properties[key];
    if (subSchema && typeof subSchema === "object" && hasOwn(subSchema, "const")) {
      return { key, value: subSchema.const };
    }
  }
  return null;
}

function validate(value, schema, p, errors) {
  if (errors.length >= LIMITS.validationErrors) return;
  if (hasOwn(schema, "oneOf")) {
    const results = schema.oneOf.map((branch) => collectUnchecked(value, branch, p));
    const passingIndexes = results
      .map((branchErrors, index) => branchErrors.length === 0 ? index : -1)
      .filter((index) => index !== -1);

    if (passingIndexes.length !== 1) {
      errors.push(`${p}: must match exactly one schema in oneOf; matched ${passingIndexes.length}`);
      if (passingIndexes.length === 0 && value !== null && typeof value === "object" && !Array.isArray(value)) {
        const matchingDiscriminators = schema.oneOf
          .map((branch, index) => ({ discriminator: findDiscriminator(branch), index }))
          .filter(({ discriminator }) => discriminator && hasOwn(value, discriminator.key) && deepEqual(value[discriminator.key], discriminator.value));
        if (matchingDiscriminators.length === 1) {
          errors.push(...results[matchingDiscriminators[0].index]);
        }
      }
    }
  }

  if (hasOwn(schema, "const") && !deepEqual(value, schema.const)) {
    errors.push(`${p}: must equal ${safeQuote(schema.const)}, got ${safeQuote(value)}`);
  }
  if (hasOwn(schema, "enum") && !schema.enum.some((allowed) => deepEqual(value, allowed))) {
    const allowed = schema.enum.map(safeQuote).join(", ");
    errors.push(`${p}: invalid value ${safeQuote(value)} (expected one of ${allowed})`);
  }

  if (hasOwn(schema, "type") && typeOf(value) !== schema.type && !(schema.type === "integer" && typeOf(value) === "number" && Number.isInteger(value))) {
    errors.push(`${p}: expected ${schema.type}, got ${typeOf(value)}`);
    return;
  }

  if (typeOf(value) === "object") {
    const keys = Object.keys(value);
    if (hasOwn(schema, "minProperties") && keys.length < schema.minProperties) {
      errors.push(`${p}: must have at least ${schema.minProperties} propert${schema.minProperties === 1 ? "y" : "ies"}, got ${keys.length}`);
    }
    for (const req of hasOwn(schema, "required") ? schema.required : []) {
      if (!hasOwn(value, req)) errors.push(`${p}: missing required field ${safeQuote(req)}`);
    }
    for (const key of keys) {
      if (hasOwn(schema, "properties") && hasOwn(schema.properties, key)) {
        validate(value[key], schema.properties[key], propertyPath(p, key), errors);
      } else if (hasOwn(schema, "additionalProperties") && schema.additionalProperties === false) {
        errors.push(`${p}: unexpected field ${safeQuote(key)}`);
      }
    }
  }

  if (Array.isArray(value)) {
    if (hasOwn(schema, "minItems") && value.length < schema.minItems) {
      errors.push(`${p}: must have at least ${schema.minItems} item(s), got ${value.length}`);
    }
    if (hasOwn(schema, "uniqueItems") && schema.uniqueItems === true) {
      const seen = new Set();
      let setBytes = 0;
      for (let i = 0; i < value.length; i++) {
        let canonical;
        try {
          canonical = canonicalKey(value[i]);
        } catch (error) {
          errors.push(`${p}[${i}]: ${error.message}`);
          break;
        }
        if (seen.has(canonical.key)) {
          errors.push(`${p}: items must be unique; duplicate at index ${i}`);
          continue;
        }
        setBytes += canonical.bytes;
        if (setBytes > LIMITS.uniqueSetBytes) {
          errors.push(`${p}: canonical uniqueness set exceeds ${LIMITS.uniqueSetBytes} byte limit`);
          break;
        }
        seen.add(canonical.key);
      }
    }
    if (hasOwn(schema, "items")) {
      value.forEach((item, index) => validate(item, schema.items, `${p}[${index}]`, errors));
    }
  }

  if (typeof value === "string") {
    if (hasOwn(schema, "minLength") && codePointLength(value) < schema.minLength) {
      errors.push(`${p}: must have at least ${schema.minLength} character(s)`);
    }
    if (schema.visibleContent === true) {
      if (!hasValidUnicodeScalarValues(value)) {
        errors.push(`${p}: must contain only valid Unicode scalar values`);
      } else if (!VISIBLE_CONTENT.test(value)) {
        errors.push(`${p}: must contain a visible character`);
      }
    }
    if (hasOwn(schema, "pattern") && !getCachedRegExp(schema.pattern).test(value)) {
      errors.push(`${p}: must match pattern ${JSON.stringify(schema.pattern)}`);
    }
  }

  if (typeof value === "number" && hasOwn(schema, "minimum") && value < schema.minimum) {
    errors.push(`${p}: must be at least ${schema.minimum}, got ${value}`);
  }
  if (typeof value === "number" && hasOwn(schema, "maximum") && value > schema.maximum) {
    errors.push(`${p}: must be at most ${schema.maximum}, got ${value}`);
  }
}

function collectUnchecked(value, schema, p) {
  const errors = createErrorList();
  validate(value, schema, p, errors);
  return errors;
}

function collect(value, schema, p = "$data") {
  const limitErrors = collectDataLimitErrors(value, p);
  if (limitErrors.length > 0) return limitErrors;
  return collectUnchecked(value, schema, p);
}

function collectFindingSemanticErrors(findings) {
  const errors = createErrorList();
  if (!Array.isArray(findings)) return errors;

  const fingerprints = new Map();
  let previousFingerprint = null;
  findings.forEach((finding, index) => {
    if (errors.length >= LIMITS.validationErrors) return;
    if (!finding || typeof finding !== "object" || Array.isArray(finding)) return;
    const base = `$[${index}]`;

    if (hasOwn(finding, "fingerprint") && typeof finding.fingerprint === "string") {
      if (fingerprints.has(finding.fingerprint)) {
        errors.push(`${base}.fingerprint: duplicate of $[${fingerprints.get(finding.fingerprint)}].fingerprint`);
      } else {
        fingerprints.set(finding.fingerprint, index);
      }
      if (previousFingerprint !== null && previousFingerprint > finding.fingerprint) {
        errors.push(`${base}.fingerprint: findings must be sorted lexicographically`);
      }
      previousFingerprint = finding.fingerprint;
    }

    for (const field of ["trace", "evidence"]) {
      if (!hasOwn(finding, field) || !Array.isArray(finding[field])) continue;
      finding[field].forEach((entry, entryIndex) => {
        if (!entry || typeof entry !== "object" || Array.isArray(entry)) return;
        if (hasOwn(entry, "line") && (!Number.isInteger(entry.line) || entry.line < 1)) {
          errors.push(`${base}.${field}[${entryIndex}].line: must be a positive integer`);
        }
        if (hasOwn(entry, "file") && !isSafeRelativeSourcePath(entry.file)) {
          errors.push(`${base}.${field}[${entryIndex}].file: must be a safe repository-relative source path`);
        }
      });
    }
    const remediation = ownProp(finding, "remediation");
    const codeChanges = ownProp(remediation, "code_changes");
    if (Array.isArray(codeChanges)) {
      const seenFiles = new Set();
      codeChanges.forEach((change, changeIndex) => {
        if (!change || typeof change !== "object" || Array.isArray(change)) return;
        const fileName = ownProp(change, "file_name");
        if (hasOwn(change, "file_name") && !isSafeRelativeSourcePath(fileName)) {
          errors.push(`${base}.remediation.code_changes[${changeIndex}].file_name: must be a safe repository-relative source path`);
        }
        if (typeof fileName === "string") {
          if (seenFiles.has(fileName)) {
            errors.push(`${base}.remediation.code_changes[${changeIndex}].file_name: duplicate file ${safeQuote(fileName)}`);
          } else {
            seenFiles.add(fileName);
          }
        }
      });
    }

    const trace = ownProp(finding, "trace");
    if (Array.isArray(trace) && trace.length === 1) {
      const kind = ownProp(trace[0], "kind");
      if (kind !== "entrypoint" && kind !== "sink") {
        errors.push(`${base}.trace[0].kind: a one-line trace must be "entrypoint" or "sink"`);
      }
    } else if (Array.isArray(trace) && trace.length > 1) {
      const last = trace.length - 1;
      const firstKind = ownProp(trace[0], "kind");
      const lastKind = ownProp(trace[last], "kind");
      if (trace[0] && firstKind !== "entrypoint") {
        errors.push(`${base}.trace[0].kind: must be "entrypoint", got ${safeQuote(firstKind)}`);
      }
      if (trace[last] && lastKind !== "sink") {
        errors.push(`${base}.trace[${last}].kind: must be "sink", got ${safeQuote(lastKind)}`);
      }
      for (let traceIndex = 1; traceIndex < last; traceIndex++) {
        const midKind = ownProp(trace[traceIndex], "kind");
        if (trace[traceIndex] && midKind !== "propagation") {
          errors.push(`${base}.trace[${traceIndex}].kind: must be "propagation", got ${safeQuote(midKind)}`);
        }
      }
    }

    const verdict = ownProp(finding, "verdict");
    if (verdict === "confirmed") {
      for (const forbidden of ["claimed_root_cause", "blockers", "validation_plan", "reason"]) {
        if (hasOwn(finding, forbidden)) errors.push(`${base}: confirmed finding must not contain ${safeQuote(forbidden)}`);
      }
      const execution = ownProp(finding, "execution");
      const observedResult = ownProp(execution, "observed_result");
      if (!execution || typeof execution !== "object" || typeof observedResult !== "string" || !hasVisibleProse(observedResult)) {
        errors.push(`${base}: confirmed finding requires a visible execution observed_result`);
      }
      const strategy = ownProp(remediation, "strategy");
      if (!remediation || typeof remediation !== "object" || typeof strategy !== "string" || !hasVisibleProse(strategy)) {
        errors.push(`${base}: confirmed finding requires visible remediation`);
      }
      const severity = ownProp(finding, "severity");
      const overall = ownProp(severity, "overall_severity");
      const impactObj = ownProp(severity, "impact");
      const impact = ownProp(impactObj, "score");
      if (SEVERITY_RANK.has(overall) && SEVERITY_RANK.has(impact) && SEVERITY_RANK.get(overall) > SEVERITY_RANK.get(impact)) {
        errors.push(`${base}.severity.overall_severity: cannot exceed demonstrated impact ${safeQuote(impact)}`);
      }
    } else if (verdict === "needs_validation") {
      if (hasOwn(finding, "severity")) errors.push(`${base}: needs_validation finding must not contain "severity"`);
      for (const forbidden of ["execution", "remediation", "reason", "root_cause"]) {
        if (hasOwn(finding, forbidden)) errors.push(`${base}: needs_validation finding must not contain ${safeQuote(forbidden)}`);
      }
      const plan = ownProp(finding, "validation_plan");
      const localPlan = ownProp(plan, "local");
      const deploymentPlan = ownProp(plan, "deployment");
      const hasLocalPlan = typeof localPlan === "string" && hasVisibleProse(localPlan);
      const hasDeploymentPlan = typeof deploymentPlan === "string" && hasVisibleProse(deploymentPlan);
      if (!hasLocalPlan && !hasDeploymentPlan) {
        errors.push(`${base}.validation_plan: requires at least one visible local or deployment plan`);
      }
    } else if (verdict === "rejected") {
      for (const forbidden of ["severity", "execution", "remediation", "blockers", "validation_plan", "root_cause"]) {
        if (hasOwn(finding, forbidden)) errors.push(`${base}: rejected finding must not contain ${safeQuote(forbidden)}`);
      }
    }
  });

  return errors;
}

function validateDocument(findings, schema) {
  const schemaErrors = collectSchemaErrors(schema);
  if (schemaErrors.length > 0) return schemaErrors;
  const limitErrors = collectDataLimitErrors(findings, "$");
  if (limitErrors.length > 0) return limitErrors;
  const errors = collectUnchecked(findings, schema, "$");
  if (errors.length < LIMITS.validationErrors) {
    errors.push(...collectFindingSemanticErrors(findings));
  }
  return errors;
}

function loadSchema(schemaPath) {
  const schema = JSON.parse(readFileWithinLimit(schemaPath, { checkParentSymlinks: false }));
  const errors = collectSchemaErrors(schema);
  if (errors.length > 0) throw new Error(`unsupported or invalid report schema:\n${errors.join("\n")}`);
  return schema;
}

function enforceJsonTextLimits(contents) {
  sharedPreflightJsonText(contents, {
    topLevelMax: LIMITS.arrayItems,
    arrayItems: LIMITS.arrayItems,
    objectFields: LIMITS.objectFields,
    preflightValues: LIMITS.preflightValues,
    nestingDepth: LIMITS.nestingDepth,
  });
}

function crossCheckWithLedger(findings, ledger) {
  const errors = createErrorList();
  const unitById = new Map();
  const allFingerprints = new Set();
  const requiredCandidateFingerprints = new Set();

  for (const unit of ledger) {
    if (!unit || typeof unit !== "object" || Array.isArray(unit)) continue;
    if (typeof unit.coverage_id === "string") unitById.set(unit.coverage_id, unit);
    if (Array.isArray(unit.result_fingerprints)) {
      for (const fp of unit.result_fingerprints) {
        if (typeof fp !== "string") continue;
        allFingerprints.add(fp);
        if (unit.status === "candidate" && (!Array.isArray(unit.unresolved) || unit.unresolved.length === 0)) {
          requiredCandidateFingerprints.add(fp);
        }
      }
    }
    if (Array.isArray(unit.attempts)) {
      for (const attempt of unit.attempts) {
        if (!attempt || typeof attempt !== "object" || !Array.isArray(attempt.result_fingerprints)) continue;
        for (const fp of attempt.result_fingerprints) {
          if (typeof fp === "string") allFingerprints.add(fp);
        }
      }
    }
  }

  const findingFingerprints = new Set();
  findings.forEach((finding, index) => {
    if (!finding || typeof finding !== "object" || Array.isArray(finding)) return;
    const fp = ownProp(finding, "fingerprint");
    if (typeof fp === "string") {
      findingFingerprints.add(fp);
      if (!allFingerprints.has(fp)) {
        errors.push(`$[${index}].fingerprint: ${safeQuote(fp)} is missing from coverage ledger`);
      }
    }
    const coverageId = ownProp(finding, "coverage_id");
    if (typeof coverageId === "string") {
      const unit = unitById.get(coverageId);
      if (!unit) {
        errors.push(`$[${index}].coverage_id: ${safeQuote(coverageId)} does not exist in coverage ledger`);
      } else if (typeof fp === "string") {
        const unitFps = new Set(Array.isArray(unit.result_fingerprints) ? unit.result_fingerprints : []);
        if (Array.isArray(unit.attempts)) {
          for (const attempt of unit.attempts) {
            if (attempt && Array.isArray(attempt.result_fingerprints)) {
              for (const afp of attempt.result_fingerprints) unitFps.add(afp);
            }
          }
        }
        if (!unitFps.has(fp)) {
          errors.push(`$[${index}].coverage_id: unit ${safeQuote(coverageId)} does not reference fingerprint ${safeQuote(fp)}`);
        }
      }
    }
  });

  for (const fp of requiredCandidateFingerprints) {
    if (!findingFingerprints.has(fp)) {
      errors.push(`$: ledger candidate fingerprint ${safeQuote(fp)} is missing from findings.json`);
    }
  }
  return errors;
}

function parseCliArgs(args) {
  if (args.length === 1 && !args[0].startsWith("-")) {
    return { file: args[0], ledgerPath: null };
  }
  if (args.length === 3 && !args[0].startsWith("-") && args[1] === "--ledger" && args[2].length > 0) {
    return { file: args[0], ledgerPath: args[2] };
  }
  return null;
}

function run(args) {
  const parsed = parseCliArgs(args);
  if (!parsed) {
    console.error("Usage: node validate-findings.cjs <path-to-findings.json> [--ledger <path-to-coverage-ledger.json>]");
    return 1;
  }
  const { file, ledgerPath } = parsed;

  let schema;
  try {
    schema = loadSchema(path.join(__dirname, "report-schema.json"));
  } catch (error) {
    console.error("Failed to load report-schema.json:", error.message);
    return 1;
  }

  let contents;
  try {
    contents = readFileWithinLimit(file);
  } catch (error) {
    const reason = error instanceof SafeInputError ? error.message : "input could not be opened or read safely";
    console.error(`Failed to read findings JSON: ${reason}`);
    return 1;
  }

  try {
    enforceJsonTextLimits(contents);
  } catch (error) {
    const reason = error instanceof JsonStructureError ? error.message : "invalid JSON structure";
    console.error(`Failed to parse findings JSON: ${reason}`);
    return 1;
  }

  let findings;
  try {
    findings = JSON.parse(contents);
  } catch {
    console.error("Failed to parse findings JSON: invalid JSON syntax");
    return 1;
  }

  let errors;
  try {
    errors = validateDocument(findings, schema);
  } catch (error) {
    const kind = error && error.name ? escapeUnsafeDiagnosticCharacters(error.name) : "Error";
    console.error(`Failed to validate findings JSON: unexpected validation error (${kind})`);
    return 1;
  }

  if (errors.length === 0 && ledgerPath !== null) {
    const ledgerValidator = require("./validate-coverage-ledger.cjs");
    let ledgerContents;
    try {
      ledgerContents = ledgerValidator.readFileWithinLimit(ledgerPath);
    } catch (error) {
      const reason = error instanceof SafeInputError ? error.message : "input could not be opened or read safely";
      console.error(`Failed to read coverage ledger: ${reason}`);
      return 1;
    }
    try {
      ledgerValidator.preflightJsonText(ledgerContents);
    } catch (error) {
      const reason = error instanceof JsonStructureError ? error.message : "invalid JSON structure";
      console.error(`Failed to parse coverage ledger: ${reason}`);
      return 1;
    }
    let ledger;
    try {
      ledger = JSON.parse(ledgerContents);
    } catch {
      console.error("Failed to parse coverage ledger: invalid JSON syntax");
      return 1;
    }
    const ledgerErrors = ledgerValidator.validateDocument(ledger);
    if (ledgerErrors.length > 0) {
      for (const message of ledgerErrors) console.error("ERROR:", escapeUnsafeDiagnosticCharacters(`ledger:${message}`));
      const cap = ledgerErrors.length === ledgerValidator.LIMITS.validationErrors ? `; output capped at ${ledgerValidator.LIMITS.validationErrors}` : "";
      console.error(`FAIL: ${ledgerErrors.length} ledger validation error(s)${cap}`);
      return 1;
    }
    errors.push(...crossCheckWithLedger(findings, ledger));
  }

  for (const message of errors) console.error("ERROR:", escapeUnsafeDiagnosticCharacters(message));
  if (errors.length > 0) {
    const cap = errors.length === LIMITS.validationErrors ? `; output capped at ${LIMITS.validationErrors}` : "";
    console.error(`FAIL: ${errors.length} validation error(s)${cap}`);
    return 1;
  }
  console.log(`PASS: ${findings.length} findings valid`);
  return 0;
}

module.exports = {
  LIMITS,
  PATH_FORBIDDEN_CHARACTER,
  UNSAFE_DIAGNOSTIC_CHARACTER,
  VISIBLE_CONTENT,
  WINDOWS_RESERVED_COMPONENT,
  collect,
  collectFindingSemanticErrors,
  collectSchemaErrors,
  crossCheckWithLedger,
  hasVisibleProse,
  isSafeRelativeSourcePath,
  validateDocument,
};

if (require.main === module) process.exit(run(process.argv.slice(2)));
