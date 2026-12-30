export type ColorKey =
  | "background"
  | "text"
  | "brand"
  | "muted"
  | "pass"
  | "fail"
  | "manager";

export type Run = { text: string; color: ColorKey };
export type Frame = Run[][];

export const FRAME_WIDTH = 76;
export const FRAME_HEIGHT = 20;
export const TOTAL_FRAMES = 60;
export const FRAME_MS = 100;
export const CLINK_FRAME = 13;

type Grid = { chars: string[][]; colors: ColorKey[][] };

const FRIEND_LEFT = [
  "   ╭───────╮ ",
  "  ╱ ▒▒▒▒  ╲ ",
  " │     ◉   │ ",
  " │      ╲  ╲ ",
  " │   ╰─╮ ╲╱ ",
  "  ╲  ╰─╯  ╱ ",
  "   ╰──────╯ ",
];

const FRIEND_RIGHT = [
  " ╭───────╮   ",
  " ╱  ▒▒▒▒ ╲  ",
  " │   ◎     │ ",
  " ╱  ╱      │ ",
  " ╲╱ ╭─╯   │ ",
  "  ╲  ╰─╯  ╱ ",
  "   ╰──────╯  ",
];

function clamp(t: number): number {
  return Math.max(0, Math.min(1, t));
}

function ease(t: number): number {
  const c = clamp(t);
  return 1 - (1 - c) ** 3;
}

function makeGrid(): Grid {
  return {
    chars: Array.from({ length: FRAME_HEIGHT }, () => Array<string>(FRAME_WIDTH).fill(" ")),
    colors: Array.from({ length: FRAME_HEIGHT }, () =>
      Array<ColorKey>(FRAME_WIDTH).fill("background"),
    ),
  };
}

function paint(grid: Grid, x: number, y: number, text: string, color: ColorKey): void {
  for (const [index, ch] of [...text].entries()) {
    const col = Math.round(x) + index;
    if (ch !== " " && col >= 1 && col <= 74 && y >= 2 && y <= 18) {
      grid.chars[y][col] = ch;
      grid.colors[y][col] = color;
    }
  }
}

function center(grid: Grid, y: number, text: string, color: ColorKey): void {
  paint(grid, Math.floor((FRAME_WIDTH - [...text].length) / 2), y, text, color);
}

function drawFolio(grid: Grid, frame: number): void {
  for (let x = 1; x < FRAME_WIDTH - 1; x++) {
    grid.chars[0][x] = "─";
    grid.chars[FRAME_HEIGHT - 1][x] = "─";
    grid.colors[0][x] = "muted";
    grid.colors[FRAME_HEIGHT - 1][x] = "muted";
  }
  for (let y = 1; y < FRAME_HEIGHT - 1; y++) {
    grid.chars[y][0] = "│";
    grid.chars[y][FRAME_WIDTH - 1] = "│";
    grid.colors[y][0] = "muted";
    grid.colors[y][FRAME_WIDTH - 1] = "muted";
  }
  for (const [x, y, ch] of [
    [0, 0, "╭"], [75, 0, "╮"], [0, 19, "╰"], [75, 19, "╯"],
  ] as const) {
    grid.chars[y][x] = ch;
    grid.colors[y][x] = "brand";
  }
  for (const [x, text, color] of [
    [3, "CHAI CORNER  ·  NO. 01", "muted"],
    [53, "ONE CUP, ONE CHEER", "brand"],
  ] as const) {
    for (const [i, ch] of [...text].entries()) {
      if (ch !== " ") {
        grid.chars[1][x + i] = ch;
        grid.colors[1][x + i] = color;
      }
    }
  }
  if (frame >= 23) {
    paint(grid, 3, 18, "▸ THE REFUND DESK", "muted");
    paint(grid, 62, 18, "EST. 01", "brand");
  }
}

