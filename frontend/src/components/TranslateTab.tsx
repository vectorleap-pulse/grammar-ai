import { useState } from "react";
import { CheckIcon, CopyIcon, Loader2Icon, Trash2Icon } from "lucide-react";
import { forwardRef, useImperativeHandle } from "react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { api } from "@/lib/pywebview";
import { useBootstrap } from "@/hooks/useBootstrap";
import { useAlertConfirm } from "@/hooks/useAlertConfirm";
import { useTranslate } from "@/hooks/useTranslate";
import { statusColorClass } from "@/lib/status";
import { cn } from "@/lib/utils";

export interface TranslateTabHandle {
  run: (text: string) => void;
}

interface TranslateTabProps {
  active: boolean;
  onError: (message: string) => void;
}

export const TranslateTab = forwardRef<TranslateTabHandle, TranslateTabProps>(function TranslateTab(
  { active, onError },
  ref
) {
  const { boot } = useBootstrap();
  const { alert } = useAlertConfirm();
  const translate = useTranslate(onError);
  const [justCopied, setJustCopied] = useState(false);

  useImperativeHandle(ref, () => ({ run: translate.run }));

  const triggerFromButton = () => {
    const text = translate.original.trim();
    if (!text) {
      void alert(boot.strings.EMPTY + "\n\n" + boot.strings.ENTER_TEXT_TO_TRANSLATE);
      return;
    }
    translate.run(text);
  };

  const doCopy = async () => {
    if (!translate.output) return;
    await api().copy_text(translate.output);
    setJustCopied(true);
    setTimeout(() => setJustCopied(false), 1500);
  };

  return (
    <div className={cn("flex flex-col gap-2", !active && "hidden")}>
      <div className="flex items-center gap-1.5">
        {/* While a run is in flight the same button stops it. */}
        <Button
          type="button"
          size="sm"
          variant={translate.busy ? "outline" : "default"}
          className="w-40 text-sm"
          onClick={translate.busy ? translate.stop : triggerFromButton}
        >
          {translate.busy ? boot.strings.STOP : `${boot.strings.TRANSLATE} (${boot.translateHotkey})`}
        </Button>
        <span className="flex-1" />
        <Button
          type="button"
          variant="outline"
          size="icon-sm"
          title={boot.strings.CLEAR}
          aria-label={boot.strings.CLEAR}
          onClick={translate.clear}
        >
          <Trash2Icon />
        </Button>
      </div>

      <div>
        <label className="mb-1 block text-sm font-semibold text-muted-foreground">
          {boot.strings.ORIGINAL_TEXT}
        </label>
        <Textarea
          rows={5}
          value={translate.original}
          disabled={translate.busy}
          onChange={(e) => translate.setOriginal(e.target.value)}
          className="max-h-48 overflow-y-auto"
        />
      </div>

      <div>
        <div className="mb-1 flex flex-wrap items-center gap-x-1.5 text-sm font-semibold text-muted-foreground">
          <span className="shrink-0">
            {boot.strings.TRANSLATED_TEXT}: {boot.translateLanguage}
          </span>
          {translate.busy ? (
            <span className="inline-flex size-4 items-center justify-center rounded-full bg-primary/15 text-primary">
              <Loader2Icon className="size-3.5 animate-spin" />
            </span>
          ) : null}
          <span
            role="status"
            className={cn("ml-auto text-right font-normal", statusColorClass(translate.status.color))}
          >
            {translate.status.text}
          </span>
        </div>
        <Textarea rows={6} readOnly value={translate.output} />
      </div>

      <div className="flex justify-end">
        <Button
          type="button"
          variant="outline"
          size="icon-sm"
          disabled={!translate.output}
          title={justCopied ? boot.strings.COPIED_EXCL : boot.strings.COPY}
          aria-label={boot.strings.COPY}
          onClick={doCopy}
        >
          {justCopied ? <CheckIcon /> : <CopyIcon />}
        </Button>
      </div>
    </div>
  );
});
