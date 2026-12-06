import { existsSync, readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { sourcePath } from "../../test/sourcePath";
import { LANDING_IMAGES } from "./landingImages";

// Audit 169: the landing screenshots are WebP, and each one the page names is a
// file that is really there with the size the markup promises (no layout shift).
const publicDir = sourcePath(new URL("../../../public", import.meta.url));
const shots = Object.entries(LANDING_IMAGES).filter(([, image]) => image);

describe("landing images", () => {
  it("names at least the hero", () => {
    expect(LANDING_IMAGES.hero).toBeTruthy();
  });

  it.each(shots)("%s is an existing WebP file", (_key, image) => {
    expect(image.src).toMatch(/^\/landing\/[\w-]+\.webp$/);
    expect(existsSync(`${publicDir}${image.src}`)).toBe(true);
  });

  it.each(shots)("%s declares the real pixel size", (_key, image) => {
    const bytes = readFileSync(`${publicDir}${image.src}`);
    // A lossy WebP ("VP8 ") keeps width and height as 14-bit values at byte 26.
    expect(bytes.toString("ascii", 0, 4)).toBe("RIFF");
    expect(bytes.toString("ascii", 8, 12)).toBe("WEBP");
    expect(bytes.toString("ascii", 12, 16)).toBe("VP8 ");
    expect({ width: bytes.readUInt16LE(26) & 0x3fff, height: bytes.readUInt16LE(28) & 0x3fff }).toEqual({ width: image.width, height: image.height });
  });

  it("leaves no PNG screenshot behind in public/landing", () => {
    expect(readdirSync(`${publicDir}/landing`).filter((name) => name.endsWith(".png"))).toEqual([]);
  });
});
