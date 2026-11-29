// The browser half of the share card: SVG string -> canvas -> PNG blob, plus
// download and the Web Share API. Nothing here uploads anything, and nothing
// reads or writes cookies or storage.

export function svgDataUrl(svg) {
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error("The card picture could not be loaded."));
    image.src = src;
  });
}

// Draws the SVG on a canvas of the given size and returns a PNG Blob. Rejects
// (so the caller can show an error) when the browser cannot decode the SVG,
// has no 2D canvas, or cannot encode the PNG.
export async function svgToPngBlob(svg, { width, height }) {
  const image = await loadImage(svgDataUrl(svg));
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d");
  if (!context) throw new Error("This browser cannot draw the card.");
  context.drawImage(image, 0, 0, width, height);
  return new Promise((resolve, reject) => {
    try {
      canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("The PNG could not be created."))), "image/png");
    } catch (error) {
      reject(error);
    }
  });
}

// Saves a blob through a temporary link, then releases the object URL.
export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.rel = "noopener";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// True when this browser can share a PNG file (Web Share API level 2).
export function canShareFile(file) {
  if (typeof navigator === "undefined" || typeof navigator.share !== "function") return false;
  if (typeof navigator.canShare !== "function") return false;
  try {
    return navigator.canShare({ files: [file] });
  } catch {
    return false;
  }
}

// Opens the system share sheet. Resolves "shared" or "cancelled" (the user
// closed the sheet); any other failure rejects.
export async function shareFile(file, { title, text, url }) {
  try {
    await navigator.share({ files: [file], title, text, url });
    return "shared";
  } catch (error) {
    if (error?.name === "AbortError") return "cancelled";
    throw error;
  }
}
