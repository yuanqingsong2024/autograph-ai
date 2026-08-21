import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, join, posix, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const scriptDir = dirname(fileURLToPath(import.meta.url));
const frontendRoot = resolve(scriptDir, "..");
const stylesRoot = join(frontendRoot, "src", "styles");
const contractPath = join(stylesRoot, "theme-contract.css");
const designSystemIndexPath = join(stylesRoot, "design-system", "index.css");

const semanticVariables = [
  "--surface-page",
  "--surface-card",
  "--surface-elevated",
  "--text-primary",
  "--text-secondary",
  "--text-tertiary",
  "--border-default",
  "--border-subtle",
  "--action-primary",
  "--status-success",
  "--status-warning",
  "--status-danger",
  "--shadow-card",
  "--glass-background",
];

// The compatibility API is derived from every var(--theme-*) consumer below.
// These files intentionally remain outside the runtime graph and are reported
// as legacy rather than being allowed to satisfy an active declaration check.
const sourceRoot = join(frontendRoot, "src");
const legacyThemeSourcePaths = new Set([
  "styles/themes/theme-base.css",
  "styles/themes/light.css",
]);
const explicitlyInactiveThemeSourcePaths = new Set([
  ...legacyThemeSourcePaths,
  "styles/tokens/shadows.css",
]);
const sourceExtensions = new Set([".css", ".scss", ".less", ".vue"]);

function maskComments(source) {
  let output = "";
  let index = 0;
  let quote = null;

  while (index < source.length) {
    const character = source[index];

    if (quote) {
      output += character;
      if (character === "\\") {
        if (index + 1 < source.length) output += source[index + 1];
        index += Math.min(2, source.length - index);
      } else {
        if (character === quote) quote = null;
        index += 1;
      }
      continue;
    }

    if (character === '"' || character === "'") {
      quote = character;
      output += character;
      index += 1;
      continue;
    }

    if (source.startsWith("/*", index)) {
      const end = source.indexOf("*/", index + 2);
      const endExclusive = end === -1 ? source.length : end + 2;
      output += " ".repeat(endExclusive - index);
      index = endExclusive;
      continue;
    }

    output += character;
    index += 1;
  }

  return output;
}

function maskCommentsAndStrings(source) {
  const withoutComments = maskComments(source);
  let output = "";
  let index = 0;

  while (index < withoutComments.length) {
    const quote = withoutComments[index];
    if (quote !== '"' && quote !== "'") {
      output += withoutComments[index];
      index += 1;
      continue;
    }

    const start = index;
    index += 1;
    while (index < withoutComments.length) {
      if (withoutComments[index] === "\\") {
        index += Math.min(2, withoutComments.length - index);
        continue;
      }
      const closed = withoutComments[index] === quote;
      index += 1;
      if (closed) break;
    }
    output += " ".repeat(index - start);
  }

  return output;
}

function findMatchingBrace(source, openingIndex) {
  const masked = maskComments(source);
  let depth = 1;
  let quote = null;

  for (let index = openingIndex + 1; index < masked.length; index += 1) {
    const character = masked[index];
    if (quote) {
      if (character === "\\") {
        index += 1;
      } else if (character === quote) {
        quote = null;
      }
      continue;
    }
    if (character === '"' || character === "'") {
      quote = character;
    } else if (character === "{") {
      depth += 1;
    } else if (character === "}") {
      depth -= 1;
      if (depth === 0) return index;
    }
  }

  return -1;
}

