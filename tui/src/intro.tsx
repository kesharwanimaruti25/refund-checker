import React, { useEffect, useRef, useState } from "react";
import { Box, Text, render, useApp, useInput } from "ink";
import type { ChildProcess } from "node:child_process";
import { buildFrame, CLINK_FRAME, FRAME_HEIGHT, FRAME_MS, FRAME_WIDTH, TOTAL_FRAMES } from "./intro-art.js";
import { loadBrand, type Brand } from "./brand.js";
import { playClink, stopClink } from "./clink-audio.js";

const Intro = ({ brand, noColor }: { brand: Brand; noColor: boolean }) => {
  const { exit } = useApp();
  const [frameIndex, setFrameIndex] = useState(0);
  const [terminal, setTerminal] = useState({
    cols: process.stdout.columns ?? 80,
    rows: process.stdout.rows ?? 24,
  });
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const finish = useRef<ReturnType<typeof setTimeout> | null>(null);
  const done = useRef(false);
  const clink = useRef<ChildProcess | null>(null);
  const clinkPlayed = useRef(false);

  const stopSound = () => {
    stopClink(clink.current);
    clink.current = null;
  };

  const stop = (holdMs: number) => {
    if (done.current) return;
    done.current = true;
    if (timer.current) clearInterval(timer.current);
    if (finish.current) clearTimeout(finish.current);
    stopSound();
    setFrameIndex(TOTAL_FRAMES - 1);
    finish.current = setTimeout(() => exit(), holdMs);
  };

  useEffect(() => {
    timer.current = setInterval(() => {
      setFrameIndex((prev) => {
        if (prev >= TOTAL_FRAMES - 1) {
          stop(350);
          return prev;
        }
        return prev + 1;
      });
    }, FRAME_MS);
    return () => {
      if (timer.current) clearInterval(timer.current);
      if (finish.current) clearTimeout(finish.current);
      stopSound();
    };
  }, []);

  useEffect(() => {
    if (frameIndex === CLINK_FRAME && !clinkPlayed.current && !done.current) {
      clinkPlayed.current = true;
      clink.current = playClink();
    }
  }, [frameIndex]);

  useEffect(() => {
    const onResize = () => {
      const cols = process.stdout.columns ?? 0;
      const rows = process.stdout.rows ?? 0;
      if (cols < 80 || rows < 24) {
        done.current = true;
        if (timer.current) clearInterval(timer.current);
        if (finish.current) clearTimeout(finish.current);
        stopSound();
        exit();
        return;
      }
      setTerminal({ cols, rows });
    };
    process.stdout.on("resize", onResize);
    return () => {
      process.stdout.off("resize", onResize);
    };
  }, [exit]);

  useInput((input, key) => {
    if (key.ctrl && input === "c") {
      done.current = true;
      if (timer.current) clearInterval(timer.current);
      if (finish.current) clearTimeout(finish.current);
      stopSound();
      process.exitCode = 130;
      exit();
      return;
    }
    stop(180);
  });

  const frame = buildFrame(frameIndex, brand.logo);
  const colorOf = (name: string): string | undefined => {
    if (noColor) return undefined;
    return brand.theme[name] ?? brand.theme.text;
  };

  return (
    <Box width={terminal.cols} height={terminal.rows - 1} alignItems="center" justifyContent="center">
      <Box flexDirection="column" width={FRAME_WIDTH} height={FRAME_HEIGHT}>
        {frame.map((runs, y) => (
          <Box key={y} height={1} width={FRAME_WIDTH}>
            {runs.map((run, i) => (
              <Text key={i} color={colorOf(run.color)}>
                {run.text}
              </Text>
            ))}
          </Box>
        ))}
      </Box>
    </Box>
  );
};

function main(): void {
  const cols = process.stdout.columns ?? 0;
  const rows = process.stdout.rows ?? 0;
  if (!process.stdout.isTTY || cols < 80 || rows < 24) return;

  let brand: Brand;
  try {
    brand = loadBrand();
  } catch {
    return;
  }
  const noColor = process.env.NO_COLOR !== undefined;
  const instance = render(<Intro brand={brand} noColor={noColor} />, { exitOnCtrlC: false });
  instance.waitUntilExit().catch(() => undefined);
}

main();
