import { spawn, type ChildProcess } from "node:child_process";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

export const CLINK_AUDIO_PATH = fileURLToPath(
  new URL("../../freesound_community-glass-clink-57538.mp3", import.meta.url),
);

export function playClink(): ChildProcess | null {
  if (process.platform !== "darwin" || !existsSync("/usr/bin/afplay") || !existsSync(CLINK_AUDIO_PATH)) {
    return null;
  }
  try {
    const player = spawn("/usr/bin/afplay", [CLINK_AUDIO_PATH], { stdio: "ignore" });
    player.on("error", () => undefined);
    return player;
  } catch {
    return null;
  }
}

export function stopClink(player: ChildProcess | null): void {
  if (player && player.exitCode === null && !player.killed) {
    player.kill();
  }
}
