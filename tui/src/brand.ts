import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

export type Brand = {
  theme: Record<string, string>;
  logo: string;
  header: string;
  tagline: string;
};

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PROJECT_ROOT = path.resolve(__dirname, "../..");

export function loadBrand(): Brand {
  const fromEnv = process.env.CHAI_BRAND_JSON;
  if (fromEnv) {
    try {
      return JSON.parse(fromEnv) as Brand;
    } catch {
      // Fall through to the Python brand source.
    }
  }
  const py = process.env.PYTHON || "python3";
  const res = spawnSync(py, ["-m", "chai_corner.branding"], {
    cwd: PROJECT_ROOT,
    encoding: "utf8",
  });
  if (res.status === 0 && res.stdout) {
    return JSON.parse(res.stdout.trim()) as Brand;
  }
  throw new Error("Could not load Chai Corner brand assets");
}

export function colorOf(brand: Brand, role: string): string | undefined {
  if (process.env.NO_COLOR !== undefined) return undefined;
  return brand.theme[role] ?? brand.theme.text;
}