function drawSteam(grid: Grid, x: number, y: number, frame: number, start: number, small: boolean): void {
  const levels = Math.min(small ? 2 : 3, Math.max(0, Math.floor((frame - start) / 2) + 1));
  if (levels <= 0) return;
  const shift = Math.round(Math.sin((frame - start) * 0.55));
  const rows = small
    ? [[" )   ( ", "brand"], [" (   ) ", "muted"]] as const
    : [[" )     ( ", "brand"], [" (     ) ", "muted"], [" )     ( ", "brand"]] as const;
  for (let i = 0; i < levels; i++) {
    const [line, color] = rows[i];
    paint(grid, x + shift, y - 1 - i, line, color);
  }
}

function drawCup(grid: Grid, x: number, y: number, handle: "left" | "right", frame: number, steamStart: number): void {
  const body = [
    "   ╭────────────╮",
    "   │~~~~~~~~~~~~│",
    "   │            │",
    "   │            │",
    "   ╲            ╱",
    "    ╲          ╱",
    "     ╰────────╯",
    "    ────────────",
  ];
  body.forEach((line, row) => paint(grid, x, y + row, line, "text"));
  paint(grid, x + 4, y + 1, "~~~~~~~~~~~~", "manager");
  paint(grid, x + 9, y + 3, handle === "left" ? "╱╲" : "╲╱", "brand");
  const hx = handle === "left" ? x - 1 : x + 17;
  paint(grid, hx, y + 2, "╭──╮", "brand");
  paint(grid, hx, y + 3, "│  │", "brand");
  paint(grid, hx, y + 4, "╰──╯", "brand");
  drawSteam(grid, x + 7, y, frame, steamStart, false);
}

function drawMiniCup(grid: Grid, x: number, y: number, handle: "left" | "right", frame: number, steamStart: number): void {
  const body = [
    "╭────────╮",
    "│~~~~~~~~│",
    "│        │",
    "╲        ╱",
    " ╰──────╯",
  ];
  body.forEach((line, row) => paint(grid, x, y + row, line, "text"));
  paint(grid, x + 1, y + 1, "~~~~~~~~", "manager");
  paint(grid, x + 4, y + 2, "╱╲", "brand");
  const hx = handle === "left" ? x - 3 : x + 10;
  paint(grid, hx, y + 1, "╭─╮", "brand");
  paint(grid, hx, y + 2, "│ │", "brand");
  paint(grid, hx, y + 3, "╰─╯", "brand");
  drawSteam(grid, x + 3, y, frame, steamStart, true);
}

function drawCheers(grid: Grid, frame: number): void {
  const approach = ease(frame / 14);
  const left = Math.round(8 + 12 * approach);
  const right = Math.round(46 - 12 * approach);
  drawCup(grid, left, 8, "left", frame, 2);
  drawCup(grid, right, 8, "right", frame, 4);
  if (frame >= CLINK_FRAME) {
    paint(grid, 37, 6, frame % 4 < 2 ? "✦" : "✧", "manager");
    paint(grid, 34, 7, "╱   ╲", "muted");
  }
  const caption = frame > CLINK_FRAME ? "C H E E R S !".slice(0, (frame - CLINK_FRAME) * 3) : "";
  if (caption) center(grid, 17, caption, "brand");
}

function drawFace(grid: Grid, x: number, y: number, lines: string[], shown: number, smiling: boolean): void {
  for (let row = 0; row < Math.min(shown, lines.length); row++) {
    for (const [index, ch] of [...lines[row]].entries()) {
      if (!smiling && row === 5 && index >= 5 && index <= 7) continue;
      const color: ColorKey = ch === "▒" ? "brand" : "◉◎".includes(ch) ? "manager" : "text";
      paint(grid, x + index, y + row, ch, color);
    }
  }
}