function parseRuleList(source) {
  const masked = maskComments(source);
  const rules = [];
  let preludeStart = 0;
  let parenthesisDepth = 0;
  let quote = null;

  for (let index = 0; index < masked.length; index += 1) {
    const character = masked[index];

    if (quote) {
      if (character === "\\") {
        index += 1;
      } else if (character === quote) {
        quote = null;
      }
      continue;
    }
    if (character === '"' || character === "'") {
      quote = character;
      continue;
    }
    if (character === "(") {
      parenthesisDepth += 1;
      continue;
    }
    if (character === ")") {
      parenthesisDepth = Math.max(0, parenthesisDepth - 1);
      continue;
    }
    if (parenthesisDepth !== 0) continue;

    if (character === ";") {
      preludeStart = index + 1;
      continue;
    }
    if (character !== "{") continue;

    const closingIndex = findMatchingBrace(source, index);
    if (closingIndex === -1) break;

    const selector = masked.slice(preludeStart, index).trim();
    const content = source.slice(index + 1, closingIndex);
    rules.push({
      selector,
      declarations: parseDeclarations(content),
      children: parseRuleList(content),
    });

    index = closingIndex;
    preludeStart = closingIndex + 1;
  }

  return rules;
}

function splitDeclarationSegments(source) {
  const masked = maskComments(source);
  const segments = [];
  let start = 0;
  let parenthesisDepth = 0;
  let bracketDepth = 0;
  let braceDepth = 0;
  let quote = null;

  for (let index = 0; index < masked.length; index += 1) {
    const character = masked[index];
    if (quote) {
      if (character === "\\") index += 1;
      else if (character === quote) quote = null;
      continue;
    }
    if (character === '"' || character === "'") {
      quote = character;
      continue;
    }
    if (character === "(") parenthesisDepth += 1;
    else if (character === ")") parenthesisDepth = Math.max(0, parenthesisDepth - 1);
    else if (character === "[") bracketDepth += 1;
    else if (character === "]") bracketDepth = Math.max(0, bracketDepth - 1);
    else if (character === "{") braceDepth += 1;
    else if (character === "}") braceDepth = Math.max(0, braceDepth - 1);
    else if (
      character === ";" &&
      parenthesisDepth === 0 &&
      bracketDepth === 0 &&
      braceDepth === 0
    ) {
      segments.push(source.slice(start, index));
      start = index + 1;
    }
  }

  segments.push(source.slice(start));
  return segments;
}

function findTopLevelColon(source) {
  const masked = maskComments(source);
  let parenthesisDepth = 0;
  let bracketDepth = 0;
  let quote = null;

  for (let index = 0; index < masked.length; index += 1) {
    const character = masked[index];
    if (quote) {
      if (character === "\\") index += 1;
      else if (character === quote) quote = null;
      continue;
    }
    if (character === '"' || character === "'") {
      quote = character;
      continue;
    }
    if (character === "(") parenthesisDepth += 1;
    else if (character === ")") parenthesisDepth = Math.max(0, parenthesisDepth - 1);
    else if (character === "[") bracketDepth += 1;
    else if (character === "]") bracketDepth = Math.max(0, bracketDepth - 1);
    else if (character === ":" && parenthesisDepth === 0 && bracketDepth === 0) {
      return index;
    }
  }

  return -1;
}

function parseDeclarations(source) {
  const declarations = [];
  for (const segment of splitDeclarationSegments(source)) {
    const colonIndex = findTopLevelColon(segment);
    if (colonIndex === -1) continue;

    const property = maskComments(segment.slice(0, colonIndex)).trim();
    if (!property.startsWith("--")) continue;

    // Preserve an empty value so required-variable checks cannot be bypassed
    // with `--required: ;`.
    const value = maskComments(segment.slice(colonIndex + 1)).trim();
    declarations.push({ property, value });
  }
  return declarations;
}

function collectDeclarations(rules, target = new Map()) {
  for (const rule of rules) {
    for (const declaration of rule.declarations) {
      const values = target.get(declaration.property) ?? [];
      values.push(declaration.value);
      target.set(declaration.property, values);
    }
    collectDeclarations(rule.children, target);
  }
  return target;
}

