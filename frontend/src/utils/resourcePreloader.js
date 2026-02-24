/**
 * Resource Preloader Utility
 * Preloads critical resources to minimize layout shifts and improve performance
 */

/**
 * Preload an image
 * @param {string} url - Image URL to preload
 * @returns {Promise<void>}
 */
export const preloadImage = (url) => {
  return new Promise((resolve, reject) => {
    if (!url) {
      resolve();
      return;
    }

    const img = new Image();
    img.onload = () => resolve();
    img.onerror = () => reject(new Error(`Failed to preload image: ${url}`));
    img.src = url;
  });
};

/**
 * Preload multiple images
 * @param {string[]} urls - Array of image URLs to preload
 * @returns {Promise<void[]>}
 */
export const preloadImages = (urls) => {
  return Promise.all(urls.map((url) => preloadImage(url)));
};

/**
 * Preload a font
 * @param {string} fontFamily - Font family name
 * @param {string} url - Font file URL
 * @param {Object} options - Font options (weight, style, etc.)
 * @returns {Promise<void>}
 */
export const preloadFont = (fontFamily, url, options = {}) => {
  const { weight = "normal", style = "normal" } = options;

  return new Promise((resolve, reject) => {
    if (!("FontFace" in window)) {
      resolve(); // Browser doesn't support FontFace API
      return;
    }

    const font = new FontFace(fontFamily, `url(${url})`, {
      weight,
      style,
    });

    font
      .load()
      .then((loadedFont) => {
        document.fonts.add(loadedFont);
        resolve();
      })
      .catch((error) => {
        console.warn(`Failed to preload font ${fontFamily}:`, error);
        resolve(); // Don't reject, just log warning
      });
  });
};

/**
 * Preload a CSS file
 * @param {string} href - CSS file URL
 * @returns {Promise<void>}
 */
export const preloadCSS = (href) => {
  return new Promise((resolve, reject) => {
    const link = document.createElement("link");
    link.rel = "preload";
    link.as = "style";
    link.href = href;
    link.onload = () => {
      // Convert to actual stylesheet
      link.rel = "stylesheet";
      resolve();
    };
    link.onerror = () => reject(new Error(`Failed to preload CSS: ${href}`));
    document.head.appendChild(link);
  });
};

/**
 * Preload a JavaScript module
 * @param {string} src - JavaScript file URL
 * @returns {Promise<void>}
 */
export const preloadScript = (src) => {
  return new Promise((resolve, reject) => {
    const link = document.createElement("link");
    link.rel = "modulepreload";
    link.href = src;
    link.onload = () => resolve();
    link.onerror = () => reject(new Error(`Failed to preload script: ${src}`));
    document.head.appendChild(link);
  });
};

/**
 * Preload critical profile resources
 * @param {Object} userInfo - User information object
 * @returns {Promise<void>}
 */
export const preloadProfileResources = async (userInfo) => {
  const resources = [];

  // Preload avatar image if available
  if (userInfo?.avatar) {
    resources.push(preloadImage(userInfo.avatar));
  }

  // Preload default avatar placeholder
  resources.push(preloadImage("/logo.svg"));

  try {
    await Promise.all(resources);
  } catch (error) {
    console.warn("Some profile resources failed to preload:", error);
  }
};

/**
 * Reserve space for content to prevent layout shift
 * @param {HTMLElement} element - Element to reserve space for
 * @param {Object} dimensions - Dimensions to reserve
 */
export const reserveSpace = (element, dimensions) => {
  if (!element) return;

  const { width, height, minHeight } = dimensions;

  if (width) {
    element.style.width = typeof width === "number" ? `${width}px` : width;
  }

  if (height) {
    element.style.height = typeof height === "number" ? `${height}px` : height;
  }

  if (minHeight) {
    element.style.minHeight =
      typeof minHeight === "number" ? `${minHeight}px` : minHeight;
  }
};

/**
 * Get element dimensions for space reservation
 * @param {HTMLElement} element
 * @returns {Object} Dimensions object
 */
export const getElementDimensions = (element) => {
  if (!element) return {};

  const rect = element.getBoundingClientRect();
  const computedStyle = window.getComputedStyle(element);

  return {
    width: rect.width,
    height: rect.height,
    minHeight: computedStyle.minHeight,
    minWidth: computedStyle.minWidth,
  };
};

/**
 * Apply aspect ratio to prevent layout shift for images
 * @param {HTMLElement} container - Container element
 * @param {number} aspectRatio - Aspect ratio (width / height)
 */
export const applyAspectRatio = (container, aspectRatio) => {
  if (!container || !aspectRatio) return;

  container.style.position = "relative";
  container.style.paddingBottom = `${(1 / aspectRatio) * 100}%`;

  // Make child image absolute positioned
  const img = container.querySelector("img");
  if (img) {
    img.style.position = "absolute";
    img.style.top = "0";
    img.style.left = "0";
    img.style.width = "100%";
    img.style.height = "100%";
    img.style.objectFit = "cover";
  }
};

export default {
  preloadImage,
  preloadImages,
  preloadFont,
  preloadCSS,
  preloadScript,
  preloadProfileResources,
  reserveSpace,
  getElementDimensions,
  applyAspectRatio,
};