function drawFriends(grid: Grid, frame: number): void {
  const age = Math.max(0, frame - 23);
  const shown = Math.min(7, Math.floor(age * 1.5) + 1);
  const smiling = age >= 5;
  drawFace(grid, 11, 4, FRIEND_LEFT, shown, smiling);
  drawFace(grid, 52, 4, FRIEND_RIGHT, shown, smiling);
  if (age >= 2) {
    paint(grid, 13, 11, "╱────────╲", "muted");
    paint(grid, 53, 11, "╱────────╲", "muted");
    paint(grid, 22, 12, "╲", "text");
    paint(grid, 52, 12, "╱", "text");
    const lift = age >= 9 && age < 13 ? 1 : 0;
    drawMiniCup(grid, 25, 12 - lift, "left", frame, 26);
    drawMiniCup(grid, 42, 12 - lift, "right", frame, 28);
  }
  if (age >= 6) paint(grid, 35, 7, "ha!", "brand");
  const caption = "CHAI IS BETTER TOGETHER".slice(0, Math.max(0, (age - 4) * 3));
  if (caption) center(grid, 17, caption, "muted");
}

function drawBrand(grid: Grid, frame: number, logo: string): void {
  const reveal = ease((frame - 43) / 4);
  const y = Math.round(8 - 2 * reveal);
  drawMiniCup(grid, 5, y, "left", frame, 44);
  drawMiniCup(grid, 61, y, "right", frame, 45);
  const lines = logo.split("\n");
  const logoX = Math.floor((FRAME_WIDTH - Math.max(...lines.map((line) => [...line].length))) / 2);
  lines.forEach((line, i) => {
    const t = ease((frame - 45 - i * 0.6) / 5);
    paint(grid, logoX, 6 + i, [...line].slice(0, Math.round([...line].length * t)).join(""), i < 5 ? "brand" : "text");
  });
  if (frame >= 50) center(grid, 15, "one cup, one cheer", "muted");
  if (frame >= 55) center(grid, 17, "Press Enter to start", "text");
}

function wipe(grid: Grid, frame: number, start: number): void {
  const edge = clamp((frame - start) / 2) * 82;
  for (let y = 2; y < 18; y++) {
    for (let x = 1; x < 75; x++) {
      if (x + (y - 2) * 0.45 < edge) {
        grid.chars[y][x] = " ";
        grid.colors[y][x] = "background";
      }
    }
  }
  if (frame === start + 1) {
    for (let y = 3; y < 17; y++) {
      paint(grid, Math.round(edge - (y - 2) * 0.45), y, "╱", "muted");
    }
  }
}

export function buildFrame(index: number, logo: string): Frame {
  const grid = makeGrid();
  const frame = Math.max(0, Math.min(TOTAL_FRAMES - 1, Math.floor(index)));
  drawFolio(grid, frame);
  if (frame < 23) {
    drawCheers(grid, Math.min(frame, 19));
    if (frame >= 20) {
      for (let x = 1; x < 75; x++) {
        grid.chars[17][x] = " ";
        grid.colors[17][x] = "background";
      }
      wipe(grid, frame, 20);
    }
  } else if (frame < 43) {
    drawFriends(grid, Math.min(frame, 39));
    if (frame >= 40) {
      for (let x = 1; x < 75; x++) {
        grid.chars[17][x] = " ";
        grid.colors[17][x] = "background";
      }
      wipe(grid, frame, 40);
    }
  } else {
    drawBrand(grid, frame, logo);
  }
  return grid.colors.map((rowColors, y) => {
    const runs: Run[] = [];
    let start = 0;
    for (let x = 1; x <= FRAME_WIDTH; x++) {
      if (x === FRAME_WIDTH || rowColors[x] !== rowColors[start]) {
        runs.push({ text: grid.chars[y].slice(start, x).join(""), color: rowColors[start] });
        start = x;
      }
    }
    return runs;
  });
}

export function frameToPlain(frame: Frame): string[] {
  return frame.map((runs) => runs.map((run) => run.text).join(""));
}
