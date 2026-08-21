/**
 * Image Optimization Utility
 * Handles image compression, thumbnail generation, and WebP format conversion
 */

// ==================== 类型定义 ====================

/** 压缩选项 */
interface CompressOptions {
  maxWidth?: number;
  maxHeight?: number;
  quality?: number;
  maxSizeKB?: number;
  outputFormat?: string | null;
}

/** 缩略图选项 */
interface ThumbnailOptions {
  size?: number;
  quality?: number;
  format?: string | null;
}

/** 图像尺寸 */
interface ImageDimensions {
  width: number;
  height: number;
}

/** 头像优化结果 */
interface AvatarOptimizeResult {
  optimized: Blob;
  thumbnail: Blob;
  format: string;
  originalSize: number;
  optimizedSize: number;
  thumbnailSize: number;
  compressionRatio: string;
}

/** 扩展 window 以缓存 WebP 检测结果 */
declare global {
  interface Window {
    __webpSupport?: boolean;
  }
}

/**
 * Check if browser supports WebP format
 * @returns {Promise<boolean>}
 */
export const supportsWebP = async (): Promise<boolean> => {
  if (typeof window === "undefined") return false;

  // Check if already cached
  if (window.__webpSupport !== undefined) {
    return window.__webpSupport;
  }

  return new Promise<boolean>((resolve) => {
    const webP = new Image();
    webP.onload = webP.onerror = () => {
      const support = webP.height === 2;
      window.__webpSupport = support;
      resolve(support);
    };
    webP.src =
      "data:image/webp;base64,UklGRjoAAABXRUJQVlA4IC4AAACyAgCdASoCAAIALmk0mk0iIiIiIgBoSygABc6WWgAA/veff/0PP8bA//LwYAAA";
  });
};

/**
 * Compress image to target size
 * @param {File} file - Original image file
 * @param {Object} options - Compression options
 * @returns {Promise<Blob>}
 */
export const compressImage = async (
  file: File,
  options: CompressOptions = {},
): Promise<Blob> => {
  const {
    maxWidth = 800,
    maxHeight = 800,
    quality = 0.85,
    maxSizeKB = 500,
    outputFormat = null, // null = auto-detect, 'image/jpeg', 'image/png', 'image/webp'
  } = options;

  return new Promise<Blob>((resolve, reject) => {
    const reader = new FileReader();

    reader.onload = async (e) => {
      const img = new Image();

      img.onload = async () => {
        try {
          // Calculate new dimensions while maintaining aspect ratio
          let { width, height } = img;

          if (width > maxWidth || height > maxHeight) {
            const aspectRatio = width / height;

            if (width > height) {
              width = maxWidth;
              height = Math.round(width / aspectRatio);
            } else {
              height = maxHeight;
              width = Math.round(height * aspectRatio);
            }
          }

          // Create canvas and draw resized image
          const canvas = document.createElement("canvas");
          canvas.width = width;
          canvas.height = height;

          const ctx = canvas.getContext("2d");

          // Enable image smoothing for better quality
          if (ctx) {
            ctx.imageSmoothingEnabled = true;
            ctx.imageSmoothingQuality = "high";

            // Draw image
            ctx.drawImage(img, 0, 0, width, height);
          }

          // Determine output format
          let format = outputFormat;
          if (!format) {
            // Try WebP if supported, otherwise use original format
            const webpSupported = await supportsWebP();
            format = webpSupported ? "image/webp" : file.type;
          }

          // Convert to blob with quality adjustment
          let currentQuality = quality;
          let blob = await canvasToBlob(canvas, format, currentQuality);

          // If still too large, reduce quality iteratively
          const targetSize = maxSizeKB * 1024;
          let attempts = 0;
          const maxAttempts = 5;

          while (
            blob.size > targetSize &&
            currentQuality > 0.5 &&
            attempts < maxAttempts
          ) {
            currentQuality -= 0.1;
            blob = await canvasToBlob(canvas, format, currentQuality);
            attempts++;
          }

          resolve(blob);
        } catch (error) {
          reject(error);
        }
      };

      img.onerror = () => {
        reject(new Error("Failed to load image"));
      };

      img.src = e.target?.result as string;
    };

    reader.onerror = () => {
      reject(new Error("Failed to read file"));
    };

    reader.readAsDataURL(file);
  });
};

