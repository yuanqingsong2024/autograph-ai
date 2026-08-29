const path = require("path");

function getDevelopmentUrl(env = process.env) {
  return env.VITE_DEV_SERVER_URL || "http://localhost:6655";
}

function isAllowedExternalProtocol(value) {
  try {
    const protocol = new URL(value).protocol;
    return protocol === "https:" || protocol === "http:" || protocol === "mailto:";
  } catch {
    return false;
  }
}

function isInternalNavigation(value) {
  try {
    const url = new URL(value);
    return url.origin === "http://localhost:6655" || url.protocol === "file:";
  } catch {
    return false;
  }
}

function getNavigationUrl(route, isDev, devUrl = getDevelopmentUrl(), dirname = __dirname) {
  return isDev
    ? `${devUrl}${route}`
    : `file://${path.join(dirname, "../dist/index.html")}${route}`;
}

function validateFilePath(filePath) {
  return Boolean(filePath) && typeof filePath === "string";
}

module.exports = { getDevelopmentUrl, isAllowedExternalProtocol, isInternalNavigation, getNavigationUrl, validateFilePath };
