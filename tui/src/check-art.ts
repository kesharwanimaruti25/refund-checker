import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildFrame, CLINK_FRAME, FRAME_HEIGHT, FRAME_WIDTH, frameToPlain, TOTAL_FRAMES } from "./intro-art.js";
import { CLINK_AUDIO_PATH } from "./clink-audio.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PROJECT_ROOT = path.resolve(__dirname, "../..");

const py = process.env.PYTHON || "python3";
const brand = spawnSync(py, ["-m", "chai_corner.branding"], {
  cwd: PROJECT_ROOT,
  encoding: "utf8",
});
if (brand.status !== 0 || !brand.stdout) {
  console.error("Could not load brand assets from Python");
  process.exit(1);
}
const { logo } = JSON.parse(brand.stdout.trim()) as { logo: string };
const expectedLogoLines = logo.split("\n");
const safeGlyphs = new Set([..."╭╮╰╯│─╱╲░▒▓█∼◉◎○◆◇·▸✦✧"]);
const seen = new Set<string>();

if (!existsSync(CLINK_AUDIO_PATH)) {
  console.error("The supplied glass-clink MP3 is missing");
  process.exit(1);
}
const audioHeader = readFileSync(CLINK_AUDIO_PATH).subarray(0, 4);
if (!(audioHeader.toString("ascii", 0, 3) === "ID3" ||
      (audioHeader[0] === 0xff && (audioHeader[1] & 0xe0) === 0xe0))) {
  console.error("The glass-clink file does not have an MP3 header");
  process.exit(1);
}

for (let i = 0; i < TOTAL_FRAMES; i++) {
  const lines = frameToPlain(buildFrame(i, logo));
  if (lines.length !== FRAME_HEIGHT || lines.some((line) => [...line].length !== FRAME_WIDTH)) {
    console.error(`Frame ${i} is not ${FRAME_WIDTH}x${FRAME_HEIGHT}`);
    process.exit(1);
  }
  if (lines.some((line) => [...line].some((ch) => !(/[\x20-\x7e]/.test(ch) || safeGlyphs.has(ch))))) {
    console.error(`Frame ${i} contains an unverified-width glyph`);
    process.exit(1);
  }
  if (lines[0][0] !== "╭" || lines[0][FRAME_WIDTH - 1] !== "╮" ||
      lines[FRAME_HEIGHT - 1][0] !== "╰" || lines[FRAME_HEIGHT - 1][FRAME_WIDTH - 1] !== "╯") {
    console.error(`Frame ${i} damaged the editorial border`);
    process.exit(1);
  }
  seen.add(lines.join("\n"));
}
if (seen.size < 45) {
  console.error(`Only ${seen.size} visually distinct frames`);
  process.exit(1);
}
const final = frameToPlain(buildFrame(TOTAL_FRAMES - 1, logo));
const logoX = Math.floor((FRAME_WIDTH - Math.max(...expectedLogoLines.map((l) => l.length))) / 2);
const logoWidth = Math.max(...expectedLogoLines.map((line) => line.length));
const logoBlock = final
  .slice(6, 6 + expectedLogoLines.length)
  .map((line) => line.slice(logoX, logoX + logoWidth).trimEnd());
if (logoBlock.join("\n") !== expectedLogoLines.join("\n")) {
  console.error("Final frame does not preserve the exact brand logo");
  process.exit(1);
}
const cheers = frameToPlain(buildFrame(18, logo));
const beforeClink = frameToPlain(buildFrame(CLINK_FRAME - 1, logo));
const atClink = frameToPlain(buildFrame(CLINK_FRAME, logo));
if (CLINK_FRAME <= 0 || CLINK_FRAME >= TOTAL_FRAMES ||
    /[✦✧]/.test(beforeClink[6][37]) || !/[✦✧]/.test(atClink[6][37])) {
  console.error("The clink sound must coincide with the cup-contact sparkle");
  process.exit(1);
}
const friends = frameToPlain(buildFrame(36, logo));
const count = (lines: string[], piece: string) => lines.join("\n").split(piece).length - 1;
if (count(cheers, "╭────────────╮") !== 2 || count(cheers, "~~~~~~~~~~~~") !== 2 ||
    count(cheers, "╭──╮") !== 2 || !cheers.some((line) => line.includes("C H E E R S !")) ||
    !cheers.some((line) => line.includes("✦") || line.includes("✧"))) {
  console.error("Cheers scene needs two complete cups, tea, handles, sparkle, and caption");
  process.exit(1);
}
if (count(friends, "╭────────╮") !== 2 || count([friends[9]], "╰─╯") !== 2 ||
    !friends.some((line) => line.includes("◉") && line.includes("◎"))) {
  console.error("Friendship scene needs expressive faces and two cups");
  process.exit(1);
}
if (count(final, "╭────────╮") !== 2 || count(final, "~~~~~~~~") < 2 ||
    count(final, "╭─╮") !== 2) {
  console.error("Brand reveal needs two steamed chai cups with visible rims and handles");
  process.exit(1);
}
if (!final.some((line) => line.includes("one cup, one cheer")) ||
    !final.some((line) => line.includes("Press Enter to start"))) {
  console.error("Final lockup is missing the tagline or welcome prompt");
  process.exit(1);
}
console.log(`OK: ${TOTAL_FRAMES} frames (${seen.size} distinct), ${FRAME_WIDTH}x${FRAME_HEIGHT}, exact logo and safe glyphs`);
