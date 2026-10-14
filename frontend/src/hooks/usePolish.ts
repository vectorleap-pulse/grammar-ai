import { useCallback, useEffect, useRef, useState } from "react";
import { api, JOB_CANCELLED_EVENT, type PolishResult } from "@/lib/pywebview";
import { fmt } from "@/lib/format";
import { useBootstrap } from "@/hooks/useBootstrap";
import { useAlertConfirm } from "@/hooks/useAlertConfirm";

export interface PolishStatus {
  text: string;
  color: string;
}

// Mirrors app.js's Polish-tab state/logic (app.js:167-334): runPolish(), the
// window.onPolishResult/onPolishDone/onPolishError push handlers, and clearPolish().
// lastOriginalRef guards against late results for a run the user has since cleared/replaced
// (same purpose as app.js's module-level `lastPolishOriginal`).
export function usePolish(onError: (message: string) => void) {
  const { boot, goalOrder } = useBootstrap();
  const { alert } = useAlertConfirm();

  const [original, setOriginal] = useState("");
  // Frozen snapshot of the text actually submitted to the LLM, distinct from `original`
  // (the live, still-editable textarea) - the user can keep typing while results stream
  // in, same as app.js, where runPolish(text) closes over its `text` param instead of
  // re-reading the textarea's live value for each already-rendered card.
  const [submittedOriginal, setSubmittedOriginal] = useState("");
  const [tone, setTone] = useState(boot.selectedTone);
  const [results, setResults] = useState<PolishResult[]>([]);
  const [status, setStatusState] = useState<PolishStatus>({ text: "", color: "gray" });
  const [busy, setBusy] = useState(false);

  const lastOriginalRef = useRef("");
  const receivedRef = useRef(0);

  const setStatus = useCallback((text: string, color: string) => setStatusState({ text, color }), []);

  const run = useCallback(
    (text: string) => {
      if (boot.config.auth_method === "api_key" && !boot.config.api_key) {
        void alert(boot.strings.NO_API_KEY + "\n\n" + boot.strings.CONFIGURE_API_KEY);
        return;
      }
      lastOriginalRef.current = text;
      setOriginal(text);
      setSubmittedOriginal(text);
      setResults([]);
      receivedRef.current = 0;
      setStatus(boot.strings.POLISHING, "blue");
      setBusy(true);
      // The run reports back through the window.onPolish* pushes below - but only once it
      // has actually started. If the backend refuses it, or the call itself fails, nothing
      // would ever arrive, so the busy state has to be undone here.
      const failed = (message: string) => {
        if (lastOriginalRef.current !== text) return;
        lastOriginalRef.current = "";
        setStatus("", "gray");
        setBusy(false);
        void alert(message);
      };
      api()
        .polish(text, tone)
        .then((res) => {
          if (res.ok) return;
          failed(
            res.error === "no_api_key"
              ? boot.strings.NO_API_KEY + "\n\n" + boot.strings.CONFIGURE_API_KEY
              : boot.strings.EMPTY + "\n\n" + boot.strings.ENTER_OR_PASTE
          );
        })
        .catch((e: unknown) => failed(String(e)));
    },
    [boot, tone, alert, setStatus]
  );

  const onToneChange = useCallback((value: string) => {
    setTone(value);
    void api().set_selected_tone(value);
  }, []);

  useEffect(() => {
    window.onPolishResult = (originalText, result) => {
      if (originalText !== lastOriginalRef.current) return;
      receivedRef.current += 1;
      setStatus(
        fmt(boot.strings.POLISHING_PROGRESS, {
          received: receivedRef.current,
          total: boot.selectedGoals.length,
        }),
        "blue"
      );
      setResults((prev) =>
        [...prev, result].sort((a, b) => goalOrder.indexOf(a.goal) - goalOrder.indexOf(b.goal))
      );
    };
    window.onPolishDone = (originalText) => {
      if (originalText !== lastOriginalRef.current) return;
      setStatus(boot.strings.POLISHED_READY, "green");
      setBusy(false);
    };
    window.onPolishError = (originalText, error) => {
      if (originalText !== lastOriginalRef.current) return;
      setStatus(boot.strings.ERROR, "red");
      setBusy(false);
      onError(error);
    };
    return () => {
      delete window.onPolishResult;
      delete window.onPolishDone;
      delete window.onPolishError;
    };
  }, [boot, goalOrder, onError, setStatus]);

  // Api allows one LLM run at a time across both tabs (api.py's _begin_job()): a Translate
  // started while this tab is polishing terminates the polish, and nothing else would ever
  // take this tab out of busy. A newer polish needs no such signal - run() already reset
  // this tab, and the terminated run never pushes a result.
  useEffect(() => {
    const onCancelled = (e: Event) => {
      if ((e as CustomEvent<string>).detail !== "polish") return;
      lastOriginalRef.current = "";
      setStatus("", "gray");
      setBusy(false);
    };
    window.addEventListener(JOB_CANCELLED_EVENT, onCancelled);
    return () => window.removeEventListener(JOB_CANCELLED_EVENT, onCancelled);
  }, [setStatus]);

  // Terminates the run in flight, keeping the text so it can be edited and sent again.
  // setBusy(false) has to happen here: the terminated run never reports back.
  const stop = useCallback(() => {
    void api().cancel_job("polish");
    lastOriginalRef.current = "";
    setStatus("", "gray");
    setBusy(false);
  }, [setStatus]);

  const clear = useCallback(() => {
    stop();
    setOriginal("");
    setResults([]);
  }, [stop]);

  return {
    original,
    setOriginal,
    submittedOriginal,
    tone,
    onToneChange,
    results,
    status,
    setStatus,
    busy,
    run,
    stop,
    clear,
  };
}
