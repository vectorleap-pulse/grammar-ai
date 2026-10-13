import { forwardRef, useEffect, useImperativeHandle, useMemo, useRef } from "react";
import { Loader2Icon, Trash2Icon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ResultCard, type ResultCardHandle } from "@/components/ResultCard";
import { useBootstrap } from "@/hooks/useBootstrap";
import { useAlertConfirm } from "@/hooks/useAlertConfirm";
import { usePolish } from "@/hooks/usePolish";
import { statusColorClass } from "@/lib/status";
import { cn } from "@/lib/utils";

export interface PolishTabHandle {
  run: (text: string) => void;
}

interface PolishTabProps {
  active: boolean;
  onError: (message: string) => void;
}

// Digit hint text for the Nth card.
function shortcutHintFor(index: number): string | null {
  if (index >= 10) return null;
  return "Alt+" + (index === 9 ? "0" : String(index + 1));
}

export const PolishTab = forwardRef<PolishTabHandle, PolishTabProps>(function PolishTab(
  { active, onError },
  ref
) {
  const { boot, outputLanguageLabel } = useBootstrap();
  const { alert } = useAlertConfirm();
  const polish = usePolish(onError);
  const cardRefs = useRef<Array<ResultCardHandle | null>>([]);

  useImperativeHandle(ref, () => ({ run: polish.run }));

  const triggerFromButton = () => {
    const text = polish.original.trim();
    if (!text) {
      void alert(boot.strings.EMPTY + "\n\n" + boot.strings.ENTER_OR_PASTE);
      return;
    }
    polish.run(text);
  };

  const goalMetaByValue = useMemo(() => new Map(boot.goals.map((g) => [g.value, g])), [boot.goals]);
  const toneMetaByValue = useMemo(() => new Map(boot.tones.map((t) => [t.value, t])), [boot.tones]);

  // Alt+1..Alt+9,Alt+0 triggers "Use" on the Nth result card, while this tab is active
  // and focus isn't in an input/textarea/select.
  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (!active || !e.altKey) return;
      // e.code is empty for keys injected without a scan code (remote-desktop clients,
      // on-screen and remapping tools), so fall back to the character itself.
      const match = /^Digit([0-9])$/.exec(e.code) ?? /^([0-9])$/.exec(e.key);
      if (!match) return;
      const tag = (document.activeElement as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;

      const n = match[1] === "0" ? 10 : Number(match[1]);
      const card = cardRefs.current[n - 1];
      if (card) {
        e.preventDefault();
        card.triggerUse();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [active]);

  return (
    <div className={cn("flex flex-col gap-2", !active && "hidden")}>
      {/* The row has to fit the fixed-width window in every UI language: the run button and
          the tone select give up width (min-w-0, truncating) before the Clear button is
          pushed off-screen - Japanese tone names are wider than the select's nominal width. */}
      <div className="flex items-center gap-1.5">
        {/* While a run is in flight the same button stops it. */}
        <Button
          type="button"
          size="sm"
          variant={polish.busy ? "outline" : "default"}
          className="w-40 min-w-0 shrink text-sm"
          onClick={polish.busy ? polish.stop : triggerFromButton}
        >
          {polish.busy ? boot.strings.STOP : `${boot.strings.POLISH} (${boot.polishHotkey})`}
        </Button>
        <span className="flex-1" />
        <label className="whitespace-nowrap text-sm text-muted-foreground">{boot.strings.TONE_LABEL}</label>
        <Select value={polish.tone} onValueChange={(v) => v !== null && polish.onToneChange(v)}>
          <SelectTrigger size="sm" className="w-40 min-w-0 shrink">
            {/* base-ui's Select.Value shows the raw value (tone.value, e.g. "professional")
                unless told how to render it - it doesn't look up the matching SelectItem's
                label on its own like Radix does. */}
            <SelectValue className="block min-w-0 truncate">
              {(value: string | null) => (value ? toneMetaByValue.get(value)?.label : null)}
            </SelectValue>
          </SelectTrigger>
          <SelectContent>
            {boot.tones.map((tone) => (
              <SelectItem key={tone.value} value={tone.value}>
                {tone.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <span className="flex-1" />
        <Button
          type="button"
          variant="outline"
          size="icon-sm"
          className="shrink-0"
          title={boot.strings.CLEAR}
          aria-label={boot.strings.CLEAR}
          onClick={polish.clear}
        >
          <Trash2Icon />
        </Button>
      </div>

      <div>
        <label className="mb-1 block text-sm font-semibold text-muted-foreground">
          {boot.strings.ORIGINAL_TEXT}
        </label>
        <Textarea
          rows={4}
          value={polish.original}
          disabled={polish.busy}
          onChange={(e) => polish.setOriginal(e.target.value)}
          className="max-h-48 overflow-y-auto"
        />
      </div>

      <div className="mt-1 flex flex-wrap items-center gap-x-1.5 text-sm font-semibold text-muted-foreground">
        <span className="shrink-0">
          {boot.strings.POLISHED_VERSIONS}: {outputLanguageLabel()}
        </span>
        {polish.busy ? (
          <span className="inline-flex size-4 items-center justify-center rounded-full bg-primary/15 text-primary">
            <Loader2Icon className="size-3.5 animate-spin" />
          </span>
        ) : null}
        <span
          role="status"
          className={cn("ml-auto text-right font-normal", statusColorClass(polish.status.color))}
        >
          {polish.status.text}
        </span>
      </div>

      <div className="flex flex-col gap-1.5">
        {polish.results.map((result, index) => (
          <ResultCard
            key={result.goal}
            ref={(el) => {
              cardRefs.current[index] = el;
            }}
            original={polish.submittedOriginal}
            result={result}
            goalMeta={goalMetaByValue.get(result.goal)}
            toneMeta={toneMetaByValue.get(result.tone)}
            shortcutHint={shortcutHintFor(index)}
            onStatus={polish.setStatus}
          />
        ))}
      </div>
    </div>
  );
});