/**
 * Convert canvas to blob
 * @param {HTMLCanvasElement} canvas
 * @param {string} format
 * @param {number} quality
 * @returns {Promise<Blob>}
 */
const canvasToBlob = (
  canvas: HTMLCanvasElement,
  format: string | null,
  quality: number,
): Promise<Blob> => {
  return new Promise<Blob>((resolve, reject) => {
    canvas.toBlob(
      (blob) => {
        if (blob) {
          resolve(blob);
        } else {
          reject(new Error("Failed to convert canvas to blob"));
        }
      },
      format ?? undefined,
      quality,
    );
  });
};

/**
 * Generate thumbnail from image file
 * @param {File} file - Original image file
 * @param {Object} options - Thumbnail options
 * @returns {Promise<Blob>}
 */
export const generateThumbnail = async (
  file: File,
  options: ThumbnailOptions = {},
): Promise<Blob> => {
  const { size = 150, quality = 0.8, format = null } = options;

  return compressImage(file, {
    maxWidth: size,
    maxHeight: size,
    quality,
    maxSizeKB: 50, // Thumbnails should be very small
    outputFormat: format,
  });
};

/**
 * Optimize avatar image
 * Combines compression and format conversion specifically for avatars
 * @param {File} file - Original avatar file
 * @returns {Promise<{optimized: Blob, thumbnail: Blob, format: string}>}
 */
export const optimizeAvatar = async (
  file: File,
): Promise<AvatarOptimizeResult> => {
  try {
    // Check WebP support
    const webpSupported = await supportsWebP();
    const targetFormat = webpSupported ? "image/webp" : "image/jpeg";

    // Generate optimized full-size avatar
    const optimized = await compressImage(file, {
      maxWidth: 800,
      maxHeight: 800,
      quality: 0.85,
      maxSizeKB: 500,
      outputFormat: targetFormat,
    });

    // Generate thumbnail
    const thumbnail = await generateThumbnail(file, {
      size: 150,
      quality: 0.8,
      format: targetFormat,
    });

    return {
      optimized,
      thumbnail,
      format: targetFormat,
      originalSize: file.size,
      optimizedSize: optimized.size,
      thumbnailSize: thumbnail.size,
      compressionRatio: ((1 - optimized.size / file.size) * 100).toFixed(1),
    };
  } catch (error) {
    const err = error as Error;
    console.error("Avatar optimization failed:", error);
    throw new Error("图片优化失败: " + err.message);
  }
};

/**
 * Convert blob to file
 * @param {Blob} blob
 * @param {string} filename
 * @returns {File}
 */
export const blobToFile = (blob: Blob, filename: string): File => {
  return new File([blob], filename, { type: blob.type });
};

/**
 * Get image dimensions
 * @param {File} file
 * @returns {Promise<{width: number, height: number}>}
 */
export const getImageDimensions = (
  file: File,
): Promise<ImageDimensions> => {
  return new Promise<ImageDimensions>((resolve, reject) => {
    const reader = new FileReader();

    reader.onload = (e) => {
      const img = new Image();

      img.onload = () => {
        resolve({
          width: img.width,
          height: img.height,
        });
      };

      img.onerror = () => {
        reject(new Error("Failed to load image"));
      };

      img.src = e.target?.result as string;
    };

    reader.onerror = () => {
      reject(new Error("Failed to read file"));
    };

    reader.readAsDataURL(file);
  });
};

/**
 * Preload image
 * @param {string} url
 * @returns {Promise<void>}
 */
export const preloadImage = (url: string): Promise<void> => {
  return new Promise<void>((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve();
    img.onerror = () => reject(new Error("Failed to preload image"));
    img.src = url;
  });
};

export default {
  supportsWebP,
  compressImage,
  generateThumbnail,
  optimizeAvatar,
  blobToFile,
  getImageDimensions,
  preloadImage,
};
