export const ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"] as const;
export const MAX_UPLOAD_BYTES = 10_485_760;
export const MIN_IMAGE_DIMENSION = 32;
export const MAX_IMAGE_DIMENSION = 4096;

export interface ImageValidationResult {
  ok: boolean;
  message?: string;
}

export function validateImageFile(file: File): ImageValidationResult {
  if (!ALLOWED_IMAGE_TYPES.includes(file.type as (typeof ALLOWED_IMAGE_TYPES)[number])) {
    return { ok: false, message: "Only JPEG, PNG, and WebP images are accepted." };
  }
  if (file.size <= 0) {
    return { ok: false, message: "Uploaded file is empty." };
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return { ok: false, message: "Uploaded file exceeds the 10 MB limit." };
  }
  return { ok: true };
}

export function validateImageDimensions(width: number, height: number): ImageValidationResult {
  if (width < MIN_IMAGE_DIMENSION || height < MIN_IMAGE_DIMENSION) {
    return {
      ok: false,
      message: `Image dimensions are below the minimum of ${MIN_IMAGE_DIMENSION}px.`,
    };
  }
  if (width > MAX_IMAGE_DIMENSION || height > MAX_IMAGE_DIMENSION) {
    return {
      ok: false,
      message: `Image dimensions exceed the maximum of ${MAX_IMAGE_DIMENSION}px.`,
    };
  }
  return { ok: true };
}

export function readImageDimensions(file: File): Promise<{ width: number; height: number }> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const image = new Image();
    image.onload = () => {
      const width = image.naturalWidth;
      const height = image.naturalHeight;
      URL.revokeObjectURL(url);
      resolve({ width, height });
    };
    image.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error("Unable to decode the selected image."));
    };
    image.src = url;
  });
}