function extractVarRefs(value) {
  const masked = maskCommentsAndStrings(value);
  const references = new Set();
  const pattern = /\bvar\s*\(\s*(--[\w-]+)/gi;
  let match;
  while ((match = pattern.exec(masked)) !== null) {
    references.add(match[1]);
  }
  return references;
}

function selectorMatchesRoot(selector) {
  return /(^|[\s,])?:root(?![-\w])/.test(selector);
}

function selectorMatchesDark(selector) {
  return /(?:html|body)\.dark\b/.test(selector) ||
    /\[data-theme\s*=\s*["']?dark["']?\]/i.test(selector);
}

function lastDeclarationMap(rules, predicate) {
  const result = new Map();
  for (const rule of rules) {
    if (!predicate(rule.selector)) continue;
    for (const declaration of rule.declarations) {
      result.set(declaration.property, declaration.value);
    }
  }
  return result;
}

function normalizeImportTarget(url, importingFile) {
  const cleanUrl = url.trim().replace(/^['"]|['"]$/g, "").split(/[?#]/, 1)[0];
  if (/^(?:[a-z][a-z\d+.-]*:)?\/\//i.test(cleanUrl)) return cleanUrl;
  return resolve(dirname(importingFile), cleanUrl);
}

function normalizedFilePath(filePath) {
  return posix.normalize(filePath.replace(/\\/g, "/"));
}

function parseImports(source, filePath) {
  const imports = [];
  const masked = maskComments(source);
  let index = 0;
  let quote = null;
  let parenthesisDepth = 0;

  while (index < source.length) {
    const character = masked[index];

    if (quote) {
      if (character === "\\") index += 2;
      else {
        if (character === quote) quote = null;
        index += 1;
      }
      continue;
    }
    if (character === '"' || character === "'") {
      quote = character;
      index += 1;
      continue;
    }
    if (character === "(") {
      parenthesisDepth += 1;
      index += 1;
      continue;
    }
    if (masked[index] === ")") {
      parenthesisDepth = Math.max(0, parenthesisDepth - 1);
      index += 1;
      continue;
    }
    if (parenthesisDepth !== 0) {
      index += 1;
      continue;
    }

    const importMatch = masked.slice(index).match(/^@import\b/i);
    if (!importMatch) {
      index += 1;
      continue;
    }

    const start = index;
    index += importMatch[0].length;
    while (/\s/.test(masked[index] ?? "")) index += 1;

    let url = "";
    if (/^url\s*\(/i.test(masked.slice(index))) {
      index += masked.slice(index).match(/^url\s*\(/i)[0].length;
      while (/\s/.test(masked[index] ?? "")) index += 1;
      const urlStart = index;
      if (source[index] === '"' || source[index] === "'") {
        const urlQuote = source[index++];
        const valueStart = index;
        while (index < source.length) {
          if (source[index] === "\\") {
            index += 2;
          } else if (source[index] === urlQuote) {
            break;
          } else {
            index += 1;
          }
        }
        url = source.slice(valueStart, index);
        if (source[index] === urlQuote) index += 1;
      } else {
        while (index < source.length && source[index] !== ")") index += 1;
        url = source.slice(urlStart, index).trim();
      }
      while (index < source.length && source[index] !== ")") index += 1;
      if (source[index] === ")") index += 1;
    } else if (source[index] === '"' || source[index] === "'") {
      const urlQuote = source[index++];
      const valueStart = index;
      while (index < source.length) {
        if (source[index] === "\\") index += 2;
        else if (source[index] === urlQuote) break;
        else index += 1;
      }
      url = source.slice(valueStart, index);
      if (source[index] === urlQuote) index += 1;
    } else {
      // Invalid/unsupported @import form. Skip to its semicolon and continue
      // scanning so a later valid import is still reported.
      while (index < source.length && source[index] !== ";") index += 1;
      if (source[index] === ";") index += 1;
      continue;
    }

    let statementParenthesisDepth = 0;
    let statementQuote = null;
    while (index < source.length) {
      const current = source[index];
      if (statementQuote) {
        if (current === "\\") index += 2;
        else {
          if (current === statementQuote) statementQuote = null;
          index += 1;
        }
        continue;
      }
      if (current === '"' || current === "'") {
        statementQuote = current;
        index += 1;
      } else if (current === "(") {
        statementParenthesisDepth += 1;
        index += 1;
      } else if (current === ")") {
        statementParenthesisDepth = Math.max(0, statementParenthesisDepth - 1);
        index += 1;
      } else if (current === ";" && statementParenthesisDepth === 0) {
        index += 1;
        break;
      } else {
        index += 1;
      }
    }

    imports.push({
      filePath,
      start,
      end: index,
      raw: source.slice(start, index),
      url,
      resolved: normalizeImportTarget(url, filePath),
    });
  }

  return imports;
}

function collectCssFiles(directory) {
  const files = [];
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const filePath = join(directory, entry.name);
    if (entry.isDirectory()) files.push(...collectCssFiles(filePath));
    else if (entry.name.endsWith(".css")) files.push(filePath);
  }
  return files;
}

function collectSourceFiles(directory, target = []) {
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const filePath = join(directory, entry.name);
    if (entry.isDirectory()) {
      collectSourceFiles(filePath, target);
    } else if (sourceExtensions.has(posix.extname(entry.name))) {
      target.push(filePath);
    }
  }
  return target;
}

function sourceRelativePath(filePath) {
  return posix.relative(normalizedFilePath(sourceRoot), normalizedFilePath(filePath));
}

function resolveLocalFileImport(url, importingFile) {
  const resolved = normalizeImportTarget(url, importingFile);
  if (typeof resolved !== "string" || !resolved.startsWith("/")) return null;
  return existsSync(resolved) ? resolved : null;
}

function collectReachableCssFiles(entryFiles, importGraph) {
  const reachable = new Set();
  function visit(filePath) {
    if (reachable.has(filePath)) return;
    reachable.add(filePath);
    for (const dependency of importGraph.get(filePath) ?? []) visit(dependency);
  }
  for (const entryFile of entryFiles) {
    if (importGraph.has(entryFile)) visit(entryFile);
  }
  return reachable;
}

function extractStaticCssImports(source, importingFile) {
  const imports = [];
  const pattern = /import\s+["']([^"']+\.css(?:[?#][^"']*)?)["']\s*;?/gi;
  for (const match of source.matchAll(pattern)) {
    const target = resolveLocalFileImport(match[1].split(/[?#]/, 1)[0], importingFile);
    if (target) imports.push(target);
  }
  return imports;
}

function extractStyleBlocks(filePath, source) {
  if (posix.extname(filePath) !== ".vue") return [source];
  return [...source.matchAll(/<style\b[^>]*>([\s\S]*?)<\/style>/gi)].map(
    (match) => match[1],
  );
}

function collectMatchingDeclarations(rules, predicate, target = new Map()) {
  for (const rule of rules) {
    if (predicate(rule.selector)) {
      for (const declaration of rule.declarations) {
        target.set(declaration.property, declaration.value);
      }
    }
    collectMatchingDeclarations(rule.children, predicate, target);
  }
  return target;
}

function collectDeclarationsByFile(filePaths) {
  const declarations = new Map();
  const rootDeclarations = new Map();
  const darkDeclarations = new Map();
  const darkDeclarationSelectors = new Map();
  const declarationFiles = new Map();

  function collectDarkDeclarations(rules) {
    for (const rule of rules) {
      if (selectorMatchesDark(rule.selector)) {
        for (const declaration of rule.declarations) {
          darkDeclarations.set(declaration.property, declaration.value);
          const selectors = darkDeclarationSelectors.get(declaration.property) ?? {
            html: false,
            body: false,
            dataTheme: false,
          };
          selectors.html ||= /html\.dark\b/.test(rule.selector);
          selectors.body ||= /body\.dark\b/.test(rule.selector);
          selectors.dataTheme ||= /\[data-theme\s*=\s*["']?dark["']?\]/i.test(
            rule.selector,
          );
          darkDeclarationSelectors.set(declaration.property, selectors);
        }
      }
      collectDarkDeclarations(rule.children);
    }
  }

  for (const filePath of filePaths) {
    const source = readFileSync(filePath, "utf8");
    for (const styleSource of extractStyleBlocks(filePath, source)) {
      const rules = parseRuleList(styleSource);
      const fileDeclarations = collectDeclarations(rules);
      for (const [name, values] of fileDeclarations) {
        const allValues = declarations.get(name) ?? [];
        allValues.push(...values);
        declarations.set(name, allValues);
        const files = declarationFiles.get(name) ?? new Set();
        files.add(filePath);
        declarationFiles.set(name, files);
      }
      for (const [name, value] of lastDeclarationMap(rules, selectorMatchesRoot)) {
        rootDeclarations.set(name, value);
      }
      collectDarkDeclarations(rules);
    }
  }

  return {
    declarations,
    rootDeclarations,
    darkDeclarations,
    darkDeclarationSelectors,
    declarationFiles,
  };
}

function findCycle(graph) {
  const colors = new Map();
  const path = [];

  for (const node of graph.keys()) colors.set(node, 0);

  function visit(node) {
    colors.set(node, 1);
    path.push(node);
    for (const dependency of graph.get(node) ?? []) {
      if (colors.get(dependency) === 1) {
        const start = path.indexOf(dependency);
        return path.slice(start).concat(dependency);
      }
      if (colors.get(dependency) === 0) {
        const cycle = visit(dependency);
        if (cycle) return cycle;
      }
    }
    path.pop();
    colors.set(node, 2);
    return null;
  }

  for (const node of graph.keys()) {
    if (colors.get(node) === 0) {
      const cycle = visit(node);
      if (cycle) return cycle;
    }
  }
  return null;
}

// Always-run adversarial fixtures: the contract parser must ignore comments,
// preserve empty declaration values, detect var() cycles, and recognize every
// @import form (plain string, url(), layer(), media/supports conditions).
function runThemeContractFixtures() {
  const fixtureFailures = [];

  const fixtureSource = [
    '@import "form-plain.css";',
    "@import 'form-plain-single.css';",
    '@import url("form-url.css");',
    "@import url(css/form-url-unquoted.css);",
    '@import "form-layer.css" layer(base);',
    '@import url("form-layer-nested.css") layer(foo.bar) (min-width: 600px);',
    '@import "form-media.css" screen and (min-width: 100px);',
    '@import url("form-media-complex.css") not screen, print;',
    '@import "form-supports.css" supports(display: grid) layer(base);',
    "/* @import \"form-commented.css\"; */",
  ].join("\n");
  const fixtureImports = parseImports(fixtureSource, join("/__fixture__", "index.css"));
  const fixtureUrls = fixtureImports.map((entry) => entry.url);
  for (const expected of [
    "form-plain.css",
    "form-plain-single.css",
    "form-url.css",
    "css/form-url-unquoted.css",
    "form-layer.css",
    "form-layer-nested.css",
    "form-media.css",
    "form-media-complex.css",
    "form-supports.css",
  ]) {
    if (!fixtureUrls.includes(expected)) {
      fixtureFailures.push(`@import fixture did not capture target ${expected}`);
    }
  }
  if (fixtureImports.length !== 9) {
    fixtureFailures.push(`@import fixture expected 9 targets, found ${fixtureImports.length}`);
  }
  if (fixtureUrls.includes("form-commented.css")) {
    fixtureFailures.push("@import statement inside a comment must be ignored");
  }
  const urlFormImport = fixtureImports.find((item) => item.url === "form-url.css");
  if (!urlFormImport || urlFormImport.resolved !== resolve("/__fixture__", "form-url.css")) {
    fixtureFailures.push("@import url() form was not normalized to an absolute path");
  }

  const declarationsFromComments = parseDeclarations(
    " /* --fake: var(--missing); */ --real: 1; ",
  );
  if (declarationsFromComments.length !== 1 || declarationsFromComments[0].property !== "--real") {
    fixtureFailures.push("comments must not be parsed as declarations");
  }

  const emptyDeclarations = parseDeclarations(" --required: ; ");
  if (
    emptyDeclarations.length !== 1 ||
    emptyDeclarations[0].property !== "--required" ||
    emptyDeclarations[0].value !== ""
  ) {
    fixtureFailures.push("empty declaration value must be preserved for the required-value check");
  }

  const commentOnlyDeclaration = parseDeclarations(" --required: /* nothing */ ; ");
  if (commentOnlyDeclaration[0]?.value !== "") {
    fixtureFailures.push("comment-only declaration value must be reported as empty");
  }

  for (const graph of [
    new Map([["--a", ["--a"]]]),
    new Map([
      ["--a", ["--b"]],
      ["--b", ["--a"]],
    ]),
    new Map([
      ["--a", ["--b"]],
      ["--b", ["--c"]],
      ["--c", ["--a"]],
    ]),
  ]) {
    if (findCycle(graph) === null) {
      fixtureFailures.push(`circular var() dependency not detected: ${[...graph.keys()].join(",")}`);
    }
  }
  const acyclicGraph = new Map([
    ["--a", ["--b"]],
    ["--b", ["--c"]],
  ]);
  if (findCycle(acyclicGraph) !== null) {
    fixtureFailures.push("acyclic var() graph must not be reported as circular");
  }

  return fixtureFailures;
}

const errors = [];
const fail = (message) => errors.push(message);

const contractSource = readFileSync(contractPath, "utf8");
const contractRules = parseRuleList(contractSource);
const rootValues = lastDeclarationMap(contractRules, selectorMatchesRoot);
const darkValues = lastDeclarationMap(contractRules, selectorMatchesDark);
const effectiveContractValues = new Map(rootValues);
for (const [name, value] of darkValues) effectiveContractValues.set(name, value);

function requireNonEmpty(values, name, scope) {
  if (!values.has(name)) {
    fail(`missing ${name} declaration in ${scope}`);
    return;
  }
  if (!values.get(name).trim()) {
    fail(`${name} in ${scope} has empty value`);
  }
}

for (const name of semanticVariables) {
  requireNonEmpty(rootValues, name, ":root");
  requireNonEmpty(darkValues, name, "dark theme block");
}
function buildDependencyGraph(values) {
  const graph = new Map();
  for (const [name, value] of values) {
    graph.set(
      name,
      [...extractVarRefs(value)].filter((reference) => values.has(reference)),
    );
  }
  return graph;
}

for (const [scope, values] of [
  ["light", rootValues],
  ["dark", darkValues],
  ["effective", effectiveContractValues],
]) {
  const cycle = findCycle(buildDependencyGraph(values));
  if (cycle) {
    fail(`circular var() reference detected in ${scope} contract: ${cycle.join(" -> ")}`);
  }
}

const cssFiles = collectCssFiles(stylesRoot);
const cssImportGraph = new Map();
for (const filePath of cssFiles) {
  cssImportGraph.set(
    filePath,
    parseImports(readFileSync(filePath, "utf8"), filePath)
      .map((item) => item.resolved)
      .filter((resolved) => typeof resolved === "string" && existsSync(resolved)),
  );
}

const runtimeEntryPath = join(stylesRoot, "index.css");
const runtimeCssFiles = [...collectReachableCssFiles([runtimeEntryPath], cssImportGraph)];
const runtimeCssFileSet = new Set(runtimeCssFiles);
const sourceFiles = collectSourceFiles(sourceRoot);
const runtimeVueFiles = sourceFiles.filter((filePath) => posix.extname(filePath) === ".vue");
const activeConsumerFiles = [...runtimeCssFiles, ...runtimeVueFiles];
const runtimeDeclarations = collectDeclarationsByFile(activeConsumerFiles);
const activeRootDeclarations = runtimeDeclarations.rootDeclarations;
const activeDarkDeclarations = runtimeDeclarations.darkDeclarations;

const relativeStylesPath = (filePath) => posix.relative(stylesRoot, filePath);
const expectedActiveSourcePaths = [
  "design-system/colors.css",
  "design-system/shadows.css",
  "tokens/colors.css",
];
for (const relativePath of expectedActiveSourcePaths) {
  const filePath = join(stylesRoot, relativePath);
  if (!runtimeCssFileSet.has(filePath)) {
    fail(`active runtime theme source is not imported: ${relativePath}`);
  }
}
for (const relativePath of explicitlyInactiveThemeSourcePaths) {
  const normalizedRelativePath = relativePath.startsWith("styles/")
    ? relativePath.slice("styles/".length)
    : relativePath;
  const filePath = join(stylesRoot, normalizedRelativePath);
  if (runtimeCssFileSet.has(filePath)) {
    fail(`file marked inactive legacy theme source is unexpectedly in runtime graph: ${relativePath}`);
  }
}

const expectedRuntimeImportEdges = [
  ["index.css", "design-system/index.css"],
  ["index.css", "themes/dark-unified.css"],
  ["design-system/index.css", "design-system/colors.css"],
  ["design-system/index.css", "theme-contract.css"],
  ["design-system/index.css", "design-system/shadows.css"],
  ["themes/dark-unified.css", "tokens/colors.css"],
];
for (const [from, to] of expectedRuntimeImportEdges) {
  const fromPath = join(stylesRoot, from);
  const toPath = join(stylesRoot, to);
  if (!(cssImportGraph.get(fromPath) ?? []).includes(toPath)) {
    fail(`runtime theme import chain is missing ${from} -> ${to}`);
  }
}

const activeDeclarations = runtimeDeclarations.declarations;
for (const [scope, values] of [
  ["light", rootValues],
  ["dark", darkValues],
]) {
  for (const [name, value] of values) {
    for (const reference of extractVarRefs(value)) {
      if (!activeDeclarations.has(reference)) {
        fail(
          `contract variable ${name} in ${scope} theme references ${reference}, which has no active runtime declaration`,
        );
      }
    }
  }
}

const themeReferences = new Map();
const activeDeclarationFiles = runtimeDeclarations.declarationFiles;
for (const filePath of sourceFiles) {
  const relativePath = sourceRelativePath(filePath);
  const source = readFileSync(filePath, "utf8");
  for (const styleSource of extractStyleBlocks(filePath, source)) {
    for (const reference of extractVarRefs(styleSource)) {
      if (!reference.startsWith("--theme-")) continue;
      const files = themeReferences.get(reference) ?? new Set();
      files.add(relativePath);
      themeReferences.set(reference, files);
    }
  }
}

// A declaration in the runtime CSS graph (or a component's own <style> block)
// is allowed to remain a local implementation. References from inactive legacy
// theme files are different: their old declarations do not count as runtime
// sources, so every missing one must be provided by theme-contract.css.
const activeThemeVariableNames = new Set(
  [...activeDeclarationFiles.keys()].filter((name) => name.startsWith("--theme-")),
);
const compatibilityVariables = [...themeReferences.keys()]
  .filter((name) => !activeThemeVariableNames.has(name))
  .sort();

for (const name of compatibilityVariables) {
  requireNonEmpty(rootValues, name, ":root compatibility aliases");
  const legacyFiles = [...(themeReferences.get(name) ?? [])].filter((filePath) =>
    legacyThemeSourcePaths.has(filePath),
  );
  if (legacyFiles.length > 0 && !rootValues.has(name)) {
    fail(
      `${name} is referenced by inactive legacy theme source(s) ${legacyFiles.join(", ")}; add it to theme-contract.css instead of relying on legacy declarations`,
    );
  }
}

for (const [name, files] of activeDeclarationFiles) {
  if (!name.startsWith("--theme-")) continue;
  const values = activeDeclarations.get(name) ?? [];
  if (values.length === 0 || values.every((value) => !value.trim())) {
    fail(`active runtime declaration ${name} in ${[...files].map(relativeStylesPath).join(", ")} is empty`);
  }
}

function hasDarkCoverage(name, visiting = new Set()) {
  if (visiting.has(name)) return false;
  const darkSelectors = runtimeDeclarations.darkDeclarationSelectors.get(name);
  if (darkSelectors?.html && darkSelectors.dataTheme) {
    return true;
  }

  const rootValue = activeRootDeclarations.get(name);
  if (!rootValue) return false;
  const references = [...extractVarRefs(rootValue)].filter((reference) =>
    activeRootDeclarations.has(reference),
  );
  if (references.length === 0) return false;

  const nextVisiting = new Set(visiting);
  nextVisiting.add(name);
  return references.every((reference) => hasDarkCoverage(reference, nextVisiting));
}

const darkSourceReferences = new Set();
for (const value of darkValues.values()) {
  for (const reference of extractVarRefs(value)) {
    if (/^--(?:color|shadow|bg-glass)-/.test(reference)) {
      darkSourceReferences.add(reference);
    }
  }
}
for (const sourceName of darkSourceReferences) {
  if (!activeRootDeclarations.has(sourceName)) {
    fail(`dark contract source ${sourceName} is not declared by the active runtime CSS graph`);
  } else if (!hasDarkCoverage(sourceName)) {
    fail(
      `dark contract source ${sourceName} has no html.dark and [data-theme="dark"] coverage in the active runtime graph`,
    );
  }
}

// theme-contract.css is the only place semantic text/border names may be
// declared. Token and design-system color files must only provide --color-*
// sources.
const reservedSemanticNames = [
  "--text-primary",
  "--text-secondary",
  "--text-tertiary",
  "--border-default",
  "--border-subtle",
];
for (const filePath of [
  join(stylesRoot, "design-system", "colors.css"),
  join(stylesRoot, "tokens", "colors.css"),
]) {
  const declarations = collectDeclarations(parseRuleList(readFileSync(filePath, "utf8")));
  for (const name of reservedSemanticNames) {
    if (declarations.has(name)) {
      fail(`${filePath} must not declare ${name}; theme-contract.css is the only semantic source`);
    }
  }
}

const designIndexSource = readFileSync(designSystemIndexPath, "utf8");
const designImports = parseImports(designIndexSource, designSystemIndexPath);
const expectedContractPath = normalizedFilePath(contractPath);
const expectedColorsPath = normalizedFilePath(join(stylesRoot, "design-system", "colors.css"));
const contractImportsInIndex = designImports.filter(
  (item) => normalizedFilePath(item.resolved) === expectedContractPath,
);
const colorsImportsInIndex = designImports.filter(
  (item) => normalizedFilePath(item.resolved) === expectedColorsPath,
);

if (contractImportsInIndex.length !== 1) {
  fail(
    `design-system/index.css must import theme-contract.css exactly once; found ${contractImportsInIndex.length}`,
  );
}
if (colorsImportsInIndex.length !== 1) {
  fail(
    `design-system/index.css must import colors.css exactly once; found ${colorsImportsInIndex.length}`,
  );
}
if (contractImportsInIndex.length === 1 && colorsImportsInIndex.length === 1) {
  if (contractImportsInIndex[0].start < colorsImportsInIndex[0].start) {
    fail("theme-contract.css import must appear after colors.css import in design-system/index.css");
  }
}

const allContractImports = [];
for (const filePath of cssFiles) {
  for (const item of parseImports(readFileSync(filePath, "utf8"), filePath)) {
    if (normalizedFilePath(item.resolved) === expectedContractPath) {
      allContractImports.push(item);
    }
  }
}
if (allContractImports.length !== 1 || allContractImports[0].filePath !== designSystemIndexPath) {
  const locations = allContractImports.map((item) => item.filePath).join(", ") || "none";
  fail(
    `theme-contract.css must be imported exactly once from design-system/index.css; found ${locations}`,
  );
}

errors.push(...runThemeContractFixtures());

if (errors.length > 0) {
  for (const message of errors) console.error(`FAIL: ${message}`);
  console.error(`\nTheme contract verification FAILED: ${errors.length} error(s)`);
  process.exit(1);
}

console.log(
  `Theme contract verified: ${semanticVariables.length} semantic variables, ${compatibilityVariables.length} compatibility aliases, one import.`,
);
