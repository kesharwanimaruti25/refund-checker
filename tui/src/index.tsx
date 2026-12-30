import React, { useEffect, useMemo, useState } from "react";
import { Box, Text, render, useApp, useInput } from "ink";
import SelectInput from "ink-select-input";
import TextInput from "ink-text-input";
import { spawnSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { colorOf, loadBrand } from "./brand.js";

type DecisionKey = "APPROVE" | "ASK_MANAGER" | "REJECT";

type BridgeSuccess = {
  ok: true;
  decision: string;
  decision_key: DecisionKey;
  reason: string;
  payment_method: "cash" | "upi";
  amount: string;
  days_since_purchase: number;
};

type BridgeError = { ok: false; error: string };
type BridgeResult = BridgeSuccess | BridgeError;

type Answers = {
  days: string;
  hasBill: boolean | null;
  isOpened: boolean | null;
  amount: string;
  paymentMethod: "cash" | "upi" | null;
};

type Step = 0 | 1 | 2 | 3 | 4 | 5 | 6;

const TOTAL = 5;

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PROJECT_ROOT = path.resolve(__dirname, "../..");
const brand = loadBrand();
const c = (role: string) => colorOf(brand, role);

function evaluateWithPython(payload: Record<string, unknown>): BridgeResult {
  const py = process.env.PYTHON || "python3";
  const res = spawnSync(py, ["-m", "chai_corner.bridge"], {
    cwd: PROJECT_ROOT,
    input: JSON.stringify(payload),
    encoding: "utf8",
  });
  if (res.error) {
    return { ok: false, error: `Could not run Python (${py}): ${res.error.message}` };
  }
  const out = (res.stdout || "").trim();
  if (!out) {
    const err = (res.stderr || "").trim() || "No response from Python bridge.";
    return { ok: false, error: err };
  }
  try {
    return JSON.parse(out) as BridgeResult;
  } catch {
    return { ok: false, error: `Invalid bridge response: ${out}` };
  }
}

function Banner() {
  const width = 66;
  const prefix = "╭─ CHAI CORNER ";
  const suffix = " REFUND DESK ─╮";
  const top = `${prefix}${"─".repeat(width - prefix.length - suffix.length)}${suffix}`;
  const inside = (text: string) => `│${text.padEnd(width - 2)}│`;
  return (
    <Box flexDirection="column" marginBottom={1}>
      <Text color={c("brand")} bold>
        {top}
      </Text>
      <Text color={c("brand")}>
        {inside("    )  (          )  (      one cup, one cheer")}
      </Text>
      <Text color={c("text")}>
        {inside(" ╭──────╮✦╭──────╮        REFUND DESK")}
      </Text>
      <Text color={c("manager")}>
        {inside("╭╮│~~~~~~│ │~~~~~~│╭╮      a fair answer, carefully made")}
      </Text>
      <Text color={c("text")}>
        {inside("╰╯╰──────╯ ╰──────╯╰╯")}
      </Text>
      <Text color={c("brand")}>{`╰${"─".repeat(width - 2)}╯`}</Text>
      <Text color={c("muted")}>  ◆  THE REFUND DESK  /  CHAPTER 01</Text>
    </Box>
  );
}

function Progress({ step }: { step: number }) {
  const current = Math.min(Math.max(step, 1), TOTAL);
  const filled = "◆".repeat(current);
  const empty = "◇".repeat(TOTAL - current);
  return (
    <Box marginBottom={1}>
      <Text color={c("muted")}>  {String(current).padStart(2, "0")}  </Text>
      <Text color={c("brand")}>{filled}</Text>
      <Text color={c("muted")}>{empty}  ·  RULE CHECK IN PROGRESS</Text>
    </Box>
  );
}

function RuleRow({
  label,
  status,
  detail,
}: {
  label: string;
  status: "pending" | "pass" | "fail" | "warn";
  detail: string;
}) {
  const role =
    status === "pass" ? "pass" : status === "fail" ? "fail" : status === "warn" ? "manager" : "muted";
  const icon = status === "pass" ? "◆" : status === "fail" ? "╳" : status === "warn" ? "◈" : "·";
  return (
    <Box>
      <Text color={c(role)}>{` ${icon} `}</Text>
      <Text color={c("text")} bold>{label.padEnd(26)}</Text>
      <Text color={c(role)}>{detail}</Text>
    </Box>
  );
}

function DecisionPanel({ result }: { result: BridgeSuccess }) {
  const role =
    result.decision_key === "APPROVE" ? "pass" : result.decision_key === "ASK_MANAGER" ? "manager" : "fail";
  const seal = {
    APPROVE: ["     ╱╲  ╱╲  ╱╲", "  ╭─╱──╲╱──╲╱──╲─╮", "  │  ◆  APPROVED  ◆  │", "  ╰──────╲╱───────╯"],
    ASK_MANAGER: ["    ◇    ◈    ◇", "  ╱╱╱╱╱╱╱╱╱╱╱╱╱╱╱╱╱", "  ◈  ASK MANAGER  ◈", "  ╲╲╲╲╲╲╲╲╲╲╲╲╲╲╲╲╲"],
    REJECT: ["  ╲     ╱╲     ╱", "   ╲  ╱  ╲  ╱", "  ╳   REJECTED   ╳", "   ╱  ╲  ╱  ╲", "  ╱     ╲╱     ╲"],
  }[result.decision_key];
  return (
    <Box flexDirection="column" borderStyle="round" borderColor={c(role)} paddingX={2} paddingY={1} marginTop={1}>
      <Text color={c("muted")}>◆  DECISION NOTE   /   CHAI CORNER</Text>
      {seal.map((line, i) => (
        <Text key={i} color={c(role)} bold>{line}</Text>
      ))}
      <Text> </Text>
      {result.decision_key === "ASK_MANAGER" && (
        <Text color={c("manager")} bold>Ask the manager for the refund.</Text>
      )}
      <Text>
        <Text color={c("brand")} bold>Reason: </Text>
        <Text>{result.reason}</Text>
      </Text>
      <Text>
        <Text color={c("brand")} bold>Refund via: </Text>
        <Text color={c("text")} bold>
          {result.payment_method.toUpperCase()}
        </Text>
        <Text color={c("muted")}> (same method as original payment)</Text>
      </Text>
    </Box>
  );
}

function Summary({ answers, result }: { answers: Answers; result: BridgeSuccess | null }) {
  const days = Number(answers.days || "0");
  const amountNum = Number(answers.amount || "0");
  const r1 = answers.days !== "" && !Number.isNaN(days) ? (days <= 7 ? "pass" : "fail") : "pending";
  const r2 = answers.hasBill === null ? "pending" : answers.hasBill ? "pass" : "fail";
  const r3 = answers.isOpened === null ? "pending" : !answers.isOpened ? "pass" : "fail";
  const r4 =
    answers.amount !== "" && !Number.isNaN(amountNum)
      ? amountNum > 500
        ? "warn"
        : "pass"
      : "pending";
  return (
    <Box flexDirection="column" borderStyle="round" borderColor={c("brand")} paddingX={1} marginBottom={1}>
      <Text color={c("brand")} bold>
        ◆  CHAI CORNER   /   LIVE RULE CHECK
      </Text>
      <RuleRow
        label="Rule 1: Within 7 days"
        status={r1}
        detail={answers.days === "" ? "waiting..." : `${days} day(s) since purchase`}
      />
      <RuleRow
        label="Rule 2: Bill present"
        status={r2}
        detail={answers.hasBill === null ? "waiting..." : answers.hasBill ? "bill shown" : "no bill"}
      />
      <RuleRow
        label="Rule 3: Package unopened"
        status={r3}
        detail={answers.isOpened === null ? "waiting..." : answers.isOpened ? "opened" : "unopened"}
      />
      <RuleRow
        label="Rule 4: Amount <= INR 500"
        status={r4}
        detail={
          answers.amount === ""
            ? "waiting..."
            : amountNum > 500
            ? `INR ${answers.amount} (${result?.decision_key === "REJECT" ? "over INR 500" : "manager approval needed"})`
            : `INR ${answers.amount}`
        }
      />
      {result && result.ok === true && (
        <Box marginTop={1}>
          <Text color={c("muted")}>Final: </Text>
          <Text color={c(result.decision_key === "APPROVE" ? "pass" : result.decision_key === "ASK_MANAGER" ? "manager" : "fail")} bold>
            {result.decision}
          </Text>
        </Box>
      )}
    </Box>
  );
}

function Question({ title, hint }: { title: string; hint?: string }) {
  return (
    <Box flexDirection="column" marginBottom={1}>
      <Text bold color={c("text")}>
        {title}
      </Text>
      {hint ? <Text color={c("muted")}>{hint}</Text> : null}
    </Box>
  );
}

function FacetIndicator({ isSelected }: { isSelected?: boolean }) {
  return <Text color={c("brand")}>{isSelected ? "▸" : " "}</Text>;
}

const App = () => {
  const { exit } = useApp();
  const [step, setStep] = useState<Step>(0);
  const [answers, setAnswers] = useState<Answers>({
    days: "",
    hasBill: null,
    isOpened: null,
    amount: "",
    paymentMethod: null,
  });
  const [daysInput, setDaysInput] = useState("");
  const [amountInput, setAmountInput] = useState("");
  const [inputError, setInputError] = useState<string | null>(null);
  const [result, setResult] = useState<BridgeResult | null>(null);

  useInput((input, key) => {
    if (key.ctrl && input === "c") {
      exit();
    }
    if (key.escape) {
      exit();
    }
  });

  useEffect(() => {
    if (step === 5 && result === null) {
      const payload = {
        days_since_purchase: Number(answers.days),
        has_bill: answers.hasBill,
        is_opened: answers.isOpened,
        amount: answers.amount,
        payment_method: answers.paymentMethod,
      };
      const r = evaluateWithPython(payload);
      setResult(r);
      setStep(6);
    }
  }, [step, result, answers]);

  const reset = () => {
    setAnswers({ days: "", hasBill: null, isOpened: null, amount: "", paymentMethod: null });
    setDaysInput("");
    setAmountInput("");
    setInputError(null);
    setResult(null);
    setStep(0);
  };

  const canShowProgress = step >= 0 && step <= 4;

  return (
    <Box flexDirection="column" paddingX={1} paddingY={1}>
      <Banner />
      {canShowProgress && <Progress step={Math.max(1, step + 1)} />}
      <Summary answers={answers} result={result && result.ok ? result : null} />

      {step === 0 && (
        <Box flexDirection="column">
          <Question
            title="How many days ago was the purchase?"
            hint="Rule 1: refund is allowed only within 7 days (day 7 is OK, day 8 is not)."
          />
          <Box>
            <Text color={c("brand")} bold>{"▸ "}</Text>
            <TextInput
              value={daysInput}
              onChange={(v) => {
                setDaysInput(v.replace(/[^0-9]/g, ""));
                setInputError(null);
              }}
              onSubmit={(v) => {
                const trimmed = v.trim();
                if (trimmed === "" || !/^\d+$/.test(trimmed)) {
                  setInputError("Enter a whole number of days (0 or more).");
                  return;
                }
                const n = Number(trimmed);
                if (n < 0) {
                  setInputError("Days cannot be negative.");
                  return;
                }
                setAnswers((a) => ({ ...a, days: String(n) }));
                setInputError(null);
                setStep(1);
              }}
              placeholder="e.g. 2"
            />
            <Text color={c("muted")}>  days</Text>
          </Box>
          {inputError ? <Text color={c("fail")}>  {inputError}</Text> : null}
          <Text color={c("muted")}>  Press Enter to continue · Esc to quit</Text>
        </Box>
      )}

      {step === 1 && (
        <Box flexDirection="column">
          <Question title="Does the customer have the bill?" hint="Rule 2: a bill is required for a refund." />
          <SelectInput
            indicatorComponent={FacetIndicator}
            items={[
              { label: "Yes - bill is present", value: "yes" },
              { label: "No - no bill", value: "no" },
            ]}
            onSelect={(item) => {
              setAnswers((a) => ({ ...a, hasBill: item.value === "yes" }));
              setStep(2);
            }}
          />
          <Text color={c("muted")}>  Use ↑↓ and Enter</Text>
        </Box>
      )}

      {step === 2 && (
        <Box flexDirection="column">
          <Question
            title="Is the food/drink package opened?"
            hint="Rule 3: opened food or drink gets no refund."
          />
          <SelectInput
            indicatorComponent={FacetIndicator}
            items={[
              { label: "No - package is unopened", value: "no" },
              { label: "Yes - package is opened", value: "yes" },
            ]}
            onSelect={(item) => {
              setAnswers((a) => ({ ...a, isOpened: item.value === "yes" }));
              setStep(3);
            }}
          />
          <Text color={c("muted")}>  Use ↑↓ and Enter</Text>
        </Box>
      )}

      {step === 3 && (
        <Box flexDirection="column">
          <Question
            title="What is the refund amount (INR)?"
            hint="Rule 4: refunds above INR 500 need manager approval. Exactly INR 500 is OK."
          />
          <Box>
            <Text color={c("brand")} bold>{"▸ "}</Text>
            <Text color={c("muted")}>₹ </Text>
            <TextInput
              value={amountInput}
              onChange={(v) => {
                setAmountInput(v.replace(/[^0-9.]/g, ""));
                setInputError(null);
              }}
              onSubmit={(v) => {
                const trimmed = v.trim().replace(/,/g, "");
                const num = Number(trimmed);
                if (!trimmed || Number.isNaN(num) || num <= 0) {
                  setInputError("Enter a valid amount greater than 0 (e.g. 250 or 500.00).");
                  return;
                }
                const normalized = (Math.round(num * 100) / 100).toFixed(2);
                setAnswers((a) => ({ ...a, amount: normalized }));
                setInputError(null);
                setStep(4);
              }}
              placeholder="e.g. 450"
            />
          </Box>
          {inputError ? <Text color={c("fail")}>  {inputError}</Text> : null}
          <Text color={c("muted")}>  Press Enter to continue</Text>
        </Box>
      )}

      {step === 4 && (
        <Box flexDirection="column">
          <Question
            title="How did the customer pay?"
            hint="Refund is paid back the same way the customer paid (cash or UPI)."
          />
          <SelectInput
            indicatorComponent={FacetIndicator}
            items={[
              { label: "Cash", value: "cash" },
              { label: "UPI", value: "upi" },
            ]}
            onSelect={(item) => {
              setAnswers((a) => ({ ...a, paymentMethod: item.value as "cash" | "upi" }));
              setStep(5);
            }}
          />
          <Text color={c("muted")}>  Use ↑↓ and Enter</Text>
        </Box>
      )}

      {step === 5 && (
        <Box marginTop={1}>
          <Text color={c("brand")}>◆  Preparing your decision note...</Text>
        </Box>
      )}

      {step === 6 && result && (
        <Box flexDirection="column">
          {result.ok ? (
            <DecisionPanel result={result} />
          ) : (
            <Box borderStyle="round" borderColor={c("fail")} paddingX={2} paddingY={1} marginTop={1}>
              <Text color={c("fail")} bold>
                Error: {result.error}
              </Text>
            </Box>
          )}
          <Box marginTop={1} flexDirection="column">
            <Text bold>Check another refund request?</Text>
            <SelectInput
              indicatorComponent={FacetIndicator}
              items={[
                { label: "Yes - start a new check", value: "yes" },
                { label: "No - exit", value: "no" },
              ]}
              onSelect={(item) => {
                if (item.value === "yes") reset();
                else exit();
              }}
            />
          </Box>
          <Text color={c("muted")}>  Tip: press Esc or Ctrl+C to quit anytime.</Text>
        </Box>
      )}
    </Box>
  );
};

render(<App />);
